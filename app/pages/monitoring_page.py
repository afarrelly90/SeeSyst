from collections import deque
from datetime import datetime, timedelta

import pyqtgraph as pg
from PySideExtn.RoundProgressBar import RoundProgressBar
from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QCursor, QPalette
from PySide6.QtWidgets import QWidget, QComboBox, QLabel, QHBoxLayout, QVBoxLayout, QToolTip

from app.pages.motion import smooth_values
from app.services.utilities import apply_neutral_plot_theme
from app.services.utilities import hover_tip_allowed
from app.services.monitoring_service import MAX_HISTORY_POINTS as DEFAULT_MAX_HISTORY_POINTS
from app.services.utilities import configure_plot_curve_rendering
from app.services.utilities import configure_plot_widget_rendering
from app.services.utilities import downsample_series_points
from app.services.utilities import max_plot_points
from app.services.utilities import size_fmt
from app.services.utilities import to_datetime


class MonitoringDateAxis(pg.DateAxisItem):
    def tickStrings(self, values, scale, spacing):
        if spacing < 3600:
            labels = []
            for value in values:
                try:
                    labels.append(datetime.fromtimestamp(value).strftime("%H:%M"))
                except (OverflowError, OSError, ValueError):
                    labels.append("")
            return labels
        return super().tickStrings(values, scale, spacing)


