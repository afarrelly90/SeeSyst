from datetime import datetime, timedelta

import app.pages.dash_page as dash_mod
from app.pages.dash_page import DashPage


def make_page():
    page = DashPage.__new__(DashPage)
    page.ui = type("Ui", (), {})()
    page.monitoring_service = type("Monitoring", (), {})()
    page.alert_service = type("Alerts", (), {"rules": []})()
    page.dashboard_service = type("Dashboard", (), {"time_window_minutes": 60})()
    page.time_window_dropdowns = []
    return page


class DummyWindow:
    def __init__(self, visible=True, state=0):
        self._visible = visible
        self._state = state

    def isVisible(self):
        return self._visible

    def windowState(self):
        return self._state


class DummyStackedWidget:
    def __init__(self, current=None, window=None):
        self._current = current
        self._window = window

    def currentWidget(self):
        return self._current

    def window(self):
        return self._window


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
        self.calls = []
        self.visible = None

    def setData(self, *args):
        self.calls.append(args)

    def setVisible(self, value):
        self.visible = value


class DummyViewBox:
    def __init__(self):
        self.limits = []

    def setLimits(self, **kwargs):
        self.limits.append(kwargs)


class DummyPlot:
    def __init__(self):
        self.view_box = DummyViewBox()
        self.ranges = []

    def getViewBox(self):
        return self.view_box

    def setXRange(self, start, end, padding=0):
        self.ranges.append((start, end, padding))


class DummyLabel:
    def __init__(self):
        self.text = ""

    def setText(self, value):
        self.text = value


class DummyListWidget:
    def __init__(self):
        self.items = []
        self.cleared = 0

    def clear(self):
        self.items.clear()
        self.cleared += 1

    def addItem(self, item):
        self.items.append(item)


class DummyListItem:
    def __init__(self, text):
        self.text = text
        self.foreground = None

    def setForeground(self, color):
        self.foreground = color


def test_is_dashboard_visible_checks_page_window_and_minimized_state():
    page = make_page()
    page.ui.dash_page = object()
    other_page = object()

    page.ui.stacked_widget = DummyStackedWidget(current=other_page, window=DummyWindow())
    assert page.is_dashboard_visible() is False

    page.ui.stacked_widget = DummyStackedWidget(current=page.ui.dash_page, window=None)
    assert page.is_dashboard_visible() is False

    page.ui.stacked_widget = DummyStackedWidget(
        current=page.ui.dash_page,
        window=DummyWindow(visible=False),
    )
    assert page.is_dashboard_visible() is False

    minimized = dash_mod.Qt.WindowState.WindowMinimized
    page.ui.stacked_widget = DummyStackedWidget(
        current=page.ui.dash_page,
        window=DummyWindow(visible=True, state=minimized),
    )
    assert page.is_dashboard_visible() is False

    page.ui.stacked_widget = DummyStackedWidget(
        current=page.ui.dash_page,
        window=DummyWindow(visible=True, state=dash_mod.Qt.WindowState.WindowNoState),
    )
    assert page.is_dashboard_visible() is True


def test_on_window_changed_skips_none_and_same_value_then_syncs_peers():
    page = make_page()
    page.dashboard_service.time_window_minutes = 60
    page.dashboard_service.set_time_window = lambda minutes: setattr(
        page.dashboard_service, "time_window_minutes", minutes
    )
    refresh_calls = []
    page.refresh_dashboard = lambda: refresh_calls.append("refresh")

    source = DummyDropdown([None, 120], index=0)
    peer = DummyDropdown([60, 120], index=0)
    page.time_window_dropdowns = [source, peer]

    page.on_window_changed(source, 0)
    assert refresh_calls == []

    same = DummyDropdown([60], index=0)
    page.time_window_dropdowns = [same]
    page.on_window_changed(same, 0)
    assert refresh_calls == []

    page.time_window_dropdowns = [source, peer]
    page.on_window_changed(source, 1)

    assert page.dashboard_service.time_window_minutes == 120
    assert peer.index == 1
    assert peer.blocked == [True, False]
    assert refresh_calls == ["refresh"]


def test_update_live_stats_refreshes_only_when_dashboard_visible():
    page = make_page()
    calls = []
    page.dashboard_service.update_live_stats = lambda stats: calls.append(("update", stats))
    page.refresh_dashboard = lambda: calls.append(("refresh", None))

    page.is_dashboard_visible = lambda: False
    page.update_live_stats({"cpu": 20})
    assert calls == [("update", {"cpu": 20})]

    page.is_dashboard_visible = lambda: True
    page.update_live_stats({"cpu": 30})
    assert calls[-2:] == [("update", {"cpu": 30}), ("refresh", None)]


def test_update_plots_sets_curve_data_and_plot_window(monkeypatch):
    page = make_page()
    page.cpu_curve = DummyCurve()
    page.gpu_curve = DummyCurve()
    page.ram_curve = DummyCurve()
    page.disk_curve = DummyCurve()
    page.resources_plot = DummyPlot()
    page.dashboard_service.time_window_minutes = 60
    page.dashboard_service.get_plot_data = lambda: {
        "cpu": ([100.0, 140.0], [20, 30]),
        "gpu": ([], []),
        "ram": ([110.0], [50]),
        "disk": ([120.0, 170.0], [70, 80]),
    }
    fixed_now = datetime(2026, 4, 24, 1, 0, 0)
    monkeypatch.setattr(
        dash_mod,
        "datetime",
        type("FixedDateTime", (), {"now": staticmethod(lambda: fixed_now)}),
    )

    page.update_plots()

    assert page.cpu_curve.calls[-1] == ([100.0, 140.0], [20, 30])
    assert page.gpu_curve.calls[-1] == ([], [])
    expected_min = (fixed_now - timedelta(minutes=60)).timestamp()
    expected_max = fixed_now.timestamp()
    assert page.resources_plot.view_box.limits[-1]["xMin"] == expected_min
    assert page.resources_plot.view_box.limits[-1]["xMax"] == expected_max
    assert page.resources_plot.ranges[-1] == (expected_min, expected_max, 0.02)


