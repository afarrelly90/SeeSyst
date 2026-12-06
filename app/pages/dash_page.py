from datetime import datetime, timedelta

import pyqtgraph as pg
from PySide6.QtCore import QTimer, Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QComboBox,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QListWidgetItem,
    QVBoxLayout,
)

from app.pages.upgrade_widgets import Card, Meter, text_label, tone

from app.services.alert_service import AlertService
from app.services.dashboard_service import DashboardService
from app.services.utilities import format_metric
from app.services.utilities import get_greeting_message
from app.services.utilities import configure_plot_curve_rendering
from app.services.utilities import configure_plot_widget_rendering
from app.services.utilities import apply_neutral_plot_theme


TILE_NAMES = (("cpu", "Processor"), ("gpu", "Graphics card"), ("ram", "Memory"), ("disk", "Storage"))
HEALTH_HEADLINES = {
    "Excellent": "Your PC is running smoothly",
    "Good": "Your PC is in good shape",
    "Fair": "Your PC is working hard",
    "Poor": "Your PC is under strain",
    "Critical": "Your PC needs attention",
}
HEALTH_TONES = {"Excellent": "good", "Good": "good", "Fair": "warning", "Poor": "warning", "Critical": "critical"}
# Usage and temperature levels where a tile turns amber or red. Matches the dashboard health rules.
TILE_LIMITS = {"cpu": (75, 90), "gpu": (80, 95), "ram": (80, 90), "disk": (80, 90)}
TEMP_LIMITS = (80, 90)


def hide_layout_item(item):
    widget = item.widget()
    if widget is not None:
        widget.hide()
        return
    child = item.layout()
    if child is not None:
        for index in range(child.count()):
            hide_layout_item(child.itemAt(index))


def join_parts(*parts):
    return " · ".join(part for part in parts if part)


def tile_tone(key, stats):
    value = stats.get(key)
    if not isinstance(value, (int, float)):
        return "quiet"
    warn, critical = TILE_LIMITS[key]
    state = "critical" if value >= critical else "warning" if value >= warn else "accent"
    temp = stats.get(f"{key}_temp") if key in ("cpu", "gpu") else None
    if isinstance(temp, (int, float)) and temp > 0:
        if temp >= TEMP_LIMITS[1]:
            state = "critical"
        elif temp >= TEMP_LIMITS[0] and state == "accent":
            state = "warning"
    return state


def breakdown_state(line):
    """Split 'CPU: Stable usage…' into a short badge word, a tone and the sentence."""
    _name, _, text = str(line).partition(":")
    text = text.strip() or str(line)
    lowered = text.lower()
    if "no data" in lowered or "no telemetry" in lowered:
        return "No data", "quiet", "No reading yet."
    if lowered.startswith("stable"):
        return "OK", "good", text
    if "critical" in lowered or "thermal alert" in lowered or "heavy usage" in lowered:
        return "Alert", "critical", text
    if "elevated" in lowered or "high usage" in lowered:
        return "Watch", "warning", text
    return "OK", "good", text


def trend_line(text):
    """The service writes one fact per line. The dashboard shows them as one short sentence."""
    lines = [line.strip() for line in str(text).splitlines() if line.strip()]
    averages = [line.replace("Average ", "") for line in lines
                if line.startswith("Average ") and "Unavailable" not in line]
    others = [line for line in lines if not line.startswith("Average ")]
    parts = []
    if averages:
        parts.append("Averages in this window: " + ", ".join(averages) + ".")
    parts.extend(others)
    return " ".join(parts)


