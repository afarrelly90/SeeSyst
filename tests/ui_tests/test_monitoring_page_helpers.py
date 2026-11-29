from PySideExtn.RoundProgressBar import RoundProgressBar

from app.pages.monitoring_page import StatsPage
import app.pages.monitoring_page as monitoring_mod


def make_page():
    return StatsPage.__new__(StatsPage)


def test_has_sensor_value_respects_allow_zero():
    page = make_page()

    assert page.has_sensor_value(10) is True
    assert page.has_sensor_value(0) is False
    assert page.has_sensor_value(0, allow_zero=True) is True
    assert page.has_sensor_value(-1, allow_zero=True) is False
    assert page.has_sensor_value(None) is False


def test_format_percent_and_bytes_handle_missing_values():
    page = make_page()
    assert page.format_percent(42.345) == "42.3%"
    assert page.format_percent(None) == "Unavailable"
    assert page.format_bytes(1024) == "1.00 KB"
    assert page.format_bytes(None) == "Unavailable"


def test_format_rate_and_used_total_text():
    page = make_page()

    assert page.format_rate(2048) == "2.00 KB/s"
    assert page.format_rate(None) == "Unavailable"

    assert page.format_used_total(1024, 2048) == "1.00 KB / 2.00 KB"
    assert page.format_used_total(None, 2048) == "Unavailable"


def test_ram_status_text_across_thresholds():
    page = make_page()

    assert page.get_ram_health_status(None) == "Unavailable"
    assert page.get_ram_health_status(55) == "Healthy"
    assert page.get_ram_health_status(70) == "Moderate usage"
    assert page.get_ram_health_status(85) == "High usage"
    assert page.get_ram_health_status(95) == "Critical memory pressure"

    assert page.get_ram_pressure_text(None) == "No data"
    assert page.get_ram_pressure_text(60) == "Low pressure"
    assert page.get_ram_pressure_text(70) == "Moderate pressure"
    assert page.get_ram_pressure_text(85) == "High pressure - close heavy apps if possible"
    assert page.get_ram_pressure_text(92) == "Very high pressure - expect stutter and app slowdowns"


def test_ram_paging_text_uses_virtual_metrics():
    page = make_page()

    assert page.get_ram_paging_text(None, None, 0) == "Virtual memory not configured or unavailable"
    assert page.get_ram_paging_text(None, 100, 200) == "Virtual memory available"
    assert page.get_ram_paging_text(50, 100, 200) == "50.0% in use (100 B / 200 B)"


def test_disk_status_and_hint_text():
    page = make_page()

    assert page.get_disk_health_status(None) == "Unavailable"
    assert page.get_disk_health_status(70) == "Healthy"
    assert page.get_disk_health_status(90) == "Warning - low free space"
    assert page.get_disk_health_status(97) == "Critical - disk almost full"

    assert page.get_disk_capacity_warning(None) == "No data"
    assert page.get_disk_capacity_warning(70) == "Capacity level is stable"
    assert page.get_disk_capacity_warning(80) == "Capacity trending upward"
    assert page.get_disk_capacity_warning(90) == "Consider cleaning large files soon"
    assert page.get_disk_capacity_warning(97) == "Immediate cleanup recommended"

    assert page.get_disk_cleanup_hint(90, 1024) == "Free space remaining: 1.00 KB"
    assert page.get_disk_cleanup_hint(None, None) == "Cleanup guidance unavailable"
    assert page.get_disk_cleanup_hint(90, None) == "Run cleanup and remove old downloads/logs"
    assert page.get_disk_cleanup_hint(60, None) == "No urgent cleanup action needed"


class DummyTabWidget:
    def __init__(self, pages, enabled=None, current=0):
        self.pages = pages
        self.enabled = list(enabled or [True] * len(pages))
        self.current = current
        self.props = {}

    def indexOf(self, page):
        try:
            return self.pages.index(page)
        except ValueError:
            return -1

    def setTabEnabled(self, index, enabled):
        self.enabled[index] = enabled

    def setProperty(self, key, value):
        self.props[key] = value

    def currentIndex(self):
        return self.current

    def isTabEnabled(self, index):
        return self.enabled[index]

    def count(self):
        return len(self.pages)

    def setCurrentIndex(self, index):
        self.current = index


class DummyDropdown:
    def __init__(self, values, index=0):
        self.values = list(values)
        self.index = index
        self.blocked = []

    def itemData(self, index):
        return self.values[index]

    def findData(self, value):
        try:
            return self.values.index(value)
        except ValueError:
            return -1

    def setCurrentIndex(self, index):
        self.index = index

    def blockSignals(self, state):
        self.blocked.append(state)


