import json
import math
from dataclasses import dataclass
from datetime import datetime, timedelta

import pyqtgraph as pg
from PySide6.QtCore import QObject, QSettings, Qt, QThread, Signal, QRunnable, QThreadPool, QTimer, QEvent
from PySide6.QtGui import QCursor
from PySide6.QtWidgets import QFileDialog, QHeaderView, QMessageBox, QTableWidgetItem, QToolTip, QWidget, QTabWidget

from app.services.utilities import hover_tip_allowed
from app.services.analysis_service import AnalysisService
from app.services import ai_provider_service as ai
from app.services.ai_report_format import render_section
from app.pages.analysis_widgets import install_analysis_controls
from app.pages.upgrade_widgets import sensor_status


@dataclass(frozen=True)
class DisplayUnits:
    unit: str
    def get_temperature_unit(self):
        return self.unit
    def get_temp_unit_label(self, degree_symbol=True):
        return ("\u00b0" if degree_symbol else "") + self.unit
    def convert_temperature(self, value):
        return None if value is None else value * 9 / 5 + 32 if self.unit == "F" else value


class SeriesSignals(QObject):
    finished = Signal(int, dict)
    failed = Signal(int, str)


class SeriesWorker(QRunnable):
    def __init__(self, generation, range_text, metric_text, unit):
        super().__init__()
        self.generation = generation
        self.range_text, self.metric_text, self.unit = range_text, metric_text, unit
        self.signals = SeriesSignals()

    def run(self):
        try:
            service = AnalysisService(DisplayUnits(self.unit))
            self.signals.finished.emit(self.generation, service.load_series(self.range_text, self.metric_text))
        except Exception as exc:
            self.signals.failed.emit(self.generation, str(exc))


class AIAnalysisWorker(QObject):
    finished = Signal(str)
    failed = Signal(str)

    def __init__(self, analysis_service, config, api_key, telemetry_payload, timeout=30):
        super().__init__()
        self.analysis_service = analysis_service
        self.config = config
        self._api_key = api_key
        self.telemetry_payload = telemetry_payload
        self.timeout = timeout

    def run(self):
        try:
            analysis_text = self.analysis_service.run_ai(
                config=self.config,
                api_key=self._api_key,
                telemetry_payload=self.telemetry_payload,
                timeout=self.timeout,
            )
        except Exception as exc:
            self.failed.emit(str(exc))
            return
        finally:
            self._api_key = ""

        self.finished.emit(analysis_text)