class LiveTile(Card):
    """One live reading: name, big value, a gliding bar and one short detail line. Click to open Monitoring."""

    def __init__(self, name, on_click=None):
        super().__init__()
        self.setProperty("clickable", True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setToolTip("Open Monitoring for charts and details")
        self.on_click = on_click
        self.box.setSpacing(6)
        self.name = text_label(name.upper(), "eyebrow")
        self.value = text_label("–", "metric")
        self.meter = Meter(self)
        self.detail = text_label("No reading yet", "muted")
        for widget in (self.name, self.value, self.meter, self.detail):
            self.box.addWidget(widget)
        for label in (self.name, self.value, self.detail):
            label.setTextInteractionFlags(Qt.TextInteractionFlag.NoTextInteraction)

    def set_reading(self, value, detail, state="accent"):
        if isinstance(value, (int, float)):
            text = f"{value:.0f}%"
            fraction = value / 100.0
        else:
            text, fraction, state = "–", 0.0, "quiet"
        if self.value.text() != text:
            self.value.setText(text)
        if self.detail.text() != (detail or "No reading yet"):
            self.detail.setText(detail or "No reading yet")
        tone(self.value, state)
        self.meter.set_value(fraction, state)

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton and self.on_click and self.rect().contains(event.position().toPoint()):
            self.on_click()
        super().mouseReleaseEvent(event)


class DashPage:
    def __init__(self, ui, monitoring_service, alert_service=None):
        self.ui = ui
        self.monitoring_service = monitoring_service
        self.alert_service = alert_service or AlertService()
        self.dashboard_service = DashboardService(self.monitoring_service)
        self.time_window_dropdowns = []

        self.setup_dashboard_ui()
        self.bind_signals()
        self.refresh_dashboard()

        self.greeting_timer = QTimer()
        self.greeting_timer.timeout.connect(self.update_greeting)
        self.update_greeting()
        self.greeting_timer.start(60 * 60 * 1000) # update greeting every hour

    def bind_signals(self):
        self.monitoring_service.stats_updated.connect(self.update_live_stats)
        self.monitoring_service.temp_unit_changed.connect(self.on_temp_changed)
        self.monitoring_service.data_cleared.connect(self.on_data_cleared)
        self.ui.stacked_widget.currentChanged.connect(self.on_page_changed)
        self.bind_trend_checkboxes()

    def on_data_cleared(self):
        self.dashboard_service.clear_history()
        self.refresh_dashboard()

    def is_dashboard_visible(self):
        current = self.ui.stacked_widget.currentWidget()
        if current is not self.ui.dash_page:
            return False
        window = self.ui.stacked_widget.window()
        if window is None:
            return False
        if not window.isVisible():
            return False
        return not bool(window.windowState() & Qt.WindowState.WindowMinimized)

    def on_page_changed(self, _index):
        if self.is_dashboard_visible():
            self.refresh_dashboard()

    def setup_dashboard_ui(self):
        self.build_dashboard_layout()
        self.add_dashboard_controls()
        self.setup_charts()
        self.configure_dashboard_lists()

    def build_dashboard_layout(self):
        """Replace the designer layout with the shared card system used on every page."""
        ui = self.ui
        layout = ui.dashboard_content_layout
        ui.dashboard_content.setProperty("upRole", "canvas")
        ui.dashboard_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        ui.dashboard_scroll.viewport().setProperty("upRole", "canvas")
        while layout.count():
            hide_layout_item(layout.takeAt(0))
        layout.setSpacing(14)
        layout.setContentsMargins(4, 4, 12, 12)

        # Header: title, greeting and timeframe on one line.
        self.header = QHBoxLayout()
        self.header.setSpacing(10)
        title = getattr(ui, "dashboard_title", None)
        if title is not None:
            title.setMaximumWidth(16777215)
            title.show()
            self.header.addWidget(title, 0, Qt.AlignmentFlag.AlignVCenter)
        ui.greeting_label.setProperty("upRole", "muted")
        ui.greeting_label.show()
        self.header.addWidget(ui.greeting_label, 0, Qt.AlignmentFlag.AlignBottom)
        self.header.addStretch()
        layout.addLayout(self.header)

        # Health verdict first: one line that says whether anything needs doing.
        self.health_card = Card()
        self.health_card.setObjectName("dashboard_health")
        tone(self.health_card, "accent")
        top = QHBoxLayout()
        top.setSpacing(10)
        self.health_eyebrow = text_label("SYSTEM HEALTH", "eyebrow")
        top.addWidget(self.health_eyebrow)
        top.addStretch()
        self.alerts_badge = text_label("No active alerts", "badge")
        self.score_badge = text_label("Score –", "badge")
        top.addWidget(self.alerts_badge)
        top.addWidget(self.score_badge)
        self.health_headline = text_label("Collecting data", "title")
        self.health_lead = text_label("Live readings appear here a few seconds after monitoring starts.", "body")
        self.health_card.box.addLayout(top)
        self.health_card.box.addWidget(self.health_headline)
        self.health_card.box.addWidget(self.health_lead)
        layout.addWidget(self.health_card)

        # Live tiles.
        self.tiles = {}
        tiles_row = QGridLayout()
        tiles_row.setHorizontalSpacing(12)
        tiles_row.setVerticalSpacing(12)
        for column, (key, name) in enumerate(TILE_NAMES):
            tile = LiveTile(name, self.open_monitoring)
            self.tiles[key] = tile
            tiles_row.addWidget(tile, 0, column)
            tiles_row.setColumnStretch(column, 1)
        layout.addLayout(tiles_row)

        # Usage trend.
        self.trend_card = Card()
        trend_top = QHBoxLayout()
        trend_top.setSpacing(10)
        trend_top.addWidget(text_label("Recent usage", "section"))
        trend_top.addStretch()
        self.timeframe_row = QHBoxLayout()
        self.timeframe_row.setSpacing(8)
        trend_top.addLayout(self.timeframe_row)
        self.trend_card.box.addLayout(trend_top)
        self.trend_summary = text_label("", "muted")
        self.trend_card.box.addWidget(self.trend_summary)
        toggles = QHBoxLayout()
        toggles.setSpacing(14)
        for name in ("show_cpu", "show_gpu", "show_ram", "show_disk"):
            checkbox = getattr(ui, name, None)
            if checkbox is not None:
                checkbox.show()
                toggles.addWidget(checkbox)
        toggles.addStretch()
        self.trend_card.box.addLayout(toggles)
        self.chart_box = QVBoxLayout()
        self.chart_box.setContentsMargins(0, 0, 0, 0)
        self.trend_card.box.addLayout(self.chart_box)
        layout.addWidget(self.trend_card)

        # Details: alerts, per-part health and the hardware list side by side.
        bottom = QGridLayout()
        bottom.setHorizontalSpacing(12)
        self.alerts_card = Card("Active alerts")
        ui.dashboard_alerts_list.show()
        ui.dashboard_alerts_list.setProperty("dashlist", True)
        self.alerts_card.box.addWidget(ui.dashboard_alerts_list)
        self.breakdown_card = Card("Health by part")
        self.breakdown_rows = {}
        for key, name in TILE_NAMES:
            row = QHBoxLayout()
            row.setSpacing(8)
            badge = text_label("Waiting", "badge")
            badge.setFixedWidth(64)
            badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
            text = text_label("No data yet", "body")
            row.addWidget(badge, 0, Qt.AlignmentFlag.AlignTop)
            row.addWidget(text, 1)
            self.breakdown_card.box.addLayout(row)
            self.breakdown_rows[key] = (badge, text)
        self.breakdown_card.box.addStretch()
        self.profile_card = Card("Your PC")
        grid = QGridLayout()
        grid.setHorizontalSpacing(12)
        grid.setVerticalSpacing(6)
        profile = (("Processor", "cpu_profile_value"), ("Graphics", "gpu_profile_value"),
                   ("Memory", "ram_profile_value"), ("Main drive", "disk_profile_value"),
                   ("Motherboard", "motherboard_value"))
        for row, (caption, attr) in enumerate(profile):
            grid.addWidget(text_label(caption, "muted"), row, 0, Qt.AlignmentFlag.AlignTop)
            value = getattr(ui, attr)
            value.setWordWrap(True)
            value.setProperty("upRole", "body")
            value.show()
            grid.addWidget(value, row, 1)
        grid.setColumnStretch(1, 1)
        self.profile_card.box.addLayout(grid)
        self.profile_card.box.addStretch()
        for column, card in enumerate((self.alerts_card, self.breakdown_card, self.profile_card)):
            bottom.addWidget(card, 0, column)
            bottom.setColumnStretch(column, 1)
        layout.addLayout(bottom)
        layout.addStretch()

    def open_monitoring(self):
        button = getattr(self.ui, "monitoring_button", None)
        if button is not None:
            button.click()

    def configure_dashboard_lists(self):
        list_widget = self.ui.dashboard_alerts_list
        list_widget.setMouseTracking(False)
        list_widget.viewport().setMouseTracking(False)
        list_widget.viewport().setAttribute(Qt.WA_Hover, False)
        list_widget.setSelectionMode(list_widget.SelectionMode.NoSelection)
        list_widget.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        list_widget.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        list_widget.setWordWrap(True)
        list_widget.setMinimumHeight(110)

    def add_dashboard_controls(self):
        label = QLabel("Show")
        label.setProperty("upRole", "muted")
        dropdown = QComboBox()
        dropdown.addItem("Past 10 minutes", 10)
        dropdown.addItem("Past hour", 60)
        dropdown.addItem("Past 6 hours", 360)
        dropdown.addItem("Past 12 hours", 720)
        dropdown.setCurrentIndex(dropdown.findData(self.dashboard_service.time_window_minutes))
        dropdown.currentIndexChanged.connect(
            lambda idx, dd=dropdown: self.on_window_changed(dd, idx)
        )
        self.time_window_dropdowns.append(dropdown)
        self.timeframe_row.addWidget(label)
        self.timeframe_row.addWidget(dropdown)

    def setup_charts(self):
        self.curve_colors = {
            "cpu": "#2579c2",
            "gpu": "#d35cff",
            "ram": "#4ff75d",
            "disk": "#f39c35",
        }

        self.resources_plot = self.create_plot_widget()
        self.resources_plot.setFixedHeight(250)
        self.resources_plot.setLabel("left", "Usage", units="%")
        self.resources_plot.setYRange(0, 100)

        self.cpu_curve = self.resources_plot.plot(
            [], [], pen=pg.mkPen(self.curve_colors["cpu"], width=2), name="CPU"
        )
        configure_plot_curve_rendering(self.cpu_curve)
        self.cpu_curve.setDownsampling(auto=False)
        self.gpu_curve = self.resources_plot.plot(
            [], [], pen=pg.mkPen(self.curve_colors["gpu"], width=2), name="GPU"
        )
        configure_plot_curve_rendering(self.gpu_curve)
        self.gpu_curve.setDownsampling(auto=False)
        self.ram_curve = self.resources_plot.plot(
            [], [], pen=pg.mkPen(self.curve_colors["ram"], width=2), name="RAM"
        )
        configure_plot_curve_rendering(self.ram_curve)
        self.ram_curve.setDownsampling(auto=False)
        self.disk_curve = self.resources_plot.plot(
            [], [], pen=pg.mkPen(self.curve_colors["disk"], width=2), name="Disk"
        )
        configure_plot_curve_rendering(self.disk_curve)
        self.disk_curve.setDownsampling(auto=False)
        self.resources_plot.setMouseEnabled(x=False, y=False)
        self.resources_plot.setMenuEnabled(False)
        self.resources_plot.wheelEvent = lambda event: event.ignore()

        self.chart_box.addWidget(self.resources_plot)

        self.trend_toggle_map = {
            "cpu": (self.ui.show_cpu, self.cpu_curve),
            "gpu": (self.ui.show_gpu, self.gpu_curve),
            "ram": (self.ui.show_ram, self.ram_curve),
            "disk": (self.ui.show_disk, self.disk_curve),
        }

        for key, (checkbox, _curve) in self.trend_toggle_map.items():
            checkbox.setChecked(True)

    def bind_trend_checkboxes(self):
        for _key, (checkbox, curve) in getattr(self, "trend_toggle_map", {}).items():
            checkbox.toggled.connect(lambda checked, c=curve: c.setVisible(checked))

    def create_plot_widget(self):
        axis = pg.DateAxisItem(orientation="bottom")
        plot = pg.PlotWidget(axisItems={"bottom": axis})
        apply_neutral_plot_theme(plot)
        plot.setMouseEnabled(x=True, y=False)
        plot.setMenuEnabled(False)
        configure_plot_widget_rendering(plot, downsampling_mode="peak")
        return plot

    def on_window_changed(self, source_dropdown, index):
        minutes = source_dropdown.itemData(index)
        if minutes is None or minutes == self.dashboard_service.time_window_minutes:
            return

        self.dashboard_service.set_time_window(minutes)
        for dropdown in self.time_window_dropdowns:
            if dropdown is source_dropdown:
                continue
            dropdown.blockSignals(True)
            sync_idx = dropdown.findData(minutes)
            if sync_idx >= 0:
                dropdown.setCurrentIndex(sync_idx)
            dropdown.blockSignals(False)
        self.refresh_dashboard()

    def update_live_stats(self, stats):
        self.dashboard_service.update_live_stats(stats)
        if not self.is_dashboard_visible():
            return
        self.refresh_dashboard()

    def refresh_dashboard(self):
        self.update_greeting()
        self.update_plots()
        payload = self.dashboard_service.get_summary_payload()
        self.update_summary_cards(payload)
        self.update_hardware_profile()
        self.update_lists(payload)

    def update_plots(self):
        plot_data = self.dashboard_service.get_plot_data()
        self.cpu_curve.setData(*plot_data["cpu"])
        self.gpu_curve.setData(*plot_data["gpu"])
        self.ram_curve.setData(*plot_data["ram"])
        self.disk_curve.setData(*plot_data["disk"])

        window_end = datetime.now()
        window_start = window_end - timedelta(minutes=self.dashboard_service.time_window_minutes)
        min_x = window_start.timestamp()
        max_x = window_end.timestamp()
        span = max(60.0, max_x - min_x)
        vb = self.resources_plot.getViewBox()
        vb.setLimits(xMin=min_x, xMax=max_x, minXRange=60.0, maxXRange=span * 1.1)
        self.resources_plot.setXRange(min_x, max_x, padding=0.02)

    def update_summary_cards(self, payload=None):
        payload = payload if payload is not None else self.dashboard_service.get_summary_payload()
        latest = self.dashboard_service.latest_stats or {}
        active_alerts = self.get_active_alerts(latest)

        status = payload["status"]
        if latest:
            self.health_headline.setText(HEALTH_HEADLINES.get(status, status))
            recommendations = payload.get("recommendations") or []
            self.health_lead.setText(recommendations[0] if recommendations else "")
            self.score_badge.setText(f"Score {payload['score']}/100")
        else:
            self.health_headline.setText("Collecting data")
            self.health_lead.setText("Live readings appear here a few seconds after monitoring starts.")
            self.score_badge.setText("Score –")
        state = HEALTH_TONES.get(status, "accent") if latest else "accent"
        tone(self.health_card, state)
        tone(self.score_badge, state if state != "accent" else "quiet")
        critical = any(alert["severity"] == "critical" for alert in active_alerts)
        count = len(active_alerts)
        self.alerts_badge.setText(f"{count} active alert{'s' if count != 1 else ''}" if count else "No active alerts")
        tone(self.alerts_badge, "critical" if critical else "warning" if count else "good")
        self.trend_summary.setText(trend_line(payload.get("trend_text", "")))

        cpu_temp = latest.get("cpu_temp")
        gpu_temp = latest.get("gpu_temp")
        details = {
            "cpu": join_parts(self.temp_part(cpu_temp), f"avg {payload['avg_cpu']}"),
            "gpu": join_parts(self.temp_part(gpu_temp), f"avg {payload['avg_gpu']}"),
            "ram": join_parts(self.ram_part(latest), f"avg {payload['avg_ram']}"),
            "disk": self.disk_part(latest),
        }
        for key, tile in self.tiles.items():
            tile.set_reading(latest.get(key), details[key], tile_tone(key, latest))

    def temp_part(self, value):
        if not isinstance(value, (int, float)):
            return ""
        return self.monitoring_service.format_temperature(value).replace(".0", "", 1)

    def disk_part(self, latest):
        free, total = latest.get("disk_free_bytes"), latest.get("disk_total_bytes")
        if isinstance(free, (int, float)) and isinstance(total, (int, float)) and total > 0:
            return f"{free / 1024 ** 3:.0f} GB free of {total / 1024 ** 3:.0f} GB"
        return ""

    def ram_part(self, latest):
        used, total = latest.get("ram_used_bytes"), latest.get("ram_total_bytes")
        if isinstance(used, (int, float)) and isinstance(total, (int, float)) and total > 0:
            return f"{used / 1024 ** 3:.1f} of {total / 1024 ** 3:.0f} GB"
        return ""

    def update_hardware_profile(self):
        latest = self.dashboard_service.latest_stats or {}
        self.ui.cpu_profile_value.setText(latest.get("cpu_name") or "Unavailable")
        self.ui.gpu_profile_value.setText(latest.get("gpu_name") or "Unavailable")

        ram_value = latest.get("ram")
        disk_value = latest.get("disk")
        self.ui.ram_profile_value.setText(
            f"{ram_value:.1f}% usage" if isinstance(ram_value, (int, float)) else "Unavailable"
        )
        self.ui.disk_profile_value.setText(
            f"{disk_value:.1f}% usage" if isinstance(disk_value, (int, float)) else "Unavailable"
        )
        self.ui.motherboard_value.setText(latest.get("motherboard_name") or "Unavailable")

    def update_lists(self, payload=None):
        payload = payload if payload is not None else self.dashboard_service.get_summary_payload()
        self.update_breakdown(payload["breakdown"])
        self.create_alerts_list(self.get_active_alerts(self.dashboard_service.latest_stats or {}))

    def update_breakdown(self, lines):
        rows = getattr(self, "breakdown_rows", {})
        for (key, _name), line in zip(TILE_NAMES, lines):
            if key not in rows:
                continue
            badge, label = rows[key]
            word, state, text = breakdown_state(line)
            badge.setText(word)
            tone(badge, state)
            label.setText(text)

    def get_active_alerts(self, stats):
        active = []
        for rule in self.alert_service.rules:
            value = stats.get(rule["key"])
            if not isinstance(value, (int, float)):
                continue
            if value < rule["threshold"]:
                continue

            over_by = value - rule["threshold"]
            severity = "critical" if over_by >= 5.0 else "warning"
            current_text = self.format_alert_measurement(value, rule)
            threshold_text = self.format_alert_measurement(rule["threshold"], rule)
            active.append({
                    "severity": severity,
                    "text": f"{rule['label']}: {current_text} (threshold {threshold_text})",
                }
            )
        # keep highest severity alerts at the top
        order = {"critical": 0, "warning": 1}
        active.sort(key=lambda item: order.get(item["severity"], 2))
        return active

    def format_alert_measurement(self, value, rule):
        return format_metric(
            value,
            rule.get("unit"),
            temp_formatter=self.monitoring_service.format_temperature,
        )

    def create_alerts_list(self, active_alerts):
        self.ui.dashboard_alerts_list.clear()
        if not active_alerts:
            item = QListWidgetItem("No active alerts")
            item.setForeground(QColor("#7fa98c"))
            self.ui.dashboard_alerts_list.addItem(item)
            return

        for alert in active_alerts:
            item = QListWidgetItem(alert["text"])
            if alert["severity"] == "critical":
                item.setForeground(QColor("#e06c6c"))
            else:
                item.setForeground(QColor("#e0a84a"))
            self.ui.dashboard_alerts_list.addItem(item)

    def populate_list(self, widget, items):
        widget.clear()
        for item in items:
            widget.addItem(item)

    def update_greeting(self):
        if not self.is_dashboard_visible():
            return
        self.ui.greeting_label.setText(get_greeting_message())

    def on_temp_changed(self,unit):
        if not self.is_dashboard_visible():
            return
        self.refresh_dashboard()