class DummyCurve:
    def __init__(self):
        self.data_calls = []
        self.pen = None
        self.brush = None
        self.fill_level = None

    def setData(self, xs, ys):
        self.data_calls.append((list(xs), list(ys)))

    def setPen(self, pen):
        self.pen = pen

    def setBrush(self, brush):
        self.brush = brush

    def setFillLevel(self, value):
        self.fill_level = value


class DummyPlot:
    def __init__(self):
        self.ranges = []
        self.labels = []
        self.x_ranges = []

    def setYRange(self, low, high, padding=0):
        self.ranges.append((low, high, padding))

    def setXRange(self, low, high, padding=0):
        self.x_ranges.append((low, high, padding))

    def setLabel(self, side, text, units=None):
        self.labels.append((side, text, units))


class DummyLabel:
    def __init__(self):
        self.text = ""

    def setText(self, value):
        self.text = value


class DummyMonitoringService:
    def convert_temperature(self, value):
        return value + 1.0

    def get_temp_unit_label(self):
        return "C"


class DummyValueWidget:
    def __init__(self):
        self.value = None

    def setValue(self, value):
        self.value = value


class DummyTextWidget:
    def __init__(self):
        self.text = ""

    def setText(self, text):
        self.text = text


class DummyStyle:
    def __init__(self):
        self.calls = []

    def unpolish(self, widget):
        self.calls.append(("unpolish", widget))

    def polish(self, widget):
        self.calls.append(("polish", widget))


class DummyMetricLabel:
    def __init__(self):
        self.text = ""
        self.properties = {}
        self.style_obj = DummyStyle()
        self.updated = 0

    def setText(self, value):
        self.text = value

    def setProperty(self, key, value):
        self.properties[key] = value

    def style(self):
        return self.style_obj

    def update(self):
        self.updated += 1


class DummyFrame:
    def __init__(self):
        self.mousePressEvent = None
        self.mouse_tracking = []

    def setMouseTracking(self, value):
        self.mouse_tracking.append(value)


class DummyStackedWidget:
    def __init__(self, window, current=None):
        self._window = window
        self._current = current
        self.set_widget_calls = []

    def window(self):
        return self._window

    def currentWidget(self):
        return self._current

    def setCurrentWidget(self, widget):
        self._current = widget
        self.set_widget_calls.append(widget)


class DummyWindow:
    def __init__(self, visible=True, state=0):
        self._visible = visible
        self._state = state

    def isVisible(self):
        return self._visible

    def windowState(self):
        return self._state


class DummyEvent:
    def __init__(self, button):
        self._button = button

    def button(self):
        return self._button


class DummyHoverPoint:
    def __init__(self, y_value):
        self._y = y_value

    def y(self):
        return self._y


class DummyHoverViewBox:
    def __init__(self, y_value=0, y_range=(0, 100)):
        self.y_value = y_value
        self.y_range = y_range

    def mapSceneToView(self, _scene_pos):
        return DummyHoverPoint(self.y_value)

    def viewRange(self):
        return [(0, 1), list(self.y_range)]


class DummySceneRect:
    def __init__(self, contains=True):
        self._contains = contains

    def contains(self, _scene_pos):
        return self._contains


class DummyHoverPlot:
    def __init__(self, contains=True, view_box="default"):
        self._contains = contains
        self._view_box = DummyHoverViewBox() if view_box == "default" else view_box

    def getViewBox(self):
        return self._view_box

    def sceneBoundingRect(self):
        return DummySceneRect(self._contains)


