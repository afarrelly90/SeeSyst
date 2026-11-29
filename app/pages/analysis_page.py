import json
from datetime import datetime, timedelta

import pyqtgraph as pg
from PySide6.QtCore import QObject, QSettings, Qt, QThread, Signal
from PySide6.QtGui import QCursor
from PySide6.QtWidgets import QFileDialog, QHeaderView, QMessageBox, QTableWidgetItem, QToolTip, QWidget

from app.services.analysis_service import AnalysisService


class AIAnalysisWorker(QObject):
    finished = Signal(str)
    failed = Signal(str)

    def __init__(self, analysis_service, endpoint_url, telemetry_payload, timeout=30):
        super().__init__()
        self.analysis_service = analysis_service
        self.endpoint_url = endpoint_url
        self.telemetry_payload = telemetry_payload
        self.timeout = timeout

    def run(self):
        try:
            analysis_text = self.analysis_service.run_ai(
                endpoint_url=self.endpoint_url,
                telemetry_payload=self.telemetry_payload,
                timeout=self.timeout,
            )
        except Exception as exc:
            self.failed.emit(str(exc))
            return

        self.finished.emit(analysis_text)



class AnalysisPage(QObject):
    # defaults to not async for testing purposes since QTest doesnt handle threads well
    use_async_ai = False

    def __init__(self, ui, monitoring_service):
        super().__init__()
        self.ui = ui
        self.monitoring_service = monitoring_service
        self.analysis_service = AnalysisService(monitoring_service)
        self.settings = QSettings("SeeSyst", "SeeSyst")
        self.ai_endpoint = self.settings.value("analysis/ai_endpoint", AnalysisService.AI_LAMBDA_URL)
        self.ai_cache_key = "analysis/ai_cache_by_range"
        self.last_ai_analysis_text = ""
        self.series_curves = {}
        self.analysis_has_enough_data = False
        self.ai_in_progress = False
        self.hover_points = []
        self.hover_labels = {}
        self.last_hover_signature = None
        self.last_hover_at = datetime.min
        self.use_async_ai = True
        self.ai_thread = None
        self.ai_worker = None
        self.pending_ai_range_text = None
        self.ui.ai_analysis_frame.setVisible(True)
        self.ui.ai_analysis_frame.setEnabled(True)
        self.ui.ai_summary_output.setAcceptRichText(True)
        self.ui.ai_issues_output.setAcceptRichText(True)
        self.ui.ai_recommendations_output.setAcceptRichText(True)
        self.ui.ai_analysis_outputs.setCurrentIndex(0)
        self.setup_plot()
        self.setup_recs_table()
        self.bind()
        self.refresh()

    def bind(self):
        self.ui.analysis_range_combo.currentIndexChanged.connect(self.refresh)
        self.ui.analysis_metric_combo.currentIndexChanged.connect(self.refresh)
        self.ui.export_report_button.clicked.connect(self.export)
        self.ui.run_ai_analysis_button.clicked.connect(self.run_ai_analysis)
        self.monitoring_service.temp_unit_changed.connect(self.unit_changed)
        self.monitoring_service.stats_updated.connect(self.update_cooldown_display)
        for key, checkbox in self.analysis_checkbox_map.items():
            checkbox.toggled.connect(
                lambda checked, k=key: self.series_curves[k].setVisible(
                    checked and k in self.active_analysis_keys
                )
            )

    def setup_plot(self):
        self.analysis_plot = pg.PlotWidget()
        self.analysis_plot.showGrid(x=False, y=True, alpha=0.2)
        self.analysis_plot.setLabel("left", "Value")
        self.analysis_plot.setLabel("bottom", "Day")
        self.analysis_plot.setMenuEnabled(False)
        self.analysis_plot.setMouseEnabled(x=True, y=False)
        self.analysis_plot.setDownsampling(auto=False, mode="peak")
        self.analysis_plot.setClipToView(True)
        self.analysis_plot.wheelEvent = lambda event: event.ignore()
        self.analysis_plot.scene().sigMouseMoved.connect(self.handle_plot_hover)

        palette = self.ui.analysis_page.palette()
        bg = palette.color(self.ui.analysis_page.backgroundRole())
        fg = palette.color(self.ui.analysis_page.foregroundRole())
        self.analysis_plot.setBackground(bg)
        for axis_name in ("left", "bottom"):
            axis = self.analysis_plot.getAxis(axis_name)
            axis.setPen(pg.mkPen(fg, width=1))
            axis.setTextPen(pg.mkPen(fg))

        self.ui.analysis_chart_placeholder.hide()
        self.ui.analysis_chart_container_layout.addWidget(self.analysis_plot)

        self.colors = {
            "cpu_usage": "#2579c2",
            "gpu_usage": "#d35cff",
            "ram_usage": "#4ff75d",
            "disk_usage": "#f39c35",
            "cpu_temp": "#d94848",
            "gpu_temp": "#f06595",
        }

        self.series_curves = {}
        for key, color in self.colors.items():
            curve = self.analysis_plot.plot(
                [], [],
                pen=pg.mkPen(color, width=2),
                symbol="o",
                symbolSize=6,
                symbolBrush=color,
                symbolPen=pg.mkPen(color, width=1),
            )
            curve.setDownsampling(auto=False)
            curve.setVisible(False)
            self.series_curves[key] = curve

        self.active_analysis_keys = set()

        self.analysis_checkbox_map = {
            "cpu_usage": self.ui.show_cpu_analysis,
            "gpu_usage": self.ui.show_gpu_analysis,
            "ram_usage": self.ui.show_ram_analysis,
            "disk_usage": self.ui.show_disk_analysis,
            "cpu_temp": self.ui.show_cpu_temp_analysis,
            "gpu_temp": self.ui.show_gpu_temp_analysis,
        }
        for key, checkbox in self.analysis_checkbox_map.items():
            checkbox.setChecked(True)

        self.apply_analysis_checkbox_colors()

    def apply_analysis_checkbox_colors(self):
        for key, checkbox in self.analysis_checkbox_map.items():
            color = self.colors.get(key, "#888888")
            checkbox.setStyleSheet(
                f"""
                QCheckBox::indicator {{
                    width: 1em;
                    height: 1em;
                    border-radius: .22em;
                    background: transparent;
                    border: .08em solid {color};
                }}
                QCheckBox::indicator:checked {{
                    background: {color};
                    border: .08em solid {color};
                }}
                """
            )

    def setup_recs_table(self):
        table = self.ui.recommendations_table
        table.verticalHeader().setVisible(False)
        table.setSelectionMode(table.SelectionMode.NoSelection)
        table.setEditTriggers(table.EditTrigger.NoEditTriggers)
        table.setWordWrap(True)
        table.setTextElideMode(Qt.TextElideMode.ElideNone)
        table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        table.verticalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)

    def unit_changed(self,unit):
        self.refresh()

    def refresh(self):
        range_text = self.ui.analysis_range_combo.currentText()
        metric_text = self.ui.analysis_metric_combo.currentText()
        series = self.analysis_service.load_series(range_text, metric_text)
        self.analysis_has_enough_data = self.series_has_enough_data(series)
        self.render(series, range_text)
        self.set_summary(series)
        self.set_bottlenecks(series)
        self.set_recommendations(series)
        self.ui.ai_analysis_range_value.setText(range_text)
        self.load_ai_for_range(range_text)
        self.update_export_button_state(range_text)

    def series_has_enough_data(self, series):
        min_points = max(1, int(series.get("min_points", 1)))
        return len(series.get("points", [])) >= min_points

    def ai_cache(self):
        raw = self.settings.value(self.ai_cache_key, "{}")
        if isinstance(raw, dict):
            return raw
        if isinstance(raw, str):
            try:
                payload = json.loads(raw)
                return payload if isinstance(payload, dict) else {}
            except json.JSONDecodeError:
                return {}
        return {}

    def save_ai_cache(self, cache):
        self.settings.setValue(self.ai_cache_key, json.dumps(cache))
        self.settings.sync()

    def clear_ai_cache(self):
        self.settings.remove(self.ai_cache_key)
        self.settings.sync()
        self.last_ai_analysis_text = ""

        range_combo = getattr(self.ui, "analysis_range_combo", None)
        if range_combo is not None and hasattr(range_combo, "currentText"):
            self.load_ai_for_range(range_combo.currentText())

    def range_slot(self, range_text):
        return self.analysis_service.range_key(range_text)

    def cooldown_remaining(self, range_text):
        cache = self.ai_cache()
        key = self.range_slot(range_text)
        entry = cache.get(key, {}) if isinstance(cache, dict) else {}
        created_at = entry.get("created_at") if isinstance(entry, dict) else None
        if not created_at:
            return timedelta(0)

        try:
            created_dt = datetime.fromisoformat(created_at)
        except ValueError:
            return timedelta(0)

        unlock_dt = created_dt + timedelta(hours=self.ai_cooldown_hours(range_text))
        remaining = unlock_dt - datetime.now()
        return remaining if remaining.total_seconds() > 0 else timedelta(0)

    def ai_cooldown_hours(self, range_text):
        service = getattr(self, "analysis_service", None)
        cooldown = getattr(service, "ai_cooldown_hours", None)
        if callable(cooldown):
            return cooldown(range_text)
        return getattr(self, "AI_COOLDOWN_HOURS", 24)

    def format_duration(self, duration):
        total_seconds = max(0, int(duration.total_seconds()))
        days, remainder = divmod(total_seconds, 86400)
        hours, remainder = divmod(remainder, 3600)
        minutes, seconds = divmod(remainder, 60)

        parts = []
        if days:
            parts.append(f"{days} day{'s' if days != 1 else ''}")
        if hours:
            parts.append(f"{hours} hour{'s' if hours != 1 else ''}")
        if minutes:
            parts.append(f"{minutes} minute{'s' if minutes != 1 else ''}")
        if not parts:
            parts.append(f"{seconds} second{'s' if seconds != 1 else ''}")
        return " ".join(parts)

    def cooldown_window_text(self):
        range_text = self.ui.analysis_range_combo.currentText()
        return self.format_duration(timedelta(hours=self.ai_cooldown_hours(range_text)))

    def update_cooldown_display(self, stats=None):
        range_text = self.ui.analysis_range_combo.currentText()
        self.update_ai_button_state(range_text)

    def ai_confirmation_message(self, range_text, metric_text):
        cooldown_text = self.cooldown_window_text()
        return (
            f"Run AI analysis for {range_text} / {metric_text}?\n\n"
            f"After the analysis completes, you must wait {cooldown_text} before running AI analysis for this period again.\n\n"
            f"Please keep in mind AI analysis can make mistakes."
        )

    def confirm_ai_analysis(self, range_text, metric_text):
        if not self.use_async_ai:
            return True

        buttons = QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        confirm = QMessageBox.question(
            self.ui.analysis_page,
            "Confirm AI Analysis",
            self.ai_confirmation_message(range_text, metric_text),
            buttons,
            QMessageBox.StandardButton.No,
        )
        return confirm == QMessageBox.StandardButton.Yes

    def update_ai_button_state(self, range_text):
        if getattr(self, "ai_in_progress", False):
            self.ui.run_ai_analysis_button.setEnabled(False)
            self.ui.run_ai_analysis_button.setText("Running...")
            return

        if not self.analysis_has_enough_data:
            self.ui.run_ai_analysis_button.setEnabled(False)
            self.ui.run_ai_analysis_button.setText("Not enough data")
            return

        remaining = self.cooldown_remaining(range_text)
        if remaining.total_seconds() <= 0:
            self.ui.run_ai_analysis_button.setEnabled(True)
            self.ui.run_ai_analysis_button.setText("Run AI Analysis")
            self.ui.run_ai_analysis_button.setToolTip("")

            #transition to Ready when clearing a cooldown 
            status_reader = getattr(self.ui.ai_analysis_status_value, "text", None)
            status_text = status_reader() if callable(status_reader) else ""
            if status_text.lower().startswith("cooldown"):
                self.set_ai_status("Ready")
            return

        remaining_text = self.format_duration(remaining)
        self.ui.run_ai_analysis_button.setEnabled(False)
        self.ui.run_ai_analysis_button.setText(f"Cooldown")
        self.ui.run_ai_analysis_button.setToolTip(f"AI analysis is on cooldown for this range.\nTime remaining: {remaining_text}")
        self.set_ai_status(f"Cooldown - {remaining_text} left")

    def update_export_button_state(self, range_text):
        button = getattr(self.ui, "export_report_button", None)
        if button is None:
            return

        if self.analysis_has_enough_data:
            button.setEnabled(True)
            button.setToolTip("")
            return
        button.setEnabled(True)
        button.setToolTip(
            f"Not enough data is available to export a report for {range_text} yet."
        )

    def start_ai_analysis(self, range_text, metric_text, telemetry):
        if getattr(self, "ai_in_progress", False):
            return

        ai_thread = getattr(self, "ai_thread", None)
        if ai_thread is not None and ai_thread.isRunning():
            return

        self.ai_in_progress = True
        self.pending_ai_range_text = range_text
        self.ui.run_ai_analysis_button.setEnabled(False)
        self.ui.run_ai_analysis_button.setText("Running...")
        self.set_ai_sections("Generating AI analysis...", [], [])
        self.ui.ai_analysis_outputs.setCurrentIndex(0)
        self.set_ai_status("Running")

        if not self.use_async_ai:
            self.run_ai_analysis_sync(range_text, telemetry)
            return

        self.ai_thread = QThread()
        self.ai_worker = AIAnalysisWorker(self.analysis_service, self.ai_endpoint, telemetry)
        self.ai_worker.moveToThread(self.ai_thread)

        self.ai_worker.finished.connect(self.on_ai_analysis_finished)
        self.ai_worker.failed.connect(self.on_ai_analysis_failed)
        self.ai_worker.finished.connect(self.ai_thread.quit)
        self.ai_worker.failed.connect(self.ai_thread.quit)
        self.ai_thread.finished.connect(self.on_ai_thread_done)
        self.ai_thread.started.connect(self.ai_worker.run)
        self.ai_thread.start()

    def run_ai_analysis_sync(self, range_text, telemetry):
        try:
            analysis_text = self.analysis_service.run_ai(
                endpoint_url=self.ai_endpoint,
                telemetry_payload=telemetry,
            )
        except Exception as exc:
            self.on_ai_analysis_failed(str(exc))
            return

        self.on_ai_analysis_finished(analysis_text)

    def on_ai_analysis_finished(self, analysis_text):
        range_text = getattr(self, "pending_ai_range_text", None) or self.ui.analysis_range_combo.currentText()
        self.ai_in_progress = False
        self.last_ai_analysis_text = analysis_text
        sections = self.analysis_service.split_sections(analysis_text)
        self.set_ai_sections(
            sections.get("summary", ""),
            sections.get("issues", []),
            sections.get("recommendations", []),
        )

        cache = self.ai_cache()
        cache[self.range_slot(range_text)] = {
            "analysis": analysis_text,
            "created_at": datetime.now().isoformat(timespec="seconds"),
        }
        self.save_ai_cache(cache)
        self.set_ai_status("Complete")
        self.update_ai_button_state(range_text)

    def on_ai_analysis_failed(self, error_text):
        range_text = getattr(self, "pending_ai_range_text", None) or self.ui.analysis_range_combo.currentText()
        self.ai_in_progress = False
        self.last_ai_analysis_text = None
        self.set_ai_sections(f"AI analysis failed: {error_text}", [], [])
        self.ui.ai_analysis_outputs.setCurrentIndex(0)
        self.set_ai_status("Failed")
        self.update_ai_button_state(range_text)

    def on_ai_thread_done(self):
        self.ai_thread = None
        self.ai_worker = None
        self.pending_ai_range_text = None

    def load_ai_for_range(self, range_text):
        cache = self.ai_cache()
        key = self.range_slot(range_text)
        entry = cache.get(key, {}) if isinstance(cache, dict) else {}
        analysis_text = entry.get("analysis") if isinstance(entry, dict) else None

        if analysis_text:
            self.last_ai_analysis_text = analysis_text
            sections = self.analysis_service.split_sections(analysis_text)
            self.set_ai_sections(
                sections.get("summary", ""),
                sections.get("issues", []),
                sections.get("recommendations", []),
            )
            self.set_ai_status("Loaded")
        else:
            self.last_ai_analysis_text = ""
            self.set_ai_sections("No analysis generated for this range yet.", [], [])
            self.set_ai_status("Ready")

        self.update_ai_button_state(range_text)

    def render(self, series, range_text):
        points = series["points"]
        active_keys = set(series["keys"])
        self.active_analysis_keys = active_keys
        self.hover_points = points
        self.analysis_plot.setLabel("bottom", series.get("x_axis_title", "Time"))

        min_points = max(1, int(series.get("min_points", 1)))
        enough_data = len(points) >= min_points

        if not enough_data:
            self.hover_labels = {}
            self.last_hover_signature = None
            QToolTip.hideText()
            self.clear_plot_curves()
            self.analysis_plot.getAxis("bottom").setTicks(None)
            self.set_plot_visible(
                False,
                (
                    f"Not enough data to graph {range_text} yet.\n"
                    f"Please keep the application running to collect more data.\n"
                ),
            )
            return

        self.set_plot_visible(True)

        day_labels = self.analysis_service.axis_ticks(points) if points else []
        self.hover_labels = {pos: label for pos, label in day_labels}
        axis = self.analysis_plot.getAxis("bottom")
        axis.setTicks([day_labels] if day_labels else None)

        for key, curve in self.series_curves.items():
            if not points or key not in active_keys:
                curve.setData([], [])
                curve.setVisible(False)
                continue

            xs, ys = [], []
            for idx, row in enumerate(points):
                value = row.get(key)
                if value is None:
                    continue
                xs.append(idx)
                ys.append(float(value))

            checkbox = self.analysis_checkbox_map.get(key)
            is_checked = checkbox is None or checkbox.isChecked()
            if xs:
                smoothed_ys = self.smooth_series(ys)
                color = self.colors.get(key, "#888888")
                curve.setData(
                    xs,
                    smoothed_ys,
                    symbol="o",
                    symbolSize=6,
                    symbolBrush=color,
                    symbolPen=pg.mkPen(color, width=1),
                )
                curve.setVisible(is_checked)
            else:
                curve.setData([], [])
                curve.setVisible(False)

        if points:
            day_positions = list(range(len(points)))
            min_x = day_positions[0]
            max_x = day_positions[-1]
            span = max(1.0, max_x - min_x)
            vb = self.analysis_plot.getViewBox()
            vb.setLimits(xMin=min_x - 0.25, xMax=max_x + 0.25, minXRange=1.0, maxXRange=span + 1.0)
            self.analysis_plot.setXRange(min_x - 0.1, max_x + 0.1, padding=0)

    def handle_plot_hover(self, scene_pos):
        if not self.analysis_plot.isVisible() or not self.hover_points:
            self.last_hover_signature = None
            QToolTip.hideText()
            return

        now = datetime.now()
        if (now - self.last_hover_at).total_seconds() < 0.12:
            return
        self.last_hover_at = now

        view_box = self.analysis_plot.getViewBox()
        if view_box is None:
            return

        view_pos = view_box.mapSceneToView(scene_pos)
        best_match = None
        best_distance = float("inf")
        max_distance = 12.0

        for key, curve in self.series_curves.items():
            if key not in self.active_analysis_keys or not curve.isVisible():
                continue

            xs, ys = curve.getData()
            if xs is None or ys is None:
                continue

            idx_guess = int(round(view_pos.x()))
            for probe_idx in (idx_guess - 1, idx_guess, idx_guess + 1):
                if probe_idx < 0:
                    continue
                match_indexes = [i for i, x in enumerate(xs) if int(round(float(x))) == probe_idx]
                if not match_indexes:
                    continue

                point_i = match_indexes[0]
                scene_point = view_box.mapViewToScene(pg.Point(float(xs[point_i]), float(ys[point_i])))
                dx = scene_point.x() - scene_pos.x()
                dy = scene_point.y() - scene_pos.y()
                distance = (dx * dx + dy * dy) ** 0.5
                if distance < best_distance:
                    best_distance = distance
                    best_match = (key, probe_idx)

        if best_match is None or best_distance > max_distance:
            self.last_hover_signature = None
            QToolTip.hideText()
            return

        key, idx = best_match
        signature = (key, idx)
        if signature == self.last_hover_signature:
            return
        self.last_hover_signature = signature
        self.show_point_tooltip(key, idx)

    def show_point_tooltip(self, key, idx):
        if idx < 0 or idx >= len(self.hover_points):
            return

        row = self.hover_points[idx]
        value = row.get(key)
        if value is None:
            QToolTip.hideText()
            return

        label = row.get("x_label") or self.hover_labels.get(idx) or row.get("date") or row.get("timestamp") or f"{idx + 1}"
        metric_name = key.replace("_", " ").title()
        formatted_value = self.format_tooltip_value(key, value)
        text = f"Date: {label}\n{metric_name}: {formatted_value}"
        QToolTip.showText(QCursor.pos(), text, self.analysis_plot)

    def format_tooltip_value(self, key, value):
        numeric_value = float(value)
        if key in ("cpu_temp", "gpu_temp"):
            return self.analysis_service.temp_text(numeric_value)
        if key in ("cpu_usage", "gpu_usage", "ram_usage", "disk_usage"):
            return f"{numeric_value:.1f}%"
        return f"{numeric_value:.2f}"

    def clear_plot_curves(self):
        for curve in self.series_curves.values():
            curve.setData([], [])
            curve.setVisible(False)

    def set_plot_visible(self, visible, message=""):
        self.ui.analysis_chart_placeholder.setText(message)
        self.ui.analysis_chart_placeholder.setVisible(not visible)
        self.analysis_plot.setVisible(visible)

    def smooth_series(self, ys, alpha=0.35):
        # smoothing is visual only raw values are still used for analysis
        if len(ys) < 4:
            return ys

        smoothed = [ys[0]]
        for value in ys[1:]:
            smoothed.append((alpha * value) + ((1.0 - alpha) * smoothed[-1]))
        return smoothed

    def set_summary(self, series):
        labels = [
            self.ui.analysis_graph_summary_cpu,
            self.ui.analysis_graph_summary_ram,
            self.ui.analysis_graph_summary_disk,
        ]
        if not self.analysis_plot.isVisible():
            for label in labels:
                label.clear()
                label.setVisible(False)
            return

        for label in labels:
            label.setVisible(True)

        summary = self.analysis_service.summary_labels(series)
        self.ui.analysis_graph_summary_cpu.setText(summary["cpu"])
        self.ui.analysis_graph_summary_ram.setText(summary["ram"])
        self.ui.analysis_graph_summary_disk.setText(summary["disk"])

    def set_bottlenecks(self, series):
        rules = self.analysis_service.analysis_rules(series)

        self.ui.bottleneck_indicators_list.clear()
        for rule in rules:
            self.ui.bottleneck_indicators_list.addItem(rule)

    def set_recommendations(self, series):
        table = self.ui.recommendations_table
        table.setRowCount(0)
        rows = self.analysis_service.recommendation_rows(series)

        for row_idx, row in enumerate(rows):
            table.insertRow(row_idx)
            for col_idx, value in enumerate(row):
                item = QTableWidgetItem(value)
                item.setToolTip(value)
                table.setItem(row_idx, col_idx, item)

        table.resizeRowsToContents()

    def set_ai_status(self, status_text):
        self.ui.ai_analysis_status_value.setText(status_text)

    def set_ai_sections(self, summary_text, issues, recommendations):
        self.ui.ai_summary_output.setPlainText(summary_text or "No summary returned.")

        if issues:
            issues_text = "\n".join(f"- {item}" for item in issues)
        else:
            issues_text = "No issues found."
        self.ui.ai_issues_output.setPlainText(issues_text)

        if recommendations:
            recs_text = "\n".join(f"- {item}" for item in recommendations)
        else:
            recs_text = "No recommendations found."
        self.ui.ai_recommendations_output.setPlainText(recs_text)

    def run_ai_analysis(self):
        range_text = self.ui.analysis_range_combo.currentText()
        metric_text = self.ui.analysis_metric_combo.currentText()

        series = self.analysis_service.load_series(range_text, metric_text)
        min_points = max(1, int(series.get("min_points", 2)))
        if len(series.get("points", [])) < min_points:
            self.analysis_has_enough_data = False
            self.set_ai_status("Not enough data points for AI analysis")
            self.update_ai_button_state(range_text)
            return

        self.analysis_has_enough_data = True
        remaining = self.cooldown_remaining(range_text)
        if remaining.total_seconds() > 0:
            hours = int(remaining.total_seconds() // 3600)
            minutes = int((remaining.total_seconds() % 3600) // 60)
            self.set_ai_status(f"Cooldown ({hours:02d}:{minutes:02d} left)")
            self.update_ai_button_state(range_text)
            return

        telemetry = self.analysis_service.ai_payload(series, range_text, metric_text)

        if not self.confirm_ai_analysis(range_text, metric_text):
            self.set_ai_status("Cancelled")
            return

        self.start_ai_analysis(range_text, metric_text, telemetry)

    def export(self):
        try:
            range_text = self.ui.analysis_range_combo.currentText()
            metric_text = self.ui.analysis_metric_combo.currentText()
            series = self.analysis_service.load_series(range_text, metric_text)
            self.analysis_has_enough_data = self.series_has_enough_data(series)
            self.update_export_button_state(range_text)

            if not self.analysis_has_enough_data:
                QMessageBox.warning(
                    self.ui.analysis_page,
                    "Export Unavailable",
                    (
                        f"There is not enough data to export a report for {range_text} yet.\n\n"
                        "Please keep the application running to collect more data."
                    ),
                )
                return

            range_key = self.analysis_service.range_key(range_text)
            default_filename = f"analysis_report_{range_key}_{datetime.now().strftime('%d-%m-%Y')}.pdf"
            path, _ = QFileDialog.getSaveFileName(
                self.ui.analysis_page,
                "Export Analysis Report",
                default_filename,
                "PDF Files (*.pdf)",
                options=QFileDialog.Option.DontUseNativeDialog,
            )
            if not path:
                return
            if not path.lower().endswith(".pdf"):
                path = f"{path}.pdf"

            generated_at = datetime.now()
            ai_included = bool(self.last_ai_analysis_text)

            trend_alerts = []
            for i in range(self.ui.bottleneck_indicators_list.count()):
                trend_alerts.append(self.ui.bottleneck_indicators_list.item(i).text())

            recommendations = []
            for row in range(self.ui.recommendations_table.rowCount()):
                values = []
                for col in range(self.ui.recommendations_table.columnCount()):
                    item = self.ui.recommendations_table.item(row, col)
                    values.append(item.text() if item else "")
                while len(values) < 5:
                    values.append("")
                recommendations.append(values[:5])

            ai_text = ""
            if self.last_ai_analysis_text:
                ai_text = self.analysis_service.ai_export_text(self.last_ai_analysis_text)

            self.analysis_service.export_pdf_report(
                path=path,
                generated_at=generated_at,
                range_text=range_text,
                metric_text=metric_text,
                trend_alerts=trend_alerts,
                recommendations=recommendations,
                ai_text=ai_text,
                summary_cpu=self.ui.analysis_graph_summary_cpu.text(),
                summary_ram=self.ui.analysis_graph_summary_ram.text(),
                summary_disk=self.ui.analysis_graph_summary_disk.text(),
                ai_included=ai_included,
            )
        except Exception as exc:
            QMessageBox.warning(
                self.ui.analysis_page,
                "Export Failed",
                f"Could not export analysis report.\n\n{exc}",
            )