def test_get_active_alerts_sorts_critical_before_warning_and_skips_invalid_values():
    page = make_page()
    page.alert_service.rules = [
        {"key": "cpu", "label": "CPU", "threshold": 80, "unit": "%"},
        {"key": "gpu_temp", "label": "GPU Temp", "threshold": 70, "unit": "C"},
        {"key": "ram", "label": "RAM", "threshold": 90, "unit": "%"},
    ]
    page.monitoring_service.format_temperature = lambda value: f"{value}C"

    active = page.get_active_alerts({"cpu": 82, "gpu_temp": 77, "ram": "n/a"})

    assert [item["severity"] for item in active] == ["critical", "warning"]
    assert active[0]["text"].startswith("GPU Temp:")
    assert active[1]["text"].startswith("CPU:")


def test_create_alerts_list_handles_empty_and_severity_colors(monkeypatch):
    page = make_page()
    page.ui.dashboard_alerts_list = DummyListWidget()
    monkeypatch.setattr(dash_mod, "QListWidgetItem", DummyListItem)

    page.create_alerts_list([])
    assert len(page.ui.dashboard_alerts_list.items) == 1
    assert page.ui.dashboard_alerts_list.items[0].text == "No active alerts"

    page.create_alerts_list(
        [
            {"severity": "critical", "text": "CPU alert"},
            {"severity": "warning", "text": "GPU alert"},
        ]
    )

    assert [item.text for item in page.ui.dashboard_alerts_list.items] == [
        "CPU alert",
        "GPU alert",
    ]


def test_update_hardware_profile_formats_values_and_fallbacks():
    page = make_page()
    page.dashboard_service.latest_stats = {
        "cpu_name": "Ryzen",
        "gpu_name": None,
        "ram": 51.25,
        "disk": None,
        "motherboard_name": "B650",
    }
    page.ui.cpu_profile_value = DummyLabel()
    page.ui.gpu_profile_value = DummyLabel()
    page.ui.ram_profile_value = DummyLabel()
    page.ui.disk_profile_value = DummyLabel()
    page.ui.motherboard_value = DummyLabel()

    page.update_hardware_profile()

    assert page.ui.cpu_profile_value.text == "Ryzen"
    assert page.ui.gpu_profile_value.text == "Unavailable"
    assert page.ui.ram_profile_value.text == "51.2% usage"
    assert page.ui.disk_profile_value.text == "Unavailable"
    assert page.ui.motherboard_value.text == "B650"


def test_update_greeting_and_on_data_cleared_delegate_expected_actions():
    page = make_page()
    page.ui.greeting_label = DummyLabel()
    page.is_dashboard_visible = lambda: False

    page.update_greeting()
    assert page.ui.greeting_label.text == ""

    page.is_dashboard_visible = lambda: True
    dash_mod.get_greeting_message = lambda: "Good afternoon"
    page.update_greeting()
    assert page.ui.greeting_label.text == "Good afternoon"

    calls = []
    page.dashboard_service.clear_history = lambda: calls.append("cleared")
    page.refresh_dashboard = lambda: calls.append("refreshed")
    page.on_data_cleared()
    assert calls == ["cleared", "refreshed"]


def test_breakdown_state_maps_service_sentences_to_badges():
    assert dash_mod.breakdown_state("CPU: Stable usage with no critical alerts.")[:2] == ("OK", "good")
    assert dash_mod.breakdown_state("GPU: Elevated usage at 85.0% with manageable temperatures.")[:2] == ("Watch", "warning")
    assert dash_mod.breakdown_state("Disk: Critically full at 95.0% - cleanup recommended immediately.")[:2] == ("Alert", "critical")
    assert dash_mod.breakdown_state("RAM: No telemetry available right now.") == ("No data", "quiet", "No reading yet.")


def test_trend_line_joins_averages_and_skips_missing_values():
    text = "Average CPU: 22.1%\nAverage RAM: Unavailable\nAverage Disk: 71.0%\nDisk usage stayed mostly stable in this window."
    assert dash_mod.trend_line(text) == (
        "Averages in this window: CPU: 22.1%, Disk: 71.0%. Disk usage stayed mostly stable in this window."
    )


def test_tile_tone_uses_usage_and_temperature_limits():
    assert dash_mod.tile_tone("cpu", {}) == "quiet"
    assert dash_mod.tile_tone("cpu", {"cpu": 40, "cpu_temp": 60}) == "accent"
    assert dash_mod.tile_tone("cpu", {"cpu": 40, "cpu_temp": 85}) == "warning"
    assert dash_mod.tile_tone("gpu", {"gpu": 96}) == "critical"
    assert dash_mod.tile_tone("disk", {"disk": 82}) == "warning"