def test_format_helpers_metric_display_and_card_click_binding():
    page = make_page()
    label = DummyMetricLabel()

    assert page.format_stat("Usage", None, "%") == "Usage: Unavailable"
    assert page.format_stat("Usage", 42, "%") == "Usage: 42%"
    assert page.format_sensor_stat("Fan", None, " RPM") == "Fan: Unavailable"
    assert page.format_sensor_stat("Fan", 0, " RPM", allow_zero=True) == "Fan: 0 RPM"

    page.set_metric_display(label, "Ready", True)
    assert label.text == "Ready"
    assert label.properties["sensorState"] == "ok"
    assert label.style_obj.calls == [("unpolish", label), ("polish", label)]
    assert label.updated == 1

    page.ui = type("Ui", (), {})()
    page.ui.monitoring_page = object()
    page.ui.stacked_widget = DummyStackedWidget(DummyWindow(), current=None)
    page.ui.cpu_frame = DummyFrame()
    page.ui.gpu_frame = DummyFrame()
    page.ui.ram_frame = DummyFrame()
    page.ui.disk_frame = DummyFrame()

    page.bind_card_clicks()
    assert page.ui.cpu_frame.mousePressEvent == page.on_cpu_pressed
    assert page.ui.gpu_frame.mousePressEvent == page.on_gpu_pressed
    assert page.ui.ram_frame.mousePressEvent == page.on_ram_pressed
    assert page.ui.disk_frame.mousePressEvent == page.on_disk_pressed
    assert page.ui.cpu_frame.mouse_tracking == [True]

    calls = []
    page.show_detail = lambda kind, event: calls.append((kind, event.button()))
    page.handle_card_press("cpu", DummyEvent(monitoring_mod.Qt.MouseButton.RightButton))
    page.handle_card_press("gpu", DummyEvent(monitoring_mod.Qt.MouseButton.LeftButton))
    assert calls == [("gpu", monitoring_mod.Qt.MouseButton.LeftButton)]

    page.show_main_stats()
    assert page.ui.stacked_widget.set_widget_calls[-1] is page.ui.monitoring_page


def test_tab_availability_enables_and_selects_active_tab():
    page = make_page()
    page.ui = type("Ui", (), {})()
    page.ui.load = object()
    page.ui.temperature = object()
    page.ui.fan_speed = object()
    page.ui.gpu_load_tab = object()
    page.ui.gpu_temp_tab = object()
    page.ui.gpu_fan_tab = object()
    page.ui.cpu_tabWidget = DummyTabWidget(
        [page.ui.load, page.ui.temperature, page.ui.fan_speed],
        enabled=[False, False, False],
        current=1,
    )
    page.ui.gpu_tabWidget = DummyTabWidget(
        [page.ui.gpu_load_tab, page.ui.gpu_temp_tab, page.ui.gpu_fan_tab],
        enabled=[True, True, True],
        current=1,
    )

    stats = {
        "cpu": 50,
        "cpu_temp": None,
        "fan_rpm": 1200,
        "gpu": None,
        "gpu_temp": 70,
        "gpu_fan": 0,
    }

    page.update_detail_tab_availability(stats)

    assert page.ui.cpu_tabWidget.enabled == [True, False, True]
    assert page.ui.gpu_tabWidget.enabled == [False, True, True]
    assert page.ui.cpu_tabWidget.current == 0
    assert page.ui.cpu_tabWidget.props["tabEnabled"] is True


def test_set_time_window_updates_visible_detail_only():
    page = make_page()
    calls = []
    page.current_detail_shown = lambda: "gpu"
    page.update_cpu_graphs = lambda: calls.append("cpu")
    page.update_gpu_graphs = lambda: calls.append("gpu")
    page.update_ram_disk_graphs = lambda detail_kind=None: calls.append(detail_kind)

    page.set_time_window(30)

    assert page.time_window_minutes == 30
    assert calls == ["gpu"]


def test_on_filter_changed_skips_none_and_same_value():
    page = make_page()
    page.time_window_minutes = 30
    page.time_filter_dropdowns = []
    page.current_detail_shown = lambda: "cpu"
    page.update_cpu_graphs = lambda: (_ for _ in ()).throw(AssertionError("should not run"))

    none_dropdown = DummyDropdown([None], index=0)
    page.on_filter_changed(none_dropdown, 0)
    assert page.time_window_minutes == 30

    same_dropdown = DummyDropdown([30], index=0)
    page.on_filter_changed(same_dropdown, 0)
    assert page.time_window_minutes == 30


def test_on_filter_changed_syncs_dropdowns_and_updates_ram_view():
    page = make_page()
    source = DummyDropdown([10, 60], index=0)
    peer = DummyDropdown([10, 60], index=0)
    page.time_window_minutes = 10
    page.time_filter_dropdowns = [source, peer]
    page.current_detail_shown = lambda: "ram"
    calls = []
    page.update_cpu_graphs = lambda: calls.append("cpu")
    page.update_gpu_graphs = lambda: calls.append("gpu")
    page.update_ram_disk_graphs = lambda detail_kind=None: calls.append(detail_kind)

    page.on_filter_changed(source, 1)

    assert page.time_window_minutes == 60
    assert peer.index == 1
    assert peer.blocked == [True, False]
    assert calls == ["ram"]


