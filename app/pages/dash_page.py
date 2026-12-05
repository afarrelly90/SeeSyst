from datetime import datetime, timedelta

import pyqtgraph as pg
from PySide6.QtCore import QTimer, Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QComboBox,
    QHBoxLayout,
    QLabel,
    QListWidgetItem,
    QWidget,
)

from app.services.alert_service import AlertService
from app.services.dashboard_service import DashboardService
from app.services.utilities import format_metric
from app.services.utilities import get_greeting_message
from app.services.utilities import configure_plot_curve_rendering
from app.services.utilities import configure_plot_widget_rendering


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
        # The designer caps the title width, which clips it with larger fonts or display scaling.
        title = getattr(self.ui, "dashboard_title", None)
        if title is not None and hasattr(title, "setMaximumWidth"):
            title.setMaximumWidth(16777215)
        self.add_dashboard_controls()
        self.setup_charts()
        self.configure_dashboard_lists()

    def configure_dashboard_lists(self):
        lists = [
            self.ui.system_health_breakdown_list,
            self.ui.dashboard_alerts_list,
        ]

        for list_widget in lists:
            list_widget.setMouseTracking(False)
            list_widget.viewport().setMouseTracking(False)
            list_widget.viewport().setAttribute(Qt.WA_Hover, False)

    def add_dashboard_controls(self):
        controls = QHBoxLayout()
        controls.setSpacing(8)

        label = QLabel("Timeframe:")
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

        controls.addWidget(label)
        controls.addWidget(dropdown)
        controls.addStretch()

        container = QWidget()
        container.setLayout(controls)
        self.ui.dashboard_content_layout.insertWidget(2, container)

    def setup_charts(self):
        self.curve_colors = {
            "cpu": "#2579c2",
            "gpu": "#d35cff",
            "ram": "#4ff75d",
            "disk": "#f39c35",
        }

        self.resources_plot = self.create_plot_widget()
        self.resources_plot.setLabel("left", "Usage", units="%")
        self.resources_plot.setLabel("bottom", "Time")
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

        self.ui.dashboard_trend_chart_placeholder.hide()
        self.ui.dashboard_trend_chart_container_layout.addWidget(self.resources_plot)

        legend = self.resources_plot.addLegend()
        if legend:
            legend.setOffset((10, 10))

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
        palette = self.ui.monitoring_page.palette()
        bg = palette.color(self.ui.monitoring_page.backgroundRole())
        fg = palette.color(self.ui.monitoring_page.foregroundRole())

        plot.setBackground(bg)
        
        plot.showGrid(x=False, y=True, alpha=0.15)
        plot.setMouseEnabled(x=True, y=False)
        plot.setMenuEnabled(False)
        configure_plot_widget_rendering(plot, downsampling_mode="peak")

        for axis_name in ("left", "bottom"):
            a = plot.getAxis(axis_name)
            a.setPen(pg.mkPen(fg, width=1))
            a.setTextPen(pg.mkPen(fg))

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

        self.ui.overall_health_value.setText(payload["status"])
        self.ui.health_score_value.setText(f"{payload['score']}/100" if latest else "Unavailable")
        self.ui.disk_space_value.setText(payload["disk_text"])
        self.ui.active_alerts_value.setText(str(len(active_alerts)))
        self.ui.dashboard_trend_summary_text.setText(payload["trend_text"])

        cpu_latest = self.dashboard_service.readable_percent(latest.get("cpu"))
        gpu_latest = self.dashboard_service.readable_percent(latest.get("gpu"))
        ram_latest = self.dashboard_service.readable_percent(latest.get("ram"))
        disk_latest = self.dashboard_service.readable_percent(latest.get("disk"))
        cpu_temp = self.dashboard_service.readable_temp(latest.get("cpu_temp")) if latest.get("cpu_temp") is not None else "Unavailable"
        gpu_temp = self.dashboard_service.readable_temp(latest.get("gpu_temp")) if latest.get("gpu_temp") is not None else "Unavailable"

        self.ui.dashboard_cpu_card_primary.setText(cpu_latest)
        self.ui.dashboard_cpu_card_secondary.setText(f"Temp {cpu_temp} • Avg {payload['avg_cpu']}")
        self.ui.dashboard_gpu_card_primary.setText(gpu_latest)
        self.ui.dashboard_gpu_card_secondary.setText(f"Temp {gpu_temp} • Avg {payload['avg_gpu']}")
        self.ui.dashboard_ram_card_primary.setText(ram_latest)
        self.ui.dashboard_ram_card_secondary.setText(f"Window avg {payload['avg_ram']}")
        self.ui.dashboard_disk_card_primary.setText(disk_latest)
        self.ui.dashboard_disk_card_secondary.setText(payload["disk_text"])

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
        self.populate_list(self.ui.system_health_breakdown_list, payload["breakdown"])
        self.create_alerts_list(self.get_active_alerts(self.dashboard_service.latest_stats or {}))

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
            item.setForeground(QColor("#2E8B57"))
            self.ui.dashboard_alerts_list.addItem(item)
            return

        for alert in active_alerts:
            item = QListWidgetItem(alert["text"])
            if alert["severity"] == "critical":
                item.setForeground(QColor("#D94848"))
            else:
                item.setForeground(QColor("#F4C137"))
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