class AnalysisPage(QObject):
    bottlenecks_requested = Signal()
    series_updated = Signal(dict)
    # defaults to not async for testing purposes since QTest doesnt handle threads well
    use_async_ai = False

    def __init__(self, ui, monitoring_service):
        super().__init__()
        self.ui = ui
        self.monitoring_service = monitoring_service
        self.analysis_service = AnalysisService(monitoring_service)
        self.settings = QSettings("SeeSyst", "SeeSyst")
        self.ai_cache_key = "analysis/ai_cache_v3"
        self.current_series = None
        self.current_context = None
        self.series_loading = False
        self.series_generation = 0
        self.use_async_series = True
        self.series_pool = QThreadPool(self)
        self.series_pool.setMaxThreadCount(1)
        self.refresh_timer = QTimer(self)
        self.refresh_timer.setSingleShot(True)
        self.refresh_timer.timeout.connect(self._start_series_load)
        self.theme_timer = QTimer(self)
        self.theme_timer.setSingleShot(True)
        self.theme_timer.timeout.connect(self._apply_plot_palette)
        self.shutting_down = False
        self.last_series_refresh = datetime.min
        install_analysis_controls(self)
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
        self.ui.analysis_page.installEventFilter(self)
        self.setup_recs_table()
        self.bind()
        self.refresh()

    def bind(self):
        self.ui.analysis_range_combo.currentIndexChanged.connect(self.refresh)
        self.ui.analysis_metric_combo.currentIndexChanged.connect(self.refresh)
        self.ui.export_report_button.clicked.connect(self.export)
        self.ui.run_ai_analysis_button.clicked.connect(self.run_ai_analysis)
        self.monitoring_service.temp_unit_changed.connect(self.unit_changed)
        self.monitoring_service.stats_updated.connect(self.update_ai_configuration)
        self.monitoring_service.stats_updated.connect(self.on_stats_updated)
        self.ui.stacked_widget.currentChanged.connect(self.on_page_changed)
        if hasattr(self.monitoring_service, "history_loaded"):
            self.monitoring_service.history_loaded.connect(self.refresh)
        if hasattr(self.monitoring_service, "data_cleared"):
            self.monitoring_service.data_cleared.connect(self.on_data_cleared)
        self.refresh_button.clicked.connect(self.refresh)
        self.smoothing_checkbox.toggled.connect(lambda _checked: self.render(self.current_series, self.ui.analysis_range_combo.currentText()) if self.current_series else None)
        for key, checkbox in self.analysis_checkbox_map.items():
            checkbox.toggled.connect(
                lambda checked, k=key: self.series_curves[k].setVisible(
                    checked and k in self.active_analysis_keys
                )
            )

    def setup_plot(self):
        self.colors = {"cpu_usage": "#2579c2", "gpu_usage": "#b45de6", "ram_usage": "#35b96c",
                       "disk_usage": "#db922f", "cpu_temp": "#d94848", "gpu_temp": "#e368a0"}
        self.plots = {}
        self.chart_tabs = QTabWidget(self.ui.analysis_chart_container)
        self.chart_tabs.setAccessibleName("Analysis chart categories")
        self.ui.analysis_chart_container_layout.addWidget(self.chart_tabs, 1)
        self.chart_user_ranges = set()
        self.chart_range_key = None
        for category, label in (("usage", "Utilisation (%)"), ("thermals", "Temperature"), ("storage", "Used capacity (%)")):
            plot = pg.PlotWidget(axisItems={"bottom": pg.DateAxisItem(orientation="bottom")})
            plot.showGrid(x=False, y=True, alpha=0.2)
            plot.setLabel("left", label)
            plot.setLabel("bottom", "Time")
            plot.setMenuEnabled(False)
            plot.setMouseEnabled(x=True, y=False)
            plot.getViewBox().sigRangeChangedManually.connect(lambda _axes, key=category: self.chart_user_ranges.add(key))
            plot.setDownsampling(auto=False, mode="peak")
            plot.setClipToView(True)
            plot.setMinimumHeight(180)
            plot.wheelEvent = lambda event: event.ignore()
            plot.scene().sigMouseMoved.connect(lambda pos, target=plot: self.handle_plot_hover(pos, target))
            if category != "thermals":
                plot.setYRange(0, 100, padding=0.02)
            self.plots[category] = plot
            self.chart_tabs.addTab(plot, {"usage": "Usage", "thermals": "Temperatures", "storage": "Storage"}[category])
        self.analysis_plot = self.plots["usage"]
        self.ui.analysis_chart_placeholder.setVisible(True)
        self.series_curves = {}
        self.curve_plots = {}
        for key, color in self.colors.items():
            category = "thermals" if key.endswith("_temp") else "storage" if key == "disk_usage" else "usage"
            plot = self.plots[category]
            curve = plot.plot([], [], pen=pg.mkPen(color, width=2), symbol="o", symbolSize=5,
                              symbolBrush=color, symbolPen=pg.mkPen(color, width=1))
            curve.setDownsampling(auto=False)
            curve.setVisible(False)
            self.series_curves[key] = curve
            self.curve_plots[key] = plot
        self.active_analysis_keys = set()
        self.analysis_checkbox_map = {
            "cpu_usage": self.ui.show_cpu_analysis, "gpu_usage": self.ui.show_gpu_analysis,
            "ram_usage": self.ui.show_ram_analysis, "disk_usage": self.ui.show_disk_analysis,
            "cpu_temp": self.ui.show_cpu_temp_analysis, "gpu_temp": self.ui.show_gpu_temp_analysis}
        for checkbox in self.analysis_checkbox_map.values():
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

    def eventFilter(self, target, event):
        if (not self.shutting_down and target is self.ui.analysis_page
                and event.type() in (QEvent.Type.PaletteChange, QEvent.Type.StyleChange)):
            self.theme_timer.start(0)
        return super().eventFilter(target, event)

    def _apply_plot_palette(self):
        palette = self.ui.analysis_page.palette()
        for plot in self.plots.values():
            plot.setBackground(palette.color(self.ui.analysis_page.backgroundRole()))
            for axis in ("left", "bottom"):
                plot.getAxis(axis).setTextPen(palette.color(self.ui.analysis_page.foregroundRole()))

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
        self.series_generation += 1
        context = (self.ui.analysis_range_combo.currentText(), self.ui.analysis_metric_combo.currentText(),
                   self.monitoring_service.get_temperature_unit())
        if (self.current_series is not None and self.current_context is not None and not self.series_loading
                and context[0] == self.current_context[0] and context[2] == self.current_context[2]
                and context[1] != self.current_context[1]):
            # Every snapshot already contains all metrics. Focus is a local
            # presentation change and does not require another database read.
            keys = self.analysis_service.metric_list(self.analysis_service.metric_key(context[1]))
            statistics = self.current_series.get("statistics", {})
            enough = statistics.get("sample_count", 0) >= 100 and any(statistics.get("metrics", {}).get(key, {}).get("count", 0) >= 100 for key in keys)
            self.current_series = {**self.current_series, "keys": keys, "enough_data": enough}
            self.current_context = context
            self._display_series()
            return
        self.series_loading = True
        self.analysis_has_enough_data = False
        self.ui.run_ai_analysis_button.setEnabled(False)
        self.ui.export_report_button.setEnabled(False)
        self.overview.status.setText("Updating readings… Previous readings stay visible until the refresh finishes." if self.current_series else
                                     "Loading monitoring history…")
        self.refresh_timer.start(150)

    def _start_series_load(self):
        self.series_pool.clear()
        range_text = self.ui.analysis_range_combo.currentText()
        metric_text = self.ui.analysis_metric_combo.currentText()
        self.requested_context = (range_text, metric_text, self.monitoring_service.get_temperature_unit())
        worker = SeriesWorker(self.series_generation, *self.requested_context)
        worker.signals.finished.connect(self._on_series_loaded)
        worker.signals.failed.connect(self._on_series_failed)
        self.series_pool.start(worker)

    def _on_series_failed(self, generation, error):
        if generation != self.series_generation:
            return
        self.series_loading = False
        retained = f" Still showing {self.current_context[0]} / {self.current_context[1]} from the last successful refresh." if self.current_series else ""
        self.overview.status.setText(f"Could not refresh readings. Try Refresh again.{retained}")
        self.overview.status.setToolTip(error)
        if self.current_series is None:
            self.set_plot_visible(False, "History is unavailable. Check monitoring status and try Refresh.")

    def _on_series_loaded(self, generation, series):
        if generation != self.series_generation:
            return
        self.current_series = series
        self.current_context = self.requested_context
        self.series_loading = False
        self.last_series_refresh = datetime.now()
        self._display_series()

    def _display_series(self):
        series = self.current_series
        scrollbar = self.ui.analysis_scroll.verticalScrollBar()
        position = scrollbar.value()
        contents = self.ui.analysis_scroll_contents
        contents.setUpdatesEnabled(False)
        try:
            self._update_series_widgets(series)
            contents.layout().activate()
            scrollbar.setValue(position)
        finally:
            contents.setUpdatesEnabled(True)
        self.series_updated.emit(series)

    def _update_series_widgets(self, series):
        range_text, _metric_text, _unit = self.current_context
        self.analysis_has_enough_data = self.series_has_enough_data(series)
        self.render(series, range_text)
        self.set_summary(series)
        self.set_bottlenecks(series)
        self.set_recommendations(series)
        self.overview.update_overview(self.analysis_service, series, self.current_context)
        self.overview.sensor_banner.set_status(sensor_status())
        self.resource_panel.set_history(series.get("process_resources"), _metric_text, range_text)
        updated = series.get("generated_at")
        self.overview.status.setText(f"Readings updated {updated:%d %b %H:%M}. Focus highlights the selected measurements." if updated else "Readings are ready.")
        self.overview.status.setToolTip("")
        self.ui.ai_analysis_range_value.setText(range_text)
        if not self.ai_in_progress:
            self.load_ai_for_range(range_text)
        self.update_export_button_state(range_text)

    def on_page_changed(self, _index):
        if self.ui.stacked_widget.currentWidget() is self.ui.analysis_page:
            self.refresh()

    def on_stats_updated(self, _stats):
        window = self.ui.analysis_page.window()
        if not window.isVisible() or window.isMinimized():
            return
        if (self.ui.stacked_widget.currentWidget() is self.ui.analysis_page
                and (datetime.now() - self.last_series_refresh).total_seconds() >= 30
                and not self.refresh_timer.isActive() and not self.series_pool.activeThreadCount()):
            self.refresh()

    def on_data_cleared(self):
        self.clear_ai_cache()
        self.current_series = None
        self.current_context = None
        self.clear_plot_curves()
        self.overview.clear_findings()
        self.resource_panel.set_history({}, self.ui.analysis_metric_combo.currentText(), self.ui.analysis_range_combo.currentText())
        self.overview.update_overview(self.analysis_service, {}, (self.ui.analysis_range_combo.currentText(),
                                      self.ui.analysis_metric_combo.currentText(), self.monitoring_service.get_temperature_unit()))
        self.refresh()

    def shutdown(self):
        self.shutting_down = True
        self.theme_timer.stop()
        self.series_generation += 1
        self.refresh_timer.stop()
        self.series_pool.clear()
        self.series_pool.waitForDone()
        if self.ai_thread is not None and self.ai_thread.isRunning():
            self.ai_thread.requestInterruption()
            self.ai_thread.quit()
            self.ai_thread.wait()

    def action_series(self, range_text, metric_text):
        if getattr(self, "use_async_series", False):
            if (getattr(self, "series_loading", False) or self.current_context !=
                    (range_text, metric_text, self.monitoring_service.get_temperature_unit())):
                return {"points": [], "enough_data": False}
            return self.current_series or {"points": [], "enough_data": False}
        return self.analysis_service.load_series(range_text, metric_text)

    def series_has_enough_data(self, series):
        if "enough_data" in series:
            return bool(series["enough_data"])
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
        self.ai_cache_epoch = getattr(self, "ai_cache_epoch", 0) + 1
        for key in (self.ai_cache_key, "analysis/ai_cache_v2", "analysis/ai_cache_by_range"):
            self.settings.remove(key)
        self.settings.sync()
        self.last_ai_analysis_text = ""

        range_combo = getattr(self.ui, "analysis_range_combo", None)
        if range_combo is not None and hasattr(range_combo, "currentText"):
            self.load_ai_for_range(range_combo.currentText())

    def range_slot(self, range_text):
        return self.analysis_service.range_key(range_text)

    def cache_slot(self, range_text, metric_text=None, unit=None, provider_identity=None):
        metric_text = metric_text or self.ui.analysis_metric_combo.currentText()
        unit = unit or (self.monitoring_service.get_temperature_unit() if hasattr(self, "monitoring_service") else "C")
        identity = provider_identity or ai.load_config(self.settings).identity
        return f"{self.range_slot(range_text)}|{metric_text}|{unit}|{identity}"

    def ai_configuration_error(self):
        try:
            config = ai.load_config(self.settings).validate()
            if not config.local and not ai.has_api_key(config):
                return "Add an API key in Settings > AI analysis."
        except (ValueError, OSError) as exc:
            return str(exc)
        return ""

    def update_ai_configuration(self, _stats=None):
        self.update_ai_button_state(self.ui.analysis_range_combo.currentText())

    def on_ai_configuration_changed(self):
        self.last_ai_analysis_text = ""
        self.load_ai_for_range(self.ui.analysis_range_combo.currentText())

    def ai_confirmation_message(self, range_text, metric_text):
        config = ai.load_config(self.settings)
        return (f"Run AI analysis for {range_text} / {metric_text}?\n\n"
                f"Send the selected telemetry summary, findings, and available top-app basenames/resource summaries directly to {config.label} using {config.model}.\n"
                f"Destination: {config.url}\n\n"
                "This uses your API account and may incur provider charges. No SeeSyst relay is used. "
                "Your API key is sent only as authentication, not included in the telemetry.\n\n"
                "AI analysis can make mistakes. Continue?")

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
        error = self.ai_configuration_error()
        if error:
            self.ui.run_ai_analysis_button.setEnabled(False)
            self.ui.run_ai_analysis_button.setText("Configure AI in Settings")
            self.ui.run_ai_analysis_button.setToolTip(error)
            self.set_ai_status("Setup required")
            return
        self.ui.run_ai_analysis_button.setEnabled(self.analysis_has_enough_data)
        self.ui.run_ai_analysis_button.setText("Run AI Analysis" if self.analysis_has_enough_data else "Not enough data")
        self.ui.run_ai_analysis_button.setToolTip("Requests use your own provider account. You review the destination before sending.")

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

        try:
            config = ai.load_config(self.settings).validate()
            api_key = ai.get_api_key(config)
        except Exception as exc:
            self.set_ai_status(str(exc))
            return
        self.ai_in_progress = True
        self.pending_ai_provider_identity = config.identity
        self.pending_ai_provider_label = config.label
        self.pending_ai_model = config.model
        self.pending_ai_range_text = range_text
        self.pending_ai_metric_text = metric_text
        self.pending_ai_unit = self.monitoring_service.get_temperature_unit() if hasattr(self, "monitoring_service") else "C"
        self.pending_ai_revision = telemetry.get("data_revision")
        self.pending_ai_cache_epoch = getattr(self, "ai_cache_epoch", 0)
        self.ui.run_ai_analysis_button.setEnabled(False)
        self.ui.run_ai_analysis_button.setText("Running...")
        if not getattr(self, "last_ai_analysis_text", ""):
            self.set_ai_sections("Generating AI analysis...", [], [])
        self.set_ai_status("Running")

        if not self.use_async_ai:
            self.run_ai_analysis_sync(range_text, telemetry, config, api_key)
            return

        self.ai_thread = QThread()
        self.ai_worker = AIAnalysisWorker(self.analysis_service, config, api_key, telemetry)
        self.ai_worker.moveToThread(self.ai_thread)

        self.ai_worker.finished.connect(self.on_ai_analysis_finished)
        self.ai_worker.failed.connect(self.on_ai_analysis_failed)
        self.ai_worker.finished.connect(self.ai_thread.quit)
        self.ai_worker.failed.connect(self.ai_thread.quit)
        self.ai_worker.finished.connect(self.ai_worker.deleteLater)
        self.ai_worker.failed.connect(self.ai_worker.deleteLater)
        self.ai_thread.finished.connect(self.on_ai_thread_done)
        self.ai_thread.finished.connect(self.ai_thread.deleteLater)
        self.ai_thread.started.connect(self.ai_worker.run)
        self.ai_thread.start()

    def run_ai_analysis_sync(self, range_text, telemetry, config, api_key):
        try:
            analysis_text = self.analysis_service.run_ai(
                config=config,
                api_key=api_key,
                telemetry_payload=telemetry,
            )
        except Exception as exc:
            self.on_ai_analysis_failed(str(exc))
            return

        self.on_ai_analysis_finished(analysis_text)

    def on_ai_analysis_finished(self, analysis_text):
        range_text = getattr(self, "pending_ai_range_text", None) or self.ui.analysis_range_combo.currentText()
        metric_text = getattr(self, "pending_ai_metric_text", None) or self.ui.analysis_metric_combo.currentText()
        unit = getattr(self, "pending_ai_unit", "C")
        self.ai_in_progress = False
        if getattr(self, "pending_ai_cache_epoch", 0) != getattr(self, "ai_cache_epoch", 0):
            return  # Deleted history must not reappear when an older request finishes.
        cache = self.ai_cache()
        cache[self.cache_slot(range_text, metric_text, unit, getattr(self, "pending_ai_provider_identity", None))] = {
            "analysis": analysis_text, "created_at": datetime.now().isoformat(timespec="seconds"),
            "data_revision": getattr(self, "pending_ai_revision", None),
            "provider": getattr(self, "pending_ai_provider_label", ""), "model": getattr(self, "pending_ai_model", ""),
        }
        self.save_ai_cache(cache)
        self.load_ai_for_range(self.ui.analysis_range_combo.currentText())

    def on_ai_analysis_failed(self, error_text):
        self.ai_in_progress = False
        range_text = self.ui.analysis_range_combo.currentText()
        if (getattr(self, "pending_ai_provider_identity", ai.load_config(self.settings).identity) != ai.load_config(self.settings).identity
                or getattr(self, "pending_ai_cache_epoch", 0) != getattr(self, "ai_cache_epoch", 0)):
            self.load_ai_for_range(range_text)
            return
        if (getattr(self, "pending_ai_range_text", range_text) == range_text
                and getattr(self, "pending_ai_metric_text", self.ui.analysis_metric_combo.currentText()) == self.ui.analysis_metric_combo.currentText()):
            self.last_ai_analysis_text = None
            self.set_ai_sections(f"AI analysis failed: {error_text}", [], [])
            self.set_ai_status("Failed")
        self.update_ai_button_state(range_text)

    def on_ai_thread_done(self):
        self.ai_thread = None
        self.ai_worker = None
        self.pending_ai_range_text = None

    def load_ai_for_range(self, range_text):
        cache = self.ai_cache()
        key = self.cache_slot(range_text)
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
            revision = (getattr(self, "current_series", None) or {}).get("data_revision")
            older = bool(revision and entry.get("data_revision") != revision)
            self.set_ai_status("Cached - older observations" if older else "Loaded")
            context_label = getattr(self.ui, "ai_analysis_range_value", None)
            if context_label is not None:
                source = f"{entry.get('provider', '')} / {entry.get('model', '')}"
                context_label.setText(f"{range_text} | {source} | Generated {entry.get('created_at', 'earlier')}" + (" | Older observations" if older else ""))
        else:
            self.last_ai_analysis_text = ""
            self.set_ai_sections("No analysis generated for this range yet.", [], [])
            self.set_ai_status("Ready")

        self.update_ai_button_state(range_text)

    def render(self, series, range_text):
        points = series["points"]
        self.active_analysis_keys = set(series["keys"])
        self.hover_points = points
        enough_data = bool(points)
        self.set_plot_visible(enough_data, "No history available for this period. Enable monitoring to begin collecting observations.")
        if not points:
            self.clear_plot_curves()
            return
        if self.chart_range_key != series.get("range_key"):
            self.chart_user_ranges.clear()
            self.chart_range_key = series.get("range_key")
        timestamps = [point["ts"].timestamp() for point in points]
        gap_seconds = {"1h": 90, "24h": 1350}.get(series.get("range_key"), 86400 * 1.5)
        if series.get("range_key") in ("6m", "1y"):
            gap_seconds = 86400 * 40
        for key, curve in self.series_curves.items():
            if key not in self.active_analysis_keys:
                curve.setVisible(False)
                continue
            xs, ys = [], []
            for idx, point in enumerate(points):
                if idx and timestamps[idx] - timestamps[idx - 1] > gap_seconds:
                    xs.append((timestamps[idx] + timestamps[idx - 1]) / 2)
                    ys.append(float("nan"))
                xs.append(timestamps[idx])
                value = point.get(key)
                ys.append(float(value) if value is not None else float("nan"))
            if self.smoothing_checkbox.isChecked():
                previous = None
                for index, value in enumerate(ys):
                    if not math.isfinite(value):
                        previous = None
                    else:
                        previous = value if previous is None else 0.35 * value + 0.65 * previous
                        ys[index] = previous
            curve.setData(xs, ys, connect="finite")
            curve.setVisible(self.analysis_checkbox_map[key].isChecked())
        for index, (category, plot) in enumerate(self.plots.items()):
            visible = any(self.curve_plots[key] is plot and key in self.active_analysis_keys for key in self.series_curves)
            self.chart_tabs.setTabEnabled(index, visible)
            span = max(3600, timestamps[-1] - timestamps[0])
            if category not in self.chart_user_ranges:
                plot.setXRange(timestamps[0] - span * 0.02, timestamps[-1] + span * 0.02, padding=0)
        self.plots["thermals"].setLabel("left", f"Temperature ({self.monitoring_service.get_temp_unit_label()})")
        self._apply_plot_palette()

    def handle_plot_hover(self, scene_pos, plot=None):
        from bisect import bisect_left
        plot = plot or self.analysis_plot
        if not hover_tip_allowed(plot) or not self.hover_points:
            QToolTip.hideText()
            return
        view = plot.getViewBox()
        view_pos = view.mapSceneToView(scene_pos)
        best, best_distance = None, 12.0
        for key, curve in self.series_curves.items():
            if self.curve_plots[key] is not plot or not curve.isVisible():
                continue
            xs, ys = curve.getData()
            if xs is None:
                continue
            candidate = bisect_left(xs, view_pos.x())
            for idx in (candidate - 1, candidate):
                if idx < 0 or idx >= len(xs) or not math.isfinite(float(ys[idx])):
                    continue
                point = view.mapViewToScene(pg.Point(float(xs[idx]), float(ys[idx])))
                distance = ((point.x() - scene_pos.x()) ** 2 + (point.y() - scene_pos.y()) ** 2) ** 0.5
                if distance < best_distance:
                    best, best_distance = (key, float(xs[idx]), float(ys[idx])), distance
        if best is None:
            QToolTip.hideText()
            return
        key, timestamp, displayed = best
        index = next((idx for idx, point in enumerate(self.hover_points) if point["ts"].timestamp() == timestamp), None)
        if index is not None:
            original = self.hover_points[index].get(key)
            message = f"{datetime.fromtimestamp(timestamp):%d %b %Y %H:%M}\n{key.replace('_', ' ').title()} bucket average: {self.format_tooltip_value(key, original)}"
            if self.smoothing_checkbox.isChecked():
                message += f"\nSmoothed display: {self.format_tooltip_value(key, displayed)}"
            QToolTip.showText(QCursor.pos(), message, plot)

    def show_point_tooltip(self, key, idx):
        if not hover_tip_allowed(self.analysis_plot):
            QToolTip.hideText()
            return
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
        self.ui.analysis_chart_placeholder.setText("" if visible else message)
        # A reserved status line and chart tabs keep the same geometry for
        # loading, empty history, filter changes, and completed refreshes.
        self.ui.analysis_chart_placeholder.setVisible(True)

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
        if not series.get("points"):
            for label in labels:
                label.clear()
                label.setVisible(False)
            return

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
        # Placeholder and status messages get a compact box instead of a large empty report area.
        has_report = bool(issues or recommendations)
        outputs = self.ui.ai_analysis_outputs
        if getattr(outputs, "_has_report", None) != has_report and hasattr(outputs, "setFixedHeight"):
            outputs._has_report = has_report
            outputs.setFixedHeight(300 if has_report else 110)
            if callable(getattr(outputs, "tabBar", None)):
                outputs.tabBar().setVisible(has_report)
                if not has_report:
                    outputs.setCurrentIndex(0)
        values = ((self.ui.ai_summary_output, summary_text or "No summary returned.", "summary"),
                  (self.ui.ai_issues_output, issues or ["No findings returned; this does not establish that the system is healthy."], "issues"),
                  (self.ui.ai_recommendations_output, recommendations or ["No next steps returned."], "recommendations"))
        for widget, content, kind in values:
            html = render_section(content, kind)
            if getattr(widget, "_report_html", None) == html:
                continue
            scrollbar = widget.verticalScrollBar() if callable(getattr(widget, "verticalScrollBar", None)) else None
            position = scrollbar.value() if scrollbar else 0
            widget.setHtml(html)
            widget._report_html = html
            if scrollbar:
                scrollbar.setValue(position)

    def run_ai_analysis(self):
        range_text = self.ui.analysis_range_combo.currentText()
        metric_text = self.ui.analysis_metric_combo.currentText()

        series = self.action_series(range_text, metric_text)
        if not self.series_has_enough_data(series):
            self.analysis_has_enough_data = False
            self.set_ai_status("Not enough data points for AI analysis")
            self.update_ai_button_state(range_text)
            return

        self.analysis_has_enough_data = True
        error = self.ai_configuration_error()
        if error:
            self.set_ai_status(error)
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
            series = self.action_series(range_text, metric_text)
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

            trend_alerts = self.analysis_service.analysis_rules(series) if hasattr(self.analysis_service, "analysis_rules") else []
            recommendations = self.analysis_service.recommendation_rows(series) if hasattr(self.analysis_service, "recommendation_rows") else []
            summary = self.analysis_service.summary_labels(series) if hasattr(self.analysis_service, "summary_labels") else {
                "cpu": self.ui.analysis_graph_summary_cpu.text(), "ram": self.ui.analysis_graph_summary_ram.text(),
                "disk": self.ui.analysis_graph_summary_disk.text()}
            if "statistics" in series:
                summary["cpu"] += f" | Coverage {series.get('coverage', 0):.1%}; approximately {series.get('observed_seconds', 0) / 3600:.1f} sampled hours."
            ai_text = ""
            if self.last_ai_analysis_text:
                ai_text = self.analysis_service.ai_export_text(self.last_ai_analysis_text)
                entry = self.ai_cache().get(self.cache_slot(range_text), {})
                if entry.get("created_at"):
                    ai_text = f"AI report: {entry.get('provider', '')} / {entry.get('model', '')}; generated {entry['created_at']} (cached observations).\n\n" + ai_text

            self.analysis_service.export_pdf_report(
                path=path,
                generated_at=generated_at,
                range_text=range_text,
                metric_text=metric_text,
                trend_alerts=trend_alerts,
                recommendations=recommendations,
                ai_text=ai_text,
                summary_cpu=summary["cpu"],
                summary_ram=summary["ram"],
                summary_disk=summary["disk"],
                ai_included=ai_included,
                measurements=self.analysis_service.measurement_rows(series) if hasattr(self.analysis_service, "measurement_rows") else None,
                weekly_comparison={"summary": self.analysis_service.weekly_summary(series),
                    "rows": [(row["label"], row["current_text"], row["previous_text"], row["change_text"]) for row in self.analysis_service.weekly_rows(series)]}
                    if series.get("weekly_comparison") else None,
                process_resources=series.get("process_resources"),
            )
        except Exception as exc:
            QMessageBox.warning(
                self.ui.analysis_page,
                "Export Failed",
                f"Could not export analysis report.\n\n{exc}",
            )