def test_plot_series_handles_empty_and_average_line(monkeypatch):
    page = make_page()
    page.time_window_minutes = 5
    now = monitoring_mod.datetime.now()
    old_ts = now - monitoring_mod.timedelta(minutes=30)
    new_ts = now - monitoring_mod.timedelta(minutes=1)
    page.maybe_convert_temp = lambda value, key: value + 1 if key == "cpu_temp" else value

    curve = DummyCurve()
    avg_curve = DummyCurve()

    page.plot_series([(old_ts, 10)], curve, "cpu_temp", avg_curve)
    assert curve.data_calls[-1] == ([], [])
    assert avg_curve.data_calls[-1] == ([], [])

    page.plot_series([(new_ts, 19), (now, 29)], curve, "cpu_temp", avg_curve)
    xs, ys = curve.data_calls[-1]
    assert len(xs) == 2
    assert ys == [20, 30]
    assert avg_curve.data_calls[-1][1] == [25.0, 25.0]


def test_plot_series_uses_selected_window_for_x_range():
    page = make_page()
    page.time_window_minutes = 30
    now = monitoring_mod.datetime.now()
    page.maybe_convert_temp = lambda value, key: value

    curve = DummyCurve()
    plot = DummyPlot()

    page.plot_series(
        [(now - monitoring_mod.timedelta(minutes=29), 10), (now, 20)],
        curve,
        "cpu_load",
        plot_widget=plot,
    )
    thirty_low, thirty_high, _ = plot.x_ranges[-1]

    page.time_window_minutes = 60
    page.plot_series(
        [(now - monitoring_mod.timedelta(minutes=59), 10), (now, 20)],
        curve,
        "cpu_load",
        plot_widget=plot,
    )
    hour_low, hour_high, _ = plot.x_ranges[-1]

    assert hour_high > hour_low
    assert thirty_high > thirty_low
    assert (hour_high - hour_low) > (thirty_high - thirty_low)


def test_temperature_visuals_adjusts_curve_and_range():
    page = make_page()
    page.temp_color = "#123456"
    page.monitoring_service = DummyMonitoringService()
    page.latest_stats = {"cpu_temp": 80}
    page.time_window_minutes = 60
    now = monitoring_mod.datetime.now()

    curve = DummyCurve()
    plot = DummyPlot()
    series = [(now - monitoring_mod.timedelta(minutes=1), 75), (now, 90)]

    page.apply_temperature_visuals("cpu_temp", curve, plot, series)

    assert curve.pen is not None
    assert curve.brush is not None
    assert curve.fill_level == 0
    assert plot.ranges
    low, high, _ = plot.ranges[-1]
    assert low == 0
    assert high > 90


def test_load_recent_history_populates_histories_and_updates():
    page = make_page()
    service = type("MonitoringServiceStub", (), {})()
    service.cpu_load_history = []
    service.cpu_temp_history = []
    service.cpu_fan_history = []
    service.gpu_load_history = []
    service.gpu_temp_history = []
    service.gpu_fan_history = []
    service.ram_usage_history = []
    service.disk_usage_history = []

    def load_recent_history(reset_latest_stats=False):
        service.cpu_load_history[:] = [("parsed:t1", 20)]
        service.cpu_temp_history[:] = [("parsed:t1", 70)]
        service.cpu_fan_history[:] = [("parsed:t1", 1500)]
        service.gpu_load_history[:] = [("parsed:t1", 30)]
        service.gpu_temp_history[:] = [("parsed:t1", 60)]
        service.gpu_fan_history[:] = [("parsed:t1", 1200)]
        service.ram_usage_history[:] = [("parsed:t1", 50)]
        service.disk_usage_history[:] = [("parsed:t1", 40)]

    service.load_recent_history = load_recent_history
    page.monitoring_service = service
    calls = []
    page.update_cpu_graphs = lambda: calls.append("cpu")
    page.update_gpu_graphs = lambda: calls.append("gpu")
    page.update_ram_disk_graphs = lambda: calls.append("ramdisk")

    page.load_recent_history()

    assert page.cpu_load_history == [("parsed:t1", 20)]
    assert page.gpu_temp_history == [("parsed:t1", 60)]
    assert page.ram_usage_history == [("parsed:t1", 50)]
    assert page.disk_usage_history == [("parsed:t1", 40)]
    assert calls == ["cpu", "gpu", "ramdisk"]


def test_temperature_label_and_conversion_helpers():
    page = make_page()
    page.monitoring_service = DummyMonitoringService()
    page.ui = type("Ui", (), {})()
    page.cpu_temp_plot = DummyPlot()
    page.gpu_temp_plot = DummyPlot()

    page.update_temperature_labels()

    assert page.cpu_temp_plot.labels[-1] == ("left", "Temperature", "C")
    assert page.gpu_temp_plot.labels[-1] == ("left", "Temperature", "C")
    assert page.maybe_convert_temp(None, "cpu_temp") is None
    assert page.maybe_convert_temp(10, "cpu") == 10
    assert page.maybe_convert_temp(10, "gpu_temp") == 11.0