class StatsPage:
    # thresholds for temperatures for colouring and warnings, in celsius
    CPU_TEMP_THRESHOLD_C = 90.0
    GPU_TEMP_THRESHOLD_C = 90.0

    def __init__(self, ui, monitoring_service):
        self.ui = ui
        self.monitoring_service = monitoring_service
        if hasattr(ui, "monitoring_content") and hasattr(monitoring_service, "resources_updated"):
            from app.pages.resource_panel import ResourcePanel
            self.resource_panel = ResourcePanel(ui.monitoring_content, enabled=monitoring_service.resources_enabled)
            if hasattr(ui, "vertical_spacer"):
                ui.monitoring_content.layout().removeItem(ui.vertical_spacer)
            ui.monitoring_content.layout().addSpacing(12)
            from app.pages.upgrade_widgets import Card, text_label
            self.live_extra_card = Card()
            self.live_extra_title = text_label("Gaming sensors", "section")
            self.live_extra = text_label("Waiting for readings…", "muted")
            self.live_extra_card.box.addWidget(self.live_extra_title)
            self.live_extra_card.box.addWidget(self.live_extra)
            ui.monitoring_content.layout().addWidget(self.live_extra_card)
            ui.monitoring_content.layout().addSpacing(12)
            ui.monitoring_content.layout().addWidget(self.resource_panel)
            self.resource_panel.enabled_changed.connect(monitoring_service.set_resource_monitoring)
            monitoring_service.resources_updated.connect(self.resource_panel.accept_snapshot)
            self.resource_panel.accept_snapshot(monitoring_service.latest_resources)
        self.latest_stats = {}
        self.time_filter_dropdowns = []
        monitoring_service.stats_updated.connect(self.update_ui)
        monitoring_service.temp_unit_changed.connect(self.on_temp_changed)
        monitoring_service.data_cleared.connect(self.clear_history_cache)

        self.load_color = "#05c680"
        self.temp_color = "#D94848"
        self.fan_color = "#3c93c5"
        self.avg_color = "#FFD700" # gold for average line
        self.peak_color = "#ff6f61"
        self.reference_line_meta = {}
        self.last_reference_hover = None
        
        self.detail_pages = {
            "cpu": self.ui.cpu_detail_page,
            "gpu": self.ui.gpu_detail_page,
            "ram": self.ui.ram_detail_page,
            "disk": self.ui.disk_detail_page,
        }
        self.info_labels = {
            "cpu": self.ui.cpu_info_label,
            "gpu": self.ui.gpu_info_label,
            "ram": self.ui.ram_info_label,
            "disk": self.ui.disk_info_label,
        }
        self.attach_history_buffers()
        self.last_history_timestamp = None

        self.ui.gpu_tabWidget.setCurrentIndex(0)
        self.ui.cpu_tabWidget.setCurrentIndex(0)


        # time window filter in minutes (10 minutes default)
        self.time_window_minutes = 10

        self.setup_cpu_graphs()
        self.setup_gpu_graphs()
        self.setup_ram_graphs()
        self.setup_load_gauges()
        self.polish_overview()
        # make stat cards clickable
        self.bind_card_clicks()

        # back buttons
        self.ui.cpu_back_button.clicked.connect(self.show_main_stats)
        self.ui.gpu_back_button.clicked.connect(self.show_main_stats)
        self.ui.ram_back_button.clicked.connect(self.show_main_stats)
        self.ui.disk_back_button.clicked.connect(self.show_main_stats)
        self.ui.stacked_widget.currentChanged.connect(self.on_page_changed)

    def is_page_visible(self):
        window = self.ui.stacked_widget.window()
        if window is None:
            return False
        if not window.isVisible() or bool(window.windowState() & Qt.WindowState.WindowMinimized):
            return False
        current = self.ui.stacked_widget.currentWidget()
        if current is self.ui.monitoring_page:
            return True
        return current in self.detail_pages.values()

    def current_detail_shown(self):
        current = self.ui.stacked_widget.currentWidget()
        for detail, page in self.detail_pages.items():
            if current is page:
                return detail
        return None

    def on_page_changed(self, _index):
        if self.is_page_visible() and self.latest_stats:
            self.update_ui(self.latest_stats)

    def attach_history_buffers(self):
        shared_keys = (
            "cpu_load_history",
            "cpu_temp_history",
            "cpu_fan_history",
            "gpu_load_history",
            "gpu_temp_history",
            "gpu_fan_history",
            "ram_usage_history",
            "disk_usage_history",
        )
        if all(hasattr(self.monitoring_service, key) for key in shared_keys):
            self.cpu_load_history = self.monitoring_service.cpu_load_history
            self.cpu_temp_history = self.monitoring_service.cpu_temp_history
            self.cpu_fan_history = self.monitoring_service.cpu_fan_history
            self.gpu_load_history = self.monitoring_service.gpu_load_history
            self.gpu_temp_history = self.monitoring_service.gpu_temp_history
            self.gpu_fan_history = self.monitoring_service.gpu_fan_history
            self.ram_usage_history = self.monitoring_service.ram_usage_history
            self.disk_usage_history = self.monitoring_service.disk_usage_history
            self.last_history_timestamp = getattr(self.monitoring_service, "last_history_timestamp", None)
            return

        history_maxlen = getattr(self.monitoring_service, "max_history_points", DEFAULT_MAX_HISTORY_POINTS)
        # fallback for tests or minimal stubs that do not expose shared histories
        self.cpu_load_history = deque(maxlen=history_maxlen)
        self.cpu_temp_history = deque(maxlen=history_maxlen)
        self.cpu_fan_history = deque(maxlen=history_maxlen)
        self.gpu_load_history = deque(maxlen=history_maxlen)
        self.gpu_temp_history = deque(maxlen=history_maxlen)
        self.gpu_fan_history = deque(maxlen=history_maxlen)
        self.ram_usage_history = deque(maxlen=history_maxlen)
        self.disk_usage_history = deque(maxlen=history_maxlen)

    def update_live_extra(self, stats):
        """Busiest core, power draw, GPU limits and the detected game, when sensors provide them."""
        label = getattr(self, "live_extra", None)
        if label is None:
            return
        parts = []
        number = lambda key: stats.get(key) if isinstance(stats.get(key), (int, float)) else None
        if number("cpu_core_max") is not None:
            parts.append(f"Busiest core {number('cpu_core_max'):.0f}%")
        if number("cpu_power") is not None:
            parts.append(f"Processor {number('cpu_power'):.0f} W")
        if number("gpu_power") is not None:
            parts.append(f"Graphics card {number('gpu_power'):.0f} W")
        limits = [name for key, name in (("gpu_power_limited", "power"), ("gpu_thermal_limited", "heat")) if stats.get(key) == 1]
        if limits:
            parts.append("Graphics card limited by " + " and ".join(limits))
        game = stats.get("foreground_app") if stats.get("game_active") == 1 else None
        parts.append(f"Game detected: {game}" if game else "No game in the foreground")
        text = " · ".join(parts)
        if label.text() != text:
            label.setText(text)

    def update_ui(self, stats):
        self.latest_stats = stats
        if not self.is_page_visible():
            return
        self.update_detail_tab_availability(stats)
        self.update_live_extra(stats)
        # cpu section - load
        self.apply_load_gauge_style(self.ui.cpu_load_bar, stats["cpu"])
        # cpu temperature
        cpu_temp = stats.get("cpu_temp")
        if self.has_sensor_value(cpu_temp):
            self.set_metric_display(self.ui.cpu_temp_value, self.format_temperature(cpu_temp), True)
            self.ui.cpu_temp_bar.setValue(int(cpu_temp))
        else:
            self.set_metric_display(self.ui.cpu_temp_value, "Unavailable", False)
            self.ui.cpu_temp_bar.setValue(0)

        # cpu fan speed - use dynamic max
        fan_rpm = stats.get("fan_rpm")
        if self.has_sensor_value(fan_rpm):
            self.set_metric_display(self.ui.cpu_fan_value, f"{int(fan_rpm)} RPM", True)
            # normalize to 0-100 for progress bar using actual max
            max_fan_rpm = stats.get("cpu_fan_max", 5000)
            fan_percentage = min(int((fan_rpm / max_fan_rpm) * 100), 100) if max_fan_rpm else 0
            self.ui.cpu_fan_bar.setValue(fan_percentage)
        else:
            self.set_metric_display(self.ui.cpu_fan_value, "Unavailable", False)
            self.ui.cpu_fan_bar.setValue(0)

        # cpu clock speed - display with bar using dynamic max
        cpu_clock = stats.get("cpu_clock")
        if self.has_sensor_value(cpu_clock):
            self.set_metric_display(self.ui.cpu_clock_value, f"{cpu_clock} MHz", True)
            # normalize to 0-100 for progress bar using max clock
            max_clock = stats.get("cpu_max_clock", 3000)
            if max_clock and max_clock > 0:
                clock_percentage = min(int((cpu_clock / max_clock) * 100), 100)
                self.ui.cpu_clock_bar.setValue(clock_percentage)
            else:
                self.ui.cpu_clock_bar.setValue(0)
        else:
            self.set_metric_display(self.ui.cpu_clock_value, "Unavailable", False)
            self.ui.cpu_clock_bar.setValue(0)

        # gpu section
        if stats["gpu"] is not None:
            self.apply_load_gauge_style(self.ui.gpu_load_bar, int(stats["gpu"]))
        else:
            self.apply_load_gauge_style(self.ui.gpu_load_bar, 0)

        gpu_temp = stats.get("gpu_temp")
        if self.has_sensor_value(gpu_temp):
            self.set_metric_display(self.ui.gpu_temp_value, self.format_temperature(gpu_temp), True)
            self.ui.gpu_temp_bar.setValue(int(gpu_temp))
        else:
            self.set_metric_display(self.ui.gpu_temp_value, "Unavailable", False)
            self.ui.gpu_temp_bar.setValue(0)

        # gpu fan (might be missing) - use dynamic max
        gpu_fan = stats.get("gpu_fan")
        if self.has_sensor_value(gpu_fan, allow_zero=True):
            max_gpu_fan = stats.get("gpu_fan_max", 5000)
            gpu_fan_percentage = min(int((gpu_fan / max_gpu_fan) * 100), 100) if max_gpu_fan else 0
            self.set_metric_display(self.ui.gpu_fan_value, f"{int(gpu_fan)} RPM", True)
            self.ui.gpu_fan_bar.setValue(gpu_fan_percentage)
        else:
            self.set_metric_display(self.ui.gpu_fan_value, "Unavailable", False)
            self.ui.gpu_fan_bar.setValue(0)

        # gpu clock speed
        gpu_clock = stats.get("gpu_clock")
        if self.has_sensor_value(gpu_clock):
            max_gpu_clock = stats.get("gpu_max_clock", 2000)
            if max_gpu_clock and max_gpu_clock > 0:
                gpu_clock_percentage = min(int((gpu_clock / max_gpu_clock) * 100), 100)
                self.set_metric_display(self.ui.gpu_clock_value, f"{gpu_clock} MHz", True)
                self.ui.gpu_clock_bar.setValue(gpu_clock_percentage)
            else:
                self.set_metric_display(self.ui.gpu_clock_value, f"{gpu_clock} MHz", True)
                self.ui.gpu_clock_bar.setValue(0)
        else:
            self.set_metric_display(self.ui.gpu_clock_value, "Unavailable", False)
            self.ui.gpu_clock_bar.setValue(0)
        # ram + disk
        self.ui.ram_bar.setValue(stats["ram"])
        self.ui.disk_bar.setValue(stats["disk"])
        self.ui.read_speed.setText(f"Read: {self.format_rate(stats.get("disk_read_bps"))}")
        self.ui.write_speed.setText(f"Write: {self.format_rate(stats.get("disk_write_bps"))}")
        ram_used_bytes = stats.get("ram_used_bytes")
        ram_total_bytes = stats.get("ram_total_bytes")
        if ram_total_bytes > 0:
            used_gb = ram_used_bytes/(1024 ** 3)
            total_gb = ram_total_bytes/(1024 ** 3)
            self.ui.ram_gb_free.setText(f"Capacity: {used_gb:.1f}GB / {total_gb:.1f}GB Used")
        else:
            self.ui.ram_gb_free.setText("RAM usage unavailable")

        self.update_detail_content()

    def show_detail(self, detail_kind, event=None):
        if event and event.button() != Qt.MouseButton.LeftButton:
            return
        if detail_kind not in self.detail_pages:
            return
        self.update_detail_content()
        self.ui.stacked_widget.setCurrentWidget(self.detail_pages[detail_kind])

    def show_main_stats(self):
        self.ui.stacked_widget.setCurrentWidget(self.ui.monitoring_page)

    def bind_card_clicks(self):
        # handlers keep the navigation logic easy to follow
        self.ui.cpu_frame.mousePressEvent = self.on_cpu_pressed
        self.ui.gpu_frame.mousePressEvent = self.on_gpu_pressed
        self.ui.ram_frame.mousePressEvent = self.on_ram_pressed
        self.ui.disk_frame.mousePressEvent = self.on_disk_pressed

        # Enable mouse tracking for hover effects
        self.ui.cpu_frame.setMouseTracking(True)
        self.ui.gpu_frame.setMouseTracking(True)
        self.ui.ram_frame.setMouseTracking(True)
        self.ui.disk_frame.setMouseTracking(True)

    def set_tab_enabled(self, tab_widget, page, enabled):
        index = tab_widget.indexOf(page)
        if index >= 0:
            tab_widget.setTabEnabled(index, enabled)
            tab_widget.setProperty("tabEnabled", enabled)

    def ensure_active_tab_is_enabled(self, tab_widget):
        current = tab_widget.currentIndex()
        if current >= 0 and tab_widget.isTabEnabled(current):
            return
        for idx in range(tab_widget.count()):
            if tab_widget.isTabEnabled(idx):
                tab_widget.setCurrentIndex(idx)
                return

    def update_detail_tab_availability(self, stats):
        # CPU tabs
        cpu_load_available = isinstance(stats.get("cpu"), (int, float))
        cpu_temp_available = self.has_sensor_value(stats.get("cpu_temp"))
        cpu_fan_available = self.has_sensor_value(stats.get("fan_rpm"))

        self.set_tab_enabled(self.ui.cpu_tabWidget, self.ui.load, cpu_load_available)
        self.set_tab_enabled(self.ui.cpu_tabWidget, self.ui.temperature, cpu_temp_available)
        self.set_tab_enabled(self.ui.cpu_tabWidget, self.ui.fan_speed, cpu_fan_available)
        self.ensure_active_tab_is_enabled(self.ui.cpu_tabWidget)

        # GPU tabs
        gpu_load_available = isinstance(stats.get("gpu"), (int, float))
        gpu_temp_available = self.has_sensor_value(stats.get("gpu_temp"))
        gpu_fan_available = self.has_sensor_value(stats.get("gpu_fan"), allow_zero=True)

        self.set_tab_enabled(self.ui.gpu_tabWidget, self.ui.gpu_load_tab, gpu_load_available)
        self.set_tab_enabled(self.ui.gpu_tabWidget, self.ui.gpu_temp_tab, gpu_temp_available)
        self.set_tab_enabled(self.ui.gpu_tabWidget, self.ui.gpu_fan_tab, gpu_fan_available)
        self.ensure_active_tab_is_enabled(self.ui.gpu_tabWidget)

    def on_cpu_pressed(self, event):
        self.handle_card_press("cpu", event)

    def on_gpu_pressed(self, event):
        self.handle_card_press("gpu", event)

    def on_ram_pressed(self, event):
        self.handle_card_press("ram", event)

    def on_disk_pressed(self, event):
        self.handle_card_press("disk", event)

    def handle_card_press(self, kind, event):
        if event and event.button() == Qt.MouseButton.LeftButton:
            self.show_detail(kind, event)

    def format_stat(self, label, value, suffix=""):
        if value is None:
            return f"{label}: Unavailable"
        return f"{label}: {value}{suffix}"

    def format_sensor_stat(self, label, value, suffix="", allow_zero=False):
        if not self.has_sensor_value(value, allow_zero=allow_zero):
            return f"{label}: Unavailable"
        return f"{label}: {value}{suffix}"

    def set_metric_display(self, label, text, has_data):
        label.setText(text)
        label.setProperty("sensorState", "ok" if has_data else "missing")
        style = label.style()
        if style:
            style.unpolish(label)
            style.polish(label)
        label.update()

    def create_round_gauge(self, parent, object_name):
        gauge = RoundProgressBar(parent)
        gauge.setObjectName(object_name)
        gauge.setFixedSize(180, 180)
        gauge.setRange(100, 0)
        gauge.setBarStyle("Donet")
        gauge.setLineWidth(6)
        gauge.setPathWidth(6)
        gauge.setTextFormat("Percentage")
        gauge.enableText(True)
        gauge.setLineCap("RoundCap")
        return gauge

    def install_round_gauge(self, layout, old_widget, new_widget):
        index = layout.indexOf(old_widget)
        layout.removeWidget(old_widget)
        old_widget.hide()
        old_widget.setParent(None)
        if index >= 0:
            layout.insertWidget(index, new_widget, 0, Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignVCenter)
        else:
            layout.addWidget(new_widget, 0, Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignVCenter)
        new_widget.show()

    def setup_load_gauges(self):
        self.cpu_load_gauge = self.create_round_gauge(self.ui.cpu_frame, "cpu_load_gauge")
        self.install_round_gauge(self.ui.horizontalLayout_4, self.ui.cpu_load_bar, self.cpu_load_gauge)
        self.ui.cpu_load_bar = self.cpu_load_gauge

        self.gpu_load_gauge = self.create_round_gauge(self.ui.gpu_frame, "gpu_load_gauge")
        self.install_round_gauge(self.ui.horizontalLayout_7, self.ui.gpu_load_bar, self.gpu_load_gauge)
        self.ui.gpu_load_bar = self.gpu_load_gauge

    def theme_gauge(self, gauge):
        """The gauge paints with plain colours, so follow the current theme's text colour."""
        if not hasattr(gauge, "pathColor") or not hasattr(gauge, "palette"):
            return
        text = gauge.palette().color(QPalette.ColorRole.WindowText)
        if getattr(gauge, "_themed_for", None) == text.rgb():
            return
        gauge._themed_for = text.rgb()
        dark = text.lightness() > 128
        gauge.textColor = QColor(text)
        gauge.pathColor = QColor(48, 57, 70) if dark else QColor(222, 227, 234)
        gauge.lineColor = QColor(60, 147, 197)
        gauge.update()

    def polish_overview(self):
        """Card-style headings, one plain subtitle and gliding bars and gauges."""
        subtitle = getattr(self.ui, "monitoring_subtitle", None)
        if subtitle is not None:
            subtitle.setMaximumWidth(16777215)
            subtitle.setText("Live readings from your PC. Click a card for charts and history.")
        names = {"cpu_label": "Processor", "gpu_label": "Graphics card", "ram_label": "Memory", "disk_label": "Storage"}
        for attr, text in names.items():
            label = getattr(self.ui, attr, None)
            if label is not None:
                label.setMaximumWidth(16777215)
                label.setText(text)
        for attr in ("cpu_temp_bar", "cpu_fan_bar", "cpu_clock_bar", "gpu_temp_bar", "gpu_fan_bar",
                     "gpu_clock_bar", "ram_bar", "disk_bar", "cpu_load_bar", "gpu_load_bar"):
            widget = getattr(self.ui, attr, None)
            if widget is not None and hasattr(widget, "setValue"):
                smooth_values(widget)
        fan_row = getattr(self.ui, "horizontalLayout_9", None)
        fan_value = getattr(self.ui, "gpu_fan_value", None)
        if fan_row is not None and fan_value is not None:
            fan_row.setAlignment(fan_value, Qt.AlignmentFlag.AlignVCenter)
        for attr in ("cpu_frame", "gpu_frame", "ram_frame", "disk_frame"):
            frame = getattr(self.ui, attr, None)
            if frame is not None:
                frame.setToolTip("Click for charts and history")

    def apply_load_gauge_style(self, gauge, value):
        self.theme_gauge(gauge)
        gauge.setValue(int(value) if isinstance(value, (int, float)) else 0)

    def create_area_curve(self, plot_widget, color, width=2, fill_alpha=52):
        fill_color = QColor(color)
        fill_color.setAlpha(fill_alpha)# 20% opacity
        curve = plot_widget.plot(
            [],
            [],
            pen=pg.mkPen(color, width=width),
            fillLevel=0,
            brush=pg.mkBrush(fill_color),
        )
        configure_plot_curve_rendering(curve)
        curve.setDownsampling(auto=False)
        return curve

    def clamp(self, value, lower, upper):
        return max(lower, min(upper, value))

    def temperature_threshold(self, key):
        base_c = self.CPU_TEMP_THRESHOLD_C if key == "cpu_temp" else self.GPU_TEMP_THRESHOLD_C
        return self.monitoring_service.convert_temperature(base_c)

    def temperature_window_values(self, series, key):
        cutoff = datetime.now() - timedelta(minutes=self.time_window_minutes)
        values = [
            self.maybe_convert_temp(value, key)
            for ts, value in series
            if ts >= cutoff and isinstance(value, (int, float))
        ]
        return [v for v in values if isinstance(v, (int, float))]

    def temperature_curve_color(self, key, current_value):
        threshold = self.temperature_threshold(key)
        if not isinstance(current_value, (int, float)) or threshold <= 0:
            return QColor(self.temp_color)

        ratio = current_value / threshold
        if ratio < 0.5:
            return QColor("#56b6dc")
        if ratio < 0.70:
            return QColor("#25c261")
        if ratio < 0.90:
            return QColor("#f4c137")
        if ratio < 1.05:
            return QColor("#fb961a")
        return QColor("#d94848")

    def apply_temperature_visuals(self, key, curve, plot_widget, series):
        values = self.temperature_window_values(series, key)
        observed_max = max(values) if values else None
        threshold = self.temperature_threshold(key)

        current_raw = self.latest_stats.get(key) if isinstance(self.latest_stats, dict) else None
        current_value = self.maybe_convert_temp(current_raw, key)
        reference_value = (
            current_value
            if isinstance(current_value, (int, float))
            else observed_max
        )

        color = self.temperature_curve_color(key, reference_value)
        curve.setPen(pg.mkPen(color, width=2))
        fill_color = QColor(color)
        fill_alpha = int(self.clamp(42 + (32 * ((reference_value or 0) / threshold if threshold else 0)), 42, 78))
        fill_color.setAlpha(fill_alpha)
        curve.setBrush(pg.mkBrush(fill_color))
        curve.setFillLevel(0)

        if key == "gpu_temp":
            min_upper = self.monitoring_service.convert_temperature(45.0)
            upper_limit = min_upper
            if isinstance(observed_max, (int, float)):
                upper_limit = max(upper_limit, observed_max * 1.06)
            if isinstance(current_value, (int, float)):
                upper_limit = max(upper_limit, current_value * 1.08)
        else:
            min_upper = self.monitoring_service.convert_temperature(60.0)
            upper_limit = max(min_upper, threshold * 1.1)
            if isinstance(observed_max, (int, float)):
                upper_limit = max(upper_limit, observed_max * 1.08)
        plot_widget.setYRange(0, upper_limit, padding=0.02)

    def has_sensor_value(self, value, allow_zero=False):
        if not isinstance(value, (int, float)):
            return False
        if allow_zero:
            return value >= 0
        return value > 0

    def update_detail_content(self):
        if not self.latest_stats:
            return

        stats = self.latest_stats
        visible_detail = self.current_detail_shown()

        if visible_detail == "cpu":
            # Update CPU info label with separate lines
            cpu_name = stats.get("cpu_name") or "CPU"
            cpu_usage = self.format_stat("Usage", stats.get("cpu"), "%")
            cpu_temp = self.format_temp_stat("Temperature", stats.get("cpu_temp"))
            cpu_fan = self.format_sensor_stat("Fan", stats.get("fan_rpm"), " RPM")
            self.info_labels["cpu"].setText(f"{cpu_name}\n{cpu_usage}\n{cpu_temp}\n{cpu_fan}")

            # update cpu graphs
            self.update_cpu_graphs()

        # GPU 

        if visible_detail == "gpu":
            gpu_name = stats.get("gpu_name") or "GPU"
            gpu_usage = self.format_stat("Usage", stats.get("gpu"),"%")
            gpu_temp = self.format_temp_stat("Temperature", stats.get("gpu_temp"))
            gpu_fan = self.format_sensor_stat("Fan", stats.get("gpu_fan"), " RPM", allow_zero=True)
            gpu_memory = self.format_stat("Memory", stats.get("gpu_memory_usage"), "%")
            self.info_labels["gpu"].setText(f"{gpu_name}\n{gpu_usage}\n{gpu_temp}\n{gpu_fan}\n{gpu_memory}")

            self.update_gpu_graphs()

        #ram details

        ram_total_bytes = stats.get("ram_total_bytes")
        ram_used_bytes = stats.get("ram_used_bytes")
        ram_available_bytes = stats.get("ram_available_bytes")
        ram_virtual_total_bytes = stats.get("ram_virtual_total_bytes")
        ram_virtual_used_bytes = stats.get("ram_virtual_used_bytes")
        ram_virtual_available_bytes = stats.get("ram_virtual_available_bytes")
        ram_virtual_percent = stats.get("ram_virtual_percent")

        if visible_detail == "ram":
            ram_lines = [
                self.format_stat("Usage", stats.get("ram"), "%"),
                self.format_stat("Physical", self.format_used_total(ram_used_bytes, ram_total_bytes)),
                self.format_stat(
                    "Virtual",
                    self.format_virtual_summary(
                        ram_virtual_percent,
                        ram_virtual_used_bytes,
                        ram_virtual_total_bytes,
                    ),
                ),
            ]
            self.info_labels["ram"].setText("\n".join(ram_lines))
            self.ui.ram_physical_used_value.setText(self.format_bytes(ram_used_bytes))
            self.ui.ram_physical_available_value.setText(self.format_bytes(ram_available_bytes))
            self.ui.ram_physical_usage_value.setText(self.format_percent(stats.get("ram")))
            self.ui.ram_virtual_used_value.setText(self.format_bytes(ram_virtual_used_bytes))
            self.ui.ram_virtual_available_value.setText(self.format_bytes(ram_virtual_available_bytes))
            self.ui.ram_virtual_usage_value.setText(self.format_percent(ram_virtual_percent))
            self.ui.ram_health_status_value.setText(self.get_ram_health_status(stats.get("ram")))
            self.ui.ram_pressure_value.setText(self.get_ram_pressure_text(stats.get("ram")))
            self.ui.ram_paging_value.setText(
                self.get_ram_paging_text(ram_virtual_percent, ram_virtual_used_bytes, ram_virtual_total_bytes)
            )
            self.update_ram_disk_graphs(detail_kind="ram")
        disk_usage = stats.get("disk")
        disk_total_bytes = stats.get("disk_total_bytes")
        disk_used_bytes = stats.get("disk_used_bytes")
        disk_free_bytes = stats.get("disk_free_bytes")

        if visible_detail == "disk":
            disk_lines = [
                self.format_stat("Usage", disk_usage, "%"),
                self.format_stat("Used", self.format_used_total(disk_used_bytes, disk_total_bytes)),
            ]
            self.info_labels["disk"].setText("\n".join(disk_lines))

            self.ui.disk_detail_usage_bar.setValue(int(disk_usage) if isinstance(disk_usage, (int, float)) else 0)
            self.ui.disk_drive_value.setText(stats.get("disk_path") or "Unavailable")
            self.ui.disk_used_value.setText(self.format_bytes(disk_used_bytes))
            self.ui.disk_free_value.setText(self.format_bytes(disk_free_bytes))
            self.ui.disk_total_value.setText(self.format_bytes(disk_total_bytes))
            self.ui.disk_usage_value.setText(self.format_percent(disk_usage))
            self.ui.disk_read_speed_value.setText(self.format_rate(stats.get("disk_read_bps")))
            self.ui.disk_write_speed_value.setText(self.format_rate(stats.get("disk_write_bps")))
            self.ui.disk_active_time_value.setText(self.format_percent(stats.get("disk_active_time")))
            self.ui.disk_health_status_value.setText(self.get_disk_health_status(disk_usage))
            self.ui.disk_capacity_warning_value.setText(self.get_disk_capacity_warning(disk_usage))
            self.ui.disk_cleanup_hint_value.setText(self.get_disk_cleanup_hint(disk_usage, disk_free_bytes))
            self.update_ram_disk_graphs(detail_kind="disk")

    def setup_cpu_graphs(self):
        self.cpu_load_plot = self.create_plot_widget()
        self.cpu_load_plot.setLabel('left', 'Usage', units='%')
        self.cpu_load_plot.setLabel('bottom', 'Time')
        self.cpu_load_plot.setYRange(0, 100)
        self.disable_zoom(self.cpu_load_plot)
        self.cpu_load_curve = self.create_area_curve(self.cpu_load_plot, self.load_color)
        self.cpu_load_avg_curve = self.cpu_load_plot.plot([], [], pen=pg.mkPen(self.avg_color, width=1, style=Qt.PenStyle.DashLine))
        self.cpu_load_peak_curve = self.cpu_load_plot.plot([], [], pen=pg.mkPen(self.peak_color, width=1, style=Qt.PenStyle.DashDotLine))
        configure_plot_curve_rendering(self.cpu_load_avg_curve)
        configure_plot_curve_rendering(self.cpu_load_peak_curve)
        layout = QVBoxLayout(self.ui.load)
        layout.addWidget(self.create_filter_dropdown())
        layout.addWidget(self.cpu_load_plot)

        # Temperature tab with dropdown
        self.cpu_temp_plot = self.create_plot_widget()
        self.cpu_temp_plot.setLabel('left', 'Temperature', units=self.monitoring_service.get_temp_unit_label())
        self.cpu_temp_plot.setLabel('bottom', 'Time')
        self.disable_zoom(self.cpu_temp_plot)
        self.cpu_temp_curve = self.create_area_curve(self.cpu_temp_plot, self.temp_color)
        self.cpu_temp_avg_curve = self.cpu_temp_plot.plot([], [], pen=pg.mkPen(self.avg_color, width=1, style=Qt.PenStyle.DashLine))
        self.cpu_temp_peak_curve = self.cpu_temp_plot.plot([], [], pen=pg.mkPen(self.peak_color, width=1, style=Qt.PenStyle.DashDotLine))
        configure_plot_curve_rendering(self.cpu_temp_avg_curve)
        configure_plot_curve_rendering(self.cpu_temp_peak_curve)
        self.cpu_temp_max_label = QLabel("Max observed: Unavailable")
        self.cpu_temp_max_label.font().setPointSize(10)
        layout = QVBoxLayout(self.ui.temperature)
        layout.addWidget(self.create_filter_dropdown())
        layout.addWidget(self.cpu_temp_plot)
        layout.addWidget(self.cpu_temp_max_label)

        # Fan Speed tab with dropdown
        self.cpu_fan_plot = self.create_plot_widget()
        self.cpu_fan_plot.setLabel('left', 'Fan Speed', units='RPM')
        self.cpu_fan_plot.setLabel('bottom', 'Time')
        self.disable_zoom(self.cpu_fan_plot)
        self.cpu_fan_curve = self.create_area_curve(self.cpu_fan_plot, self.fan_color)
        self.cpu_fan_avg_curve = self.cpu_fan_plot.plot([], [], pen=pg.mkPen(self.avg_color, width=1, style=Qt.PenStyle.DashLine))
        self.cpu_fan_peak_curve = self.cpu_fan_plot.plot([], [], pen=pg.mkPen(self.peak_color, width=1, style=Qt.PenStyle.DashDotLine))
        configure_plot_curve_rendering(self.cpu_fan_avg_curve)
        configure_plot_curve_rendering(self.cpu_fan_peak_curve)
        self.cpu_fan_max_label = QLabel("Max observed: Unavailable")
        self.cpu_fan_max_label.font().setPointSize(10)
        layout = QVBoxLayout(self.ui.fan_speed)
        layout.addWidget(self.create_filter_dropdown())
        layout.addWidget(self.cpu_fan_plot)
        layout.addWidget(self.cpu_fan_max_label)

    def setup_gpu_graphs(self):
        self.gpu_load_plot = self.create_plot_widget()
        self.gpu_load_plot.setLabel('left', 'Usage', units='%')
        self.gpu_load_plot.setYRange(0, 100)
        self.gpu_load_plot.setLabel('bottom', 'Time')
        self.disable_zoom(self.gpu_load_plot)
        self.gpu_load_curve = self.create_area_curve(self.gpu_load_plot, self.load_color)
        self.gpu_load_avg_curve = self.gpu_load_plot.plot([], [], pen=pg.mkPen(self.avg_color, width=1, style=Qt.PenStyle.DashLine))
        self.gpu_load_peak_curve = self.gpu_load_plot.plot([], [], pen=pg.mkPen(self.peak_color, width=1, style=Qt.PenStyle.DashDotLine))
        configure_plot_curve_rendering(self.gpu_load_avg_curve)
        configure_plot_curve_rendering(self.gpu_load_peak_curve)
        layout = QVBoxLayout(self.ui.gpu_load_tab)
        layout.addWidget(self.create_filter_dropdown())
        layout.addWidget(self.gpu_load_plot)

        self.gpu_temp_plot = self.create_plot_widget()
        self.gpu_temp_plot.setLabel('left', 'Temperature', units=self.monitoring_service.get_temp_unit_label())
        self.gpu_temp_plot.setLabel('bottom', 'Time')
        self.disable_zoom(self.gpu_temp_plot)
        self.gpu_temp_curve = self.create_area_curve(self.gpu_temp_plot, self.temp_color)
        self.gpu_temp_avg_curve = self.gpu_temp_plot.plot([], [], pen=pg.mkPen(self.avg_color, width=1, style=Qt.PenStyle.DashLine))
        self.gpu_temp_peak_curve = self.gpu_temp_plot.plot([], [], pen=pg.mkPen(self.peak_color, width=1, style=Qt.PenStyle.DashDotLine))
        configure_plot_curve_rendering(self.gpu_temp_avg_curve)
        configure_plot_curve_rendering(self.gpu_temp_peak_curve)
        self.gpu_temp_max_label = QLabel("Max observed: Unavailable")
        self.gpu_temp_max_label.font().setPointSize(10)

        layout = QVBoxLayout(self.ui.gpu_temp_tab)
        layout.addWidget(self.create_filter_dropdown())
        layout.addWidget(self.gpu_temp_plot)
        layout.addWidget(self.gpu_temp_max_label)

        self.gpu_fan_plot = self.create_plot_widget()
        self.gpu_fan_plot.setLabel('left', 'Fan Speed', units='RPM')
        self.gpu_fan_plot.setLabel('bottom', 'Time')
        self.disable_zoom(self.gpu_fan_plot)
        self.gpu_fan_curve = self.create_area_curve(self.gpu_fan_plot, self.fan_color)
        self.gpu_fan_avg_curve = self.gpu_fan_plot.plot([], [], pen=pg.mkPen(self.avg_color, width=1, style=Qt.PenStyle.DashLine))
        self.gpu_fan_peak_curve = self.gpu_fan_plot.plot([], [], pen=pg.mkPen(self.peak_color, width=1, style=Qt.PenStyle.DashDotLine))
        configure_plot_curve_rendering(self.gpu_fan_avg_curve)
        configure_plot_curve_rendering(self.gpu_fan_peak_curve)
        self.gpu_fan_max_label = QLabel("Max observed: Unavailable")
        self.gpu_fan_max_label.font().setPointSize(10)
        layout = QVBoxLayout(self.ui.gpu_fan_tab)
        layout.addWidget(self.create_filter_dropdown())
        layout.addWidget(self.gpu_fan_plot)
        layout.addWidget(self.gpu_fan_max_label)

    def setup_ram_graphs(self):
        self.ram_plot = self.create_plot_widget()
        self.ram_plot.setLabel('left', 'Usage', units='%')
        self.ram_plot.setLabel('bottom', 'Time')
        self.ram_plot.setYRange(0, 100)
        self.disable_zoom(self.ram_plot)
        self.ram_curve = self.create_area_curve(self.ram_plot, "#4ff75d")
        self.ram_avg_curve = self.ram_plot.plot([], [], pen=pg.mkPen(self.avg_color, width=1, style=Qt.PenStyle.DashLine))
        self.ram_peak_curve = self.ram_plot.plot([], [], pen=pg.mkPen(self.peak_color, width=1, style=Qt.PenStyle.DashDotLine))
        configure_plot_curve_rendering(self.ram_avg_curve)
        configure_plot_curve_rendering(self.ram_peak_curve)
        self.ui.ram_chart_placeholder.hide()
        self.ui.ram_chart_container_layout.addWidget(self.ram_plot)

        self.disk_plot = self.create_plot_widget()
        self.disk_plot.setLabel('left', 'Usage', units='%')
        self.disk_plot.setLabel('bottom', 'Time')
        self.disk_plot.setYRange(0, 100)
        self.disable_zoom(self.disk_plot)
        self.disk_curve = self.create_area_curve(self.disk_plot, "#f39c35")
        self.disk_avg_curve = self.disk_plot.plot([], [], pen=pg.mkPen(self.avg_color, width=1, style=Qt.PenStyle.DashLine))
        self.disk_peak_curve = self.disk_plot.plot([], [], pen=pg.mkPen(self.peak_color, width=1, style=Qt.PenStyle.DashDotLine))
        configure_plot_curve_rendering(self.disk_avg_curve)
        configure_plot_curve_rendering(self.disk_peak_curve)
        self.ui.disk_chart_placeholder.hide()
        self.ui.disk_chart_container_layout.addWidget(self.disk_plot)

    def update_cpu_graphs(self):
        self.plot_series(self.cpu_load_history, self.cpu_load_curve, "cpu_load", self.cpu_load_avg_curve, self.cpu_load_peak_curve, self.cpu_load_plot)
        self.plot_series(self.cpu_temp_history, self.cpu_temp_curve, "cpu_temp", self.cpu_temp_avg_curve, self.cpu_temp_peak_curve, self.cpu_temp_plot)
        self.plot_series(self.cpu_fan_history, self.cpu_fan_curve, "cpu_fan", self.cpu_fan_avg_curve, self.cpu_fan_peak_curve, self.cpu_fan_plot)
        self.apply_temperature_visuals("cpu_temp", self.cpu_temp_curve, self.cpu_temp_plot, self.cpu_temp_history)
        self.update_cpu_labels()

    def update_gpu_graphs(self):
        self.plot_series(self.gpu_load_history, self.gpu_load_curve, "gpu_load", self.gpu_load_avg_curve, self.gpu_load_peak_curve, self.gpu_load_plot)
        self.plot_series(self.gpu_temp_history, self.gpu_temp_curve, "gpu_temp", self.gpu_temp_avg_curve, self.gpu_temp_peak_curve, self.gpu_temp_plot)
        self.plot_series(self.gpu_fan_history, self.gpu_fan_curve, "gpu_fan", self.gpu_fan_avg_curve, self.gpu_fan_peak_curve, self.gpu_fan_plot)
        self.apply_temperature_visuals("gpu_temp", self.gpu_temp_curve, self.gpu_temp_plot, self.gpu_temp_history)
        self.update_gpu_labels()

    def update_ram_disk_graphs(self, detail_kind=None):
        if detail_kind in (None, "ram"):
            self.plot_series(self.ram_usage_history, self.ram_curve, "ram", self.ram_avg_curve, self.ram_peak_curve, self.ram_plot)
        if detail_kind in (None, "disk"):
            self.plot_series(self.disk_usage_history, self.disk_curve, "disk", self.disk_avg_curve, self.disk_peak_curve, self.disk_plot)

    def update_cpu_labels(self):
        cpu_temp_max = self.max_for_window(self.cpu_temp_history)
        cpu_fan_max = self.max_for_window(self.cpu_fan_history)

        if cpu_temp_max is None:
            self.cpu_temp_max_label.setText("Max observed: Unavailable")
        else:
            converted = self.monitoring_service.convert_temperature(cpu_temp_max)
            self.cpu_temp_max_label.setText(
                f"Max observed: {converted:.1f}{self.monitoring_service.get_temp_unit_label()}"
            )

        if cpu_fan_max is None:
            self.cpu_fan_max_label.setText("Max observed: Unavailable")
        else:
            self.cpu_fan_max_label.setText(f"Max observed: {cpu_fan_max:.0f} RPM")

    def update_gpu_labels(self):
        gpu_temp_max = self.max_for_window(self.gpu_temp_history)
        gpu_fan_max = self.max_for_window(self.gpu_fan_history)

        if gpu_temp_max is None:
            self.gpu_temp_max_label.setText("Max observed: Unavailable")
        else:
            converted = self.monitoring_service.convert_temperature(gpu_temp_max)
            self.gpu_temp_max_label.setText(
                f"Max observed: {converted:.1f}{self.monitoring_service.get_temp_unit_label()}"
            )

        if gpu_fan_max is None:
            self.gpu_fan_max_label.setText("Max observed: Unavailable")
        else:
            self.gpu_fan_max_label.setText(f"Max observed: {gpu_fan_max:.0f} RPM")

    def max_for_window(self, series):
        cutoff = datetime.now() - timedelta(minutes=self.time_window_minutes)
        values = [value for ts, value in series if ts >= cutoff and value is not None]
        if not values:
            return None
        return max(values)

    def load_recent_history(self):
        monitoring_service = getattr(self, "monitoring_service", None)
        load_history = getattr(monitoring_service, "load_recent_history", None)
        if callable(load_history):
            load_history(reset_latest_stats=False)
            self.attach_history_buffers()

        self.update_cpu_graphs()
        self.update_gpu_graphs()
        self.update_ram_disk_graphs()

    def clear_history_cache(self):
        monitoring_service = getattr(self, "monitoring_service", None)
        clear_history = getattr(monitoring_service, "clear_history", None)
        if callable(clear_history):
            clear_history()
            self.attach_history_buffers()

        histories = (
            self.cpu_load_history,
            self.cpu_temp_history,
            self.cpu_fan_history,
            self.gpu_load_history,
            self.gpu_temp_history,
            self.gpu_fan_history,
            self.ram_usage_history,
            self.disk_usage_history,
        )
        for history in histories:
            history.clear()

        self.latest_stats = {}
        self.last_history_timestamp = None

        if hasattr(self, "cpu_temp_max_label"):
            self.cpu_temp_max_label.setText("Max observed: Unavailable")
        if hasattr(self, "cpu_fan_max_label"):
            self.cpu_fan_max_label.setText("Max observed: Unavailable")
        if hasattr(self, "gpu_temp_max_label"):
            self.gpu_temp_max_label.setText("Max observed: Unavailable")
        if hasattr(self, "gpu_fan_max_label"):
            self.gpu_fan_max_label.setText("Max observed: Unavailable")

        self.update_cpu_graphs()
        self.update_gpu_graphs()
        self.update_ram_disk_graphs()

    def convert_timestamp(self, ts):
        return to_datetime(ts)

    def plot_series(self, series, curve, key, avg_curve=None, peak_curve=None, plot_widget=None):
        if not hasattr(self, "reference_line_meta"):
            self.reference_line_meta = {}
        if not hasattr(self, "last_reference_hover"):
            self.last_reference_hover = None

        # filter by time window
        window_end = datetime.now()
        cutoff = window_end - timedelta(minutes=self.time_window_minutes)
        filtered = [(ts, val) for ts, val in series if ts >= cutoff]

        observed_values = [self.maybe_convert_temp(value, key) for _, value in filtered]
        filtered = downsample_series_points(filtered, max_plot_points(self.time_window_minutes))

        if not filtered:
            curve.setData([], [])
            if avg_curve:
                avg_curve.setData([], [])
            if peak_curve:
                peak_curve.setData([], [])
            if plot_widget in self.reference_line_meta:
                self.reference_line_meta.pop(plot_widget, None)
            return

        # use epoch seconds so the dateaxisitem can display real time labels
        xs = [ts.timestamp() for ts, _ in filtered]
        ys = [self.maybe_convert_temp(val, key) for _, val in filtered]

        curve.setData(xs, ys)
        avg_val = None
        peak_val = None
        if avg_curve:
            avg_val = sum(observed_values) / len(observed_values)
            avg_curve.setData([xs[0], xs[-1]], [avg_val, avg_val])
        if peak_curve:
            peak_val = max(observed_values)
            peak_curve.setData([xs[0], xs[-1]], [peak_val, peak_val])

        if plot_widget is not None:
            window_start_ts = cutoff.timestamp()
            window_end_ts = window_end.timestamp()
            if window_end_ts <= window_start_ts:
                window_end_ts = window_start_ts + 60.0
            plot_widget.setXRange(window_start_ts, window_end_ts, padding=0.02)

            if key in ("cpu_fan", "gpu_fan"):
                upper = max(100.0, (max(ys) * 1.1) if ys else 100.0)
                plot_widget.setYRange(0, upper, padding=0.02)

            self.reference_line_meta[plot_widget] = {
                "avg": avg_val,
                "peak": peak_val,
                "unit": self.reference_unit_for_key(key),
            }

    def create_plot_widget(self):
        time_axis = MonitoringDateAxis(orientation='bottom')
        plot = pg.PlotWidget(axisItems={'bottom': time_axis})
        self.apply_plot_theme(plot)
        configure_plot_widget_rendering(plot, downsampling_mode='peak')
        plot.scene().sigMouseMoved.connect(lambda pos, p=plot: self.on_reference_line_hover(p, pos))
        return plot

    def reference_unit_for_key(self, key):
        if key in ("cpu_temp", "gpu_temp"):
            return self.monitoring_service.get_temp_unit_label()
        if key in ("cpu_fan", "gpu_fan"):
            return "RPM"
        return "%"

    def format_reference_line_value(self, value, unit):
        if not isinstance(value, (int, float)):
            return "Unavailable"
        if unit == "RPM":
            return f"{value:.0f} RPM"
        if unit == "%":
            return f"{value:.1f}%"
        return f"{value:.1f}{unit}"

    def on_reference_line_hover(self, plot_widget, scene_pos):
        if not hover_tip_allowed(plot_widget):
            self.last_reference_hover = None
            QToolTip.hideText()
            return
        if not hasattr(self, "reference_line_meta"):
            self.reference_line_meta = {}
        if not hasattr(self, "last_reference_hover"):
            self.last_reference_hover = None

        meta = self.reference_line_meta.get(plot_widget)
        if not meta:
            return

        view_box = plot_widget.getViewBox()
        if view_box is None:
            return

        if not plot_widget.sceneBoundingRect().contains(scene_pos):
            self.last_reference_hover = None
            QToolTip.hideText()
            return

        mouse_y = view_box.mapSceneToView(scene_pos).y()
        y_range = view_box.viewRange()[1]
        span = max(1.0, y_range[1] - y_range[0])
        tolerance = span * 0.03

        candidates = []
        if isinstance(meta.get("avg"), (int, float)):
            candidates.append(("Average", meta["avg"]))
        if isinstance(meta.get("peak"), (int, float)):
            candidates.append(("Peak", meta["peak"]))
        if not candidates:
            return

        best_name = None
        best_value = None
        best_diff = float("inf")
        for name, value in candidates:
            diff = abs(mouse_y - value)
            if diff < best_diff:
                best_diff = diff
                best_name = name
                best_value = value

        if best_diff > tolerance:
            self.last_reference_hover = None
            QToolTip.hideText()
            return

        signature = (id(plot_widget), best_name)
        if signature == self.last_reference_hover:
            return
        self.last_reference_hover = signature

        unit = meta.get("unit", "")
        value_text = self.format_reference_line_value(best_value, unit)
        QToolTip.showText(QCursor.pos(), f"{best_name}: {value_text}", plot_widget)

    def apply_plot_theme(self, plot_widget):
        apply_neutral_plot_theme(plot_widget)

    def create_filter_dropdown(self):
        container = QHBoxLayout()
        label = QLabel("Time Range:")
        dropdown = QComboBox()
        dropdown.addItem("Past 10 minutes", 10)
        dropdown.addItem("Past 30 minutes", 30)
        dropdown.addItem("Past hour", 60)
        dropdown.addItem("Past 12 hours", 12 * 60)
        self.time_filter_dropdowns.append(dropdown)
        current_index = dropdown.findData(self.time_window_minutes)
        dropdown.setCurrentIndex(current_index if current_index >= 0 else 0)
        dropdown.currentIndexChanged.connect(
            lambda idx, dd=dropdown: self.on_filter_changed(dd, idx)
        )
        container.addWidget(label)
        container.addWidget(dropdown)
        container.addStretch()

        widget = QWidget()
        widget.setLayout(container)
        return widget

    def set_time_window(self, minutes):
        self.time_window_minutes = minutes
        visible_detail = self.current_detail_shown()
        if visible_detail == "cpu":
            self.update_cpu_graphs()
        elif visible_detail == "gpu":
            self.update_gpu_graphs()
        elif visible_detail in ("ram", "disk"):
            self.update_ram_disk_graphs(detail_kind=visible_detail)

    def on_filter_changed(self, source_dropdown, index):
        minutes = source_dropdown.itemData(index)
        if minutes is None:
            return
        if self.time_window_minutes == minutes:
            return
        self.time_window_minutes = minutes
        for dropdown in self.time_filter_dropdowns:
            if dropdown is source_dropdown:
                continue
            dropdown.blockSignals(True)
            sync_index = dropdown.findData(minutes)
            if sync_index >= 0:
                dropdown.setCurrentIndex(sync_index)
            dropdown.blockSignals(False)
        visible_detail = self.current_detail_shown()
        if visible_detail == "cpu":
            self.update_cpu_graphs()
        elif visible_detail == "gpu":
            self.update_gpu_graphs()
        elif visible_detail in ("ram", "disk"):
            self.update_ram_disk_graphs(detail_kind=visible_detail)

    def disable_zoom(self, plot_widget):
        plot_widget.setMouseEnabled(x=False, y=False)
        plot_widget.setMenuEnabled(False)

    def on_temp_changed(self, _unit):
        self.update_temperature_labels()
        visible_detail = self.current_detail_shown()
        if visible_detail == "cpu":
            self.update_cpu_graphs()
        elif visible_detail == "gpu":
            self.update_gpu_graphs()
        if self.latest_stats:
            self.update_ui(self.latest_stats)

    def update_temperature_labels(self):
        unit_label = self.monitoring_service.get_temp_unit_label()
        self.cpu_temp_plot.setLabel('left', 'Temperature', units=unit_label)
        self.gpu_temp_plot.setLabel('left', 'Temperature', units=unit_label)

    def maybe_convert_temp(self, value, key):
        if value is None:
            return value
        if key not in ("cpu_temp", "gpu_temp"):
            return value
        return self.monitoring_service.convert_temperature(value)

    def format_temperature(self, value):
        return self.monitoring_service.format_temperature(value)

    def format_temp_stat(self, label, value):
        if not self.has_sensor_value(value):
            return f"{label}: Unavailable"
        return f"{label}: {self.monitoring_service.format_temperature(value)}"

    def format_percent(self, value):
        if not isinstance(value, (int, float)):
            return "Unavailable"
        return f"{value:.1f}%"

    def format_bytes(self, value):
        if not isinstance(value, (int, float)):
            return "Unavailable"
        return size_fmt(value)

    def format_rate(self, value):
        if not isinstance(value, (int, float)):
            return "Unavailable"
        return f"{size_fmt(value)}/s"

    def format_used_total(self, used, total):
        if not isinstance(used, (int, float)) or not isinstance(total, (int, float)):
            return "Unavailable"
        return f"{self.format_bytes(used)} / {self.format_bytes(total)}"

    def format_virtual_summary(self, virtual_percent, virtual_used, virtual_total):
        usage_text = self.format_used_total(virtual_used, virtual_total)
        percent_text = self.format_percent(virtual_percent)
        if percent_text == "Unavailable":
            return usage_text
        if usage_text == "Unavailable":
            return percent_text
        return f"{percent_text} ({usage_text})"

    def get_ram_health_status(self, usage_percent):
        if not isinstance(usage_percent, (int, float)):
            return "Unavailable"
        if usage_percent >= 90:
            return "Critical memory pressure"
        if usage_percent >= 80:
            return "High usage"
        if usage_percent >= 65:
            return "Moderate usage"
        return "Healthy"

    def get_ram_pressure_text(self, usage_percent):
        if not isinstance(usage_percent, (int, float)):
            return "No data"
        if usage_percent >= 90:
            return "Very high pressure - expect stutter and app slowdowns"
        if usage_percent >= 80:
            return "High pressure - close heavy apps if possible"
        if usage_percent >= 65:
            return "Moderate pressure"
        return "Low pressure"

    def get_ram_paging_text(self, virtual_percent, virtual_used, virtual_total):
        if not isinstance(virtual_total, (int, float)) or virtual_total <= 0:
            return "Virtual memory not configured or unavailable"
        if not isinstance(virtual_percent, (int, float)):
            return "Virtual memory available"
        usage_text = self.format_used_total(virtual_used, virtual_total)
        return f"{self.format_percent(virtual_percent)} in use ({usage_text})"

    def get_disk_health_status(self, usage_percent):
        if not isinstance(usage_percent, (int, float)):
            return "Unavailable"
        if usage_percent >= 95:
            return "Critical - disk almost full"
        if usage_percent >= 85:
            return "Warning - low free space"
        return "Healthy"

    def get_disk_capacity_warning(self, usage_percent):
        if not isinstance(usage_percent, (int, float)):
            return "No data"
        if usage_percent >= 95:
            return "Immediate cleanup recommended"
        if usage_percent >= 85:
            return "Consider cleaning large files soon"
        if usage_percent >= 75:
            return "Capacity trending upward"
        return "Capacity level is stable"

    def get_disk_cleanup_hint(self, usage_percent, free_bytes):
        if isinstance(free_bytes, (int, float)):
            return f"Free space remaining: {self.format_bytes(free_bytes)}"
        if not isinstance(usage_percent, (int, float)):
            return "Cleanup guidance unavailable"
        if usage_percent >= 85:
            return "Run cleanup and remove old downloads/logs"
        return "No urgent cleanup action needed"