def test_max_for_window_returns_none_when_no_recent_data():
    page = make_page()
    page.time_window_minutes = 1
    now = monitoring_mod.datetime.now()

    assert page.max_for_window([]) is None
    assert page.max_for_window([(now - monitoring_mod.timedelta(minutes=10), 99)]) is None
    assert page.max_for_window([(now, 42), (now, 50)]) == 50


def test_page_visibility_and_current_detail_detection():
    page = make_page()
    page.ui = type("Ui", (), {})()
    page.ui.monitoring_page = object()
    cpu_page = object()
    page.detail_pages = {"cpu": cpu_page}

    page.ui.stacked_widget = DummyStackedWidget(window=None, current=page.ui.monitoring_page)
    assert page.is_page_visible() is False
    minimized = monitoring_mod.Qt.WindowState.WindowMinimized
    page.ui.stacked_widget = DummyStackedWidget(DummyWindow(visible=True, state=minimized), current=page.ui.monitoring_page)
    assert page.is_page_visible() is False
    page.ui.stacked_widget = DummyStackedWidget(
        DummyWindow(visible=True, state=monitoring_mod.Qt.WindowState.WindowNoState),
        current=page.ui.monitoring_page,
    )
    assert page.is_page_visible() is True

    page.ui.stacked_widget = DummyStackedWidget(
        DummyWindow(visible=True, state=monitoring_mod.Qt.WindowState.WindowNoState),
        current=cpu_page,
    )
    assert page.is_page_visible() is True
    assert page.current_detail_shown() == "cpu"


def test_show_detail_requires_valid_kind_and_left_click():
    page = make_page()
    page.ui = type("Ui", (), {})()
    target = object()
    page.detail_pages = {"cpu": target}
    page.ui.stacked_widget = DummyStackedWidget(DummyWindow())
    calls = []
    page.update_detail_content = lambda: calls.append("updated")

    page.show_detail("unknown")
    assert page.ui.stacked_widget.set_widget_calls == []

    right_click = DummyEvent(monitoring_mod.Qt.MouseButton.RightButton)
    page.show_detail("cpu", right_click)
    assert page.ui.stacked_widget.set_widget_calls == []

    left_click = DummyEvent(monitoring_mod.Qt.MouseButton.LeftButton)
    page.show_detail("cpu", left_click)
    assert calls == ["updated"]
    assert page.ui.stacked_widget.set_widget_calls == [target]


def test_on_page_changed_refreshes_only_when_visible_with_stats():
    page = make_page()
    page.latest_stats = {}
    page.is_page_visible = lambda: True
    page.update_ui = lambda _stats: (_ for _ in ()).throw(AssertionError("should not run"))
    page.on_page_changed(0)

    called = []
    page.latest_stats = {"cpu": 10}
    page.is_page_visible = lambda: False
    page.update_ui = lambda _stats: called.append("ui")
    page.on_page_changed(0)
    assert called == []

    page.is_page_visible = lambda: True
    page.on_page_changed(0)
    assert called == ["ui"]


def test_update_ui_handles_unavailable_metrics_and_sets_fallbacks():
    page = make_page()
    page.ui = type("Ui", (), {})()
    page.is_page_visible = lambda: True
    page.update_detail_tab_availability = lambda _stats: None
    page.format_temperature = lambda value: f"{value}C"
    page.update_detail_content = lambda: None

    style_calls = []
    page.apply_load_gauge_style = lambda gauge, value: style_calls.append((gauge, value))
    metric_calls = []
    page.set_metric_display = lambda label, text, has_data: metric_calls.append((label, text, has_data))

    page.ui.cpu_load_bar = "cpu_gauge"
    page.ui.gpu_load_bar = "gpu_gauge"
    page.ui.cpu_temp_value = "cpu_temp"
    page.ui.cpu_fan_value = "cpu_fan"
    page.ui.cpu_clock_value = "cpu_clock"
    page.ui.gpu_temp_value = "gpu_temp"
    page.ui.gpu_fan_value = "gpu_fan"
    page.ui.gpu_clock_value = "gpu_clock"

    page.ui.cpu_temp_bar = DummyValueWidget()
    page.ui.cpu_fan_bar = DummyValueWidget()
    page.ui.cpu_clock_bar = DummyValueWidget()
    page.ui.gpu_temp_bar = DummyValueWidget()
    page.ui.gpu_fan_bar = DummyValueWidget()
    page.ui.gpu_clock_bar = DummyValueWidget()
    page.ui.ram_bar = DummyValueWidget()
    page.ui.disk_bar = DummyValueWidget()
    page.ui.read_speed = DummyTextWidget()
    page.ui.write_speed = DummyTextWidget()
    page.ui.ram_gb_free = DummyTextWidget()

    stats = {
        "cpu": 20,
        "cpu_temp": None,
        "fan_rpm": None,
        "cpu_clock": None,
        "gpu": None,
        "gpu_temp": None,
        "gpu_fan": None,
        "gpu_clock": None,
        "ram": 51,
        "disk": 62,
        "disk_read_bps": None,
        "disk_write_bps": None,
        "ram_used_bytes": 1,
        "ram_total_bytes": 0,
    }

    page.update_ui(stats)

    assert style_calls[0] == ("cpu_gauge", 20)
    assert style_calls[1] == ("gpu_gauge", 0)
    assert page.ui.cpu_temp_bar.value == 0
    assert page.ui.gpu_clock_bar.value == 0
    assert page.ui.ram_bar.value == 51
    assert page.ui.disk_bar.value == 62
    assert page.ui.read_speed.text == "Read: Unavailable"
    assert page.ui.write_speed.text == "Write: Unavailable"
    assert page.ui.ram_gb_free.text == "RAM usage unavailable"
    assert ("cpu_temp", "Unavailable", False) in metric_calls
    assert ("gpu_fan", "Unavailable", False) in metric_calls


def test_update_ui_handles_available_metrics_and_percentages():
    page = make_page()
    page.ui = type("Ui", (), {})()
    page.is_page_visible = lambda: True
    page.update_detail_tab_availability = lambda _stats: None
    page.format_temperature = lambda value: f"{value}C"
    page.update_detail_content = lambda: None

    page.apply_load_gauge_style = lambda _gauge, _value: None
    metric_calls = []
    page.set_metric_display = lambda label, text, has_data: metric_calls.append((label, text, has_data))

    page.ui.cpu_load_bar = "cpu_gauge"
    page.ui.gpu_load_bar = "gpu_gauge"
    page.ui.cpu_temp_value = "cpu_temp"
    page.ui.cpu_fan_value = "cpu_fan"
    page.ui.cpu_clock_value = "cpu_clock"
    page.ui.gpu_temp_value = "gpu_temp"
    page.ui.gpu_fan_value = "gpu_fan"
    page.ui.gpu_clock_value = "gpu_clock"

    page.ui.cpu_temp_bar = DummyValueWidget()
    page.ui.cpu_fan_bar = DummyValueWidget()
    page.ui.cpu_clock_bar = DummyValueWidget()
    page.ui.gpu_temp_bar = DummyValueWidget()
    page.ui.gpu_fan_bar = DummyValueWidget()
    page.ui.gpu_clock_bar = DummyValueWidget()
    page.ui.ram_bar = DummyValueWidget()
    page.ui.disk_bar = DummyValueWidget()
    page.ui.read_speed = DummyTextWidget()
    page.ui.write_speed = DummyTextWidget()
    page.ui.ram_gb_free = DummyTextWidget()

    stats = {
        "cpu": 20,
        "cpu_temp": 70,
        "fan_rpm": 2500,
        "cpu_fan_max": 5000,
        "cpu_clock": 1800,
        "cpu_max_clock": 3600,
        "gpu": 45,
        "gpu_temp": 80,
        "gpu_fan": 2000,
        "gpu_fan_max": 4000,
        "gpu_clock": 1500,
        "gpu_max_clock": 3000,
        "ram": 61,
        "disk": 72,
        "disk_read_bps": 1024,
        "disk_write_bps": 2048,
        "ram_used_bytes": 8 * (1024 ** 3),
        "ram_total_bytes": 16 * (1024 ** 3),
    }

    page.update_ui(stats)

    assert page.ui.cpu_temp_bar.value == 70
    assert page.ui.cpu_fan_bar.value == 50
    assert page.ui.cpu_clock_bar.value == 50
    assert page.ui.gpu_temp_bar.value == 80
    assert page.ui.gpu_fan_bar.value == 50
    assert page.ui.gpu_clock_bar.value == 50
    assert page.ui.read_speed.text == "Read: 1.00 KB/s"
    assert page.ui.write_speed.text == "Write: 2.00 KB/s"
    assert page.ui.ram_gb_free.text == "Capacity: 8.0GB / 16.0GB Used"
    assert ("cpu_temp", "70C", True) in metric_calls
    assert ("gpu_clock", "1500 MHz", True) in metric_calls


def test_update_detail_content_populates_ram_and_disk_sections():
    page = make_page()
    page.ui = type("Ui", (), {})()
    page.info_labels = {"ram": DummyLabel(), "disk": DummyLabel()}
    page.current_detail_shown = lambda: "ram"
    page.latest_stats = {
        "ram": 55,
        "ram_total_bytes": 2048,
        "ram_used_bytes": 1024,
        "ram_available_bytes": 1024,
        "ram_virtual_total_bytes": 4096,
        "ram_virtual_used_bytes": 1024,
        "ram_virtual_available_bytes": 3072,
        "ram_virtual_percent": 25,
    }
    page.ui.ram_physical_used_value = DummyTextWidget()
    page.ui.ram_physical_available_value = DummyTextWidget()
    page.ui.ram_physical_usage_value = DummyTextWidget()
    page.ui.ram_virtual_used_value = DummyTextWidget()
    page.ui.ram_virtual_available_value = DummyTextWidget()
    page.ui.ram_virtual_usage_value = DummyTextWidget()
    page.ui.ram_health_status_value = DummyTextWidget()
    page.ui.ram_pressure_value = DummyTextWidget()
    page.ui.ram_paging_value = DummyTextWidget()
    calls = []
    page.update_ram_disk_graphs = lambda detail_kind=None: calls.append(detail_kind)

    page.update_detail_content()

    assert "Usage: 55%" in page.info_labels["ram"].text
    assert "Physical: 1.00 KB / 2.00 KB" in page.info_labels["ram"].text
    assert page.ui.ram_physical_used_value.text == "1.00 KB"
    assert page.ui.ram_virtual_usage_value.text == "25.0%"
    assert page.ui.ram_health_status_value.text == "Healthy"
    assert page.ui.ram_paging_value.text == "25.0% in use (1.00 KB / 4.00 KB)"
    assert calls == ["ram"]

    page.current_detail_shown = lambda: "disk"
    page.latest_stats = {
        "disk": 91,
        "disk_total_bytes": 4096,
        "disk_used_bytes": 3072,
        "disk_free_bytes": 1024,
        "disk_path": "C:/",
        "disk_read_bps": 2048,
        "disk_write_bps": 1024,
        "disk_active_time": 44,
    }
    page.ui.disk_detail_usage_bar = DummyValueWidget()
    page.ui.disk_drive_value = DummyTextWidget()
    page.ui.disk_used_value = DummyTextWidget()
    page.ui.disk_free_value = DummyTextWidget()
    page.ui.disk_total_value = DummyTextWidget()
    page.ui.disk_usage_value = DummyTextWidget()
    page.ui.disk_read_speed_value = DummyTextWidget()
    page.ui.disk_write_speed_value = DummyTextWidget()
    page.ui.disk_active_time_value = DummyTextWidget()
    page.ui.disk_health_status_value = DummyTextWidget()
    page.ui.disk_capacity_warning_value = DummyTextWidget()
    page.ui.disk_cleanup_hint_value = DummyTextWidget()
    calls.clear()

    page.update_detail_content()

    assert "Usage: 91%" in page.info_labels["disk"].text
    assert page.ui.disk_detail_usage_bar.value == 91
    assert page.ui.disk_drive_value.text == "C:/"
    assert page.ui.disk_used_value.text == "3.00 KB"
    assert page.ui.disk_read_speed_value.text == "2.00 KB/s"
    assert "Warning" in page.ui.disk_health_status_value.text
    assert "1.00 KB" in page.ui.disk_cleanup_hint_value.text
    assert calls == ["disk"]


def test_update_cpu_gpu_labels_and_clear_history_cache_reset_state():
    page = make_page()
    page.monitoring_service = DummyMonitoringService()
    page.time_window_minutes = 60
    now = monitoring_mod.datetime.now()
    page.cpu_temp_history = [(now, 70)]
    page.cpu_fan_history = [(now, 1200)]
    page.gpu_temp_history = [(now, 65)]
    page.gpu_fan_history = [(now, 1500)]
    page.cpu_temp_max_label = DummyLabel()
    page.cpu_fan_max_label = DummyLabel()
    page.gpu_temp_max_label = DummyLabel()
    page.gpu_fan_max_label = DummyLabel()

    page.update_cpu_labels()
    page.update_gpu_labels()

    assert page.cpu_temp_max_label.text == "Max observed: 71.0C"
    assert page.cpu_fan_max_label.text == "Max observed: 1200 RPM"
    assert page.gpu_temp_max_label.text == "Max observed: 66.0C"
    assert page.gpu_fan_max_label.text == "Max observed: 1500 RPM"

    page.cpu_load_history = [1]
    page.cpu_temp_history = [1]
    page.cpu_fan_history = [1]
    page.gpu_load_history = [1]
    page.gpu_temp_history = [1]
    page.gpu_fan_history = [1]
    page.ram_usage_history = [1]
    page.disk_usage_history = [1]
    page.latest_stats = {"cpu": 50}
    page.last_history_timestamp = "last"
    refresh_calls = []
    page.update_cpu_graphs = lambda: refresh_calls.append("cpu")
    page.update_gpu_graphs = lambda: refresh_calls.append("gpu")
    page.update_ram_disk_graphs = lambda: refresh_calls.append("ramdisk")

    page.clear_history_cache()

    assert page.cpu_load_history == []
    assert page.gpu_fan_history == []
    assert page.latest_stats == {}
    assert page.last_history_timestamp is None
    assert page.cpu_temp_max_label.text == "Max observed: Unavailable"
    assert page.gpu_fan_max_label.text == "Max observed: Unavailable"
    assert refresh_calls == ["cpu", "gpu", "ramdisk"]


def test_reference_line_helpers_and_hover_tooltips(monkeypatch):
    monkeypatch.setattr(monitoring_mod, "hover_tip_allowed", lambda _plot: True)
    page = make_page()
    page.monitoring_service = DummyMonitoringService()

    assert page.reference_unit_for_key("cpu_temp") == "C"
    assert page.reference_unit_for_key("cpu_fan") == "RPM"
    assert page.reference_unit_for_key("disk") == "%"
    assert page.format_reference_line_value(None, "%") == "Unavailable"
    assert page.format_reference_line_value(1200, "RPM") == "1200 RPM"
    assert page.format_reference_line_value(42.5, "%") == "42.5%"
    assert page.format_reference_line_value(71.2, "C") == "71.2C"

    hidden = []
    shown = []
    monkeypatch.setattr(monitoring_mod.QToolTip, "hideText", lambda: hidden.append("hide"))
    monkeypatch.setattr(
        monitoring_mod.QToolTip,
        "showText",
        lambda pos, text, plot: shown.append((pos, text, plot)),
    )
    monkeypatch.setattr(monitoring_mod.QCursor, "pos", lambda: "cursor-pos")

    plot = DummyHoverPlot(contains=False)
    page.reference_line_meta = {plot: {"avg": 50.0, "peak": 70.0, "unit": "%"}}
    page.last_reference_hover = ("old", "Peak")

    page.on_reference_line_hover(plot, object())
    assert page.last_reference_hover is None
    assert hidden == ["hide"]

    no_view_plot = DummyHoverPlot(contains=True, view_box=None)
    page.reference_line_meta = {no_view_plot: {"avg": 50.0, "peak": 70.0, "unit": "%"}}
    page.on_reference_line_hover(no_view_plot, object())

    far_plot = DummyHoverPlot(contains=True, view_box=DummyHoverViewBox(y_value=5, y_range=(0, 100)))
    page.reference_line_meta = {far_plot: {"avg": 50.0, "peak": 70.0, "unit": "%"}}
    page.on_reference_line_hover(far_plot, object())
    assert hidden[-1] == "hide"

    near_plot = DummyHoverPlot(contains=True, view_box=DummyHoverViewBox(y_value=49.5, y_range=(0, 100)))
    page.reference_line_meta = {near_plot: {"avg": 50.0, "peak": 70.0, "unit": "%"}}
    page.last_reference_hover = None
    page.on_reference_line_hover(near_plot, object())
    assert shown[-1][1] == "Average: 50.0%"
    previous_count = len(shown)
    page.on_reference_line_hover(near_plot, object())
    assert len(shown) == previous_count


def test_on_temp_changed_refreshes_labels_graphs_and_ui():
    page = make_page()
    calls = []
    page.update_temperature_labels = lambda: calls.append("labels")
    page.current_detail_shown = lambda: "cpu"
    page.update_cpu_graphs = lambda: calls.append("cpu")
    page.update_gpu_graphs = lambda: calls.append("gpu")
    page.latest_stats = {"cpu": 1}
    page.update_ui = lambda stats: calls.append(("ui", stats))

    page.on_temp_changed("F")

    assert calls[0] == "labels"
    assert "cpu" in calls
    assert ("ui", {"cpu": 1}) in calls


