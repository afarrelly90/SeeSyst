from PySide6.QtCore import Qt
from PySide6.QtWidgets import QSystemTrayIcon

import app.main_window as main_window_mod
from app.main_window import MainWindow


class DummyTrayIcon:
    def __init__(self):
        self.tooltip = None
        self.messages = []
        self.hidden = False
        self.visible = True

    def setToolTip(self, text):
        self.tooltip = text

    def showMessage(self, title, message, *_args):
        self.messages.append((title, message))

    def isVisible(self):
        return self.visible

    def hide(self):
        self.hidden = True


class DummyMonitoringService:
    def __init__(self, unit):
        self.unit = unit

    def get_temp_unit_label(self, degree_symbol=False):
        return self.unit

    def convert_temperature(self, value): # simple conversion for testing purposes
        if value is None:
            return None
        if self.unit == "F":
            return (value * 9 / 5) + 32
        return value

    def format_temperature(self, value, degree_symbol=True):
        if value is None:
            return "Unavailable"
        suffix = self.unit if not degree_symbol else f"{self.unit}"
        converted = self.convert_temperature(value)
        return f"{converted:.1f}{suffix}"


def make_window_for_tooltip(unit="C", is_production=True):
    window = MainWindow.__new__(MainWindow)
    window.is_production = is_production
    window.monitoring_service = DummyMonitoringService(unit)
    window.tray_icon = DummyTrayIcon()
    return window


def test_update_tray_tooltip_uses_celsius():
    window = make_window_for_tooltip(unit="C")

    window.update_tray_tooltip({"cpu": 40, "cpu_temp": 50.0, "gpu": 30, "gpu_temp": 60.0, "ram": 45})

    assert "CPU Temp 50.0C" in window.tray_icon.tooltip
    assert "GPU Temp 60.0C" in window.tray_icon.tooltip


def  test_update_tray_tooltip_uses_fahrenheit():
    window = make_window_for_tooltip(unit="F")
    window.update_tray_tooltip({"cpu": 40, "cpu_temp": 50.0, "gpu": 30, "gpu_temp": 60.0, "ram": 45})
    assert "CPU Temp 122.0F" in window.tray_icon.tooltip
    assert "GPU Temp 140.0F" in window.tray_icon.tooltip


def test_update_tray_tooltip_ignores_none_values():
    window = make_window_for_tooltip(unit="C")

    window.update_tray_tooltip({"cpu": None, "cpu_temp": None, "gpu": 22, "gpu_temp": None, "ram": None})

    assert window.tray_icon.tooltip == "GPU 22%"


def test_update_tray_tooltip_skips_when_not_production():
    window = make_window_for_tooltip(unit="C", is_production=False)

    window.update_tray_tooltip({"cpu": 10, "cpu_temp": 20, "gpu": 30, "gpu_temp": 40, "ram": 50})

    assert window.tray_icon.tooltip is None


class DummyStatusBar:
    def __init__(self):
        self.messages = []

    def showMessage(self, text, timeout):
        self.messages.append((text, timeout))


class DummyAlertService:
    def __init__(self, events=None):
        self._events = events or []

    def process_stats(self, _stats):
        return list(self._events)

    def create_notification_message(self, _event, _formatter):
        return "Alert", "Details"


class DummyCloseEvent:
    def __init__(self):
        self.accepted = False
        self.ignored = False

    def accept(self):
        self.accepted = True

    def ignore(self):
        self.ignored = True


class DummySignal:
    def __init__(self):
        self.callbacks = []

    def connect(self, callback):
        self.callbacks.append(callback)


class FakeAction:
    def __init__(self, text, _parent):
        self.text = text
        self.triggered = DummySignal()


class FakeMenu:
    def __init__(self):
        self.actions = []

    def addAction(self, action):
        self.actions.append(action)


class FakeTray:
    def __init__(self, _parent=None):
        self.icon = None
        self.context_menu = None
        self.activated = DummySignal()
        self.show_called = False

    def setIcon(self, icon):
        self.icon = icon

    def setContextMenu(self, menu):
        self.context_menu = menu

    def show(self):
        self.show_called = True

    @staticmethod
    def isSystemTrayAvailable():
        return True


def test_show_alert_notification_uses_tray_when_visible():
    window = MainWindow.__new__(MainWindow)
    window.alert_service = DummyAlertService()
    window.monitoring_service = DummyMonitoringService("C")
    window.notification_tray_icon = DummyTrayIcon()
    status = DummyStatusBar()
    window.statusBar = lambda: status

    window.show_alert_notification({"key": "cpu_temp"})

    assert window.notification_tray_icon.messages == [("Alert", "Details")]
    assert status.messages == []


def test_show_alert_notification_falls_back_to_status_bar():
    window = MainWindow.__new__(MainWindow)
    window.alert_service = DummyAlertService()
    window.monitoring_service = DummyMonitoringService("C")
    tray = DummyTrayIcon()
    tray.visible = False
    window.notification_tray_icon = tray
    status = DummyStatusBar()
    window.statusBar = lambda: status

    window.show_alert_notification({"key": "cpu_temp"})

    assert tray.messages == []
    assert status.messages and "Alert: Details" in status.messages[0][0]


def test_handle_sustained_alerts_forwards_each_event():
    window = MainWindow.__new__(MainWindow)
    events = [{"key": "cpu_temp"}, {"key": "ram"}]
    window.alert_service = DummyAlertService(events=events)
    seen = []
    window.show_alert_notification = lambda event: seen.append(event)

    window.handle_sustained_alerts({"cpu": 50})

    assert seen == events


def test_tray_icon_activated_restores_only_on_double_click():
    window = MainWindow.__new__(MainWindow)
    calls = []
    window.show_normal = lambda: calls.append("show")

    window.tray_icon_activated(QSystemTrayIcon.ActivationReason.Trigger)
    window.tray_icon_activated(QSystemTrayIcon.ActivationReason.DoubleClick)

    assert calls == ["show"]


def test_show_normal_calls_window_restore_methods():
    window = MainWindow.__new__(MainWindow)
    calls = []
    window.show = lambda: calls.append("show")
    window.setWindowState = lambda state: calls.append(state)
    window.activateWindow = lambda: calls.append("activate")

    window.show_normal()

    assert calls[0] == "show"
    assert calls[1] == Qt.WindowState.WindowNoState
    assert calls[2] == "activate"


def test_close_event_accepts_when_not_production_or_force_close():
    window = MainWindow.__new__(MainWindow)
    window.is_production = False
    window.force_close = False
    event = DummyCloseEvent()

    window.closeEvent(event)
    assert event.accepted is True

    window2 = MainWindow.__new__(MainWindow)
    window2.is_production = True
    window2.force_close = True
    window2.first_minimize = True
    window2.tray_icon = DummyTrayIcon()
    event2 = DummyCloseEvent()

    window2.closeEvent(event2)
    assert event2.accepted is True


def test_close_event_minimizes_to_tray_when_available(monkeypatch):
    window = MainWindow.__new__(MainWindow)
    window.is_production = True
    window.force_close = False
    window.first_minimize = True
    window.tray_icon = DummyTrayIcon()
    hide_calls = []
    window.hide = lambda: hide_calls.append(True)
    monkeypatch.setattr(main_window_mod.QSystemTrayIcon, "isSystemTrayAvailable", lambda: True)
    event = DummyCloseEvent()

    window.closeEvent(event)

    assert event.ignored is True
    assert hide_calls == [True]
    assert window.first_minimize is False
    assert window.tray_icon.messages


def test_quit_application_sets_force_close_and_hides_tray(monkeypatch):
    window = MainWindow.__new__(MainWindow)
    window.is_production = True
    window.force_close = False
    window.tray_icon = DummyTrayIcon()
    quit_calls = []
    monkeypatch.setattr(main_window_mod.QApplication, "quit", lambda: quit_calls.append(True))

    window.quit_application()

    assert window.force_close is True
    assert window.tray_icon.hidden is True
    assert quit_calls == [True]


def test_setup_system_tray_wires_actions_and_shows_icon(monkeypatch):
    window = MainWindow.__new__(MainWindow)

    monkeypatch.setattr(main_window_mod, "QSystemTrayIcon", FakeTray)
    monkeypatch.setattr(main_window_mod, "QMenu", FakeMenu)
    monkeypatch.setattr(main_window_mod, "QAction", FakeAction)
    monkeypatch.setattr(main_window_mod, "QIcon", lambda path: f"ICON:{path}")

    window.setup_system_tray("C:/icons/app.png")

    assert isinstance(window.tray_icon, FakeTray)
    assert window.notification_tray_icon is window.tray_icon
    assert window.tray_icon.icon == "ICON:C:/icons/app.png"
    assert isinstance(window.tray_icon.context_menu, FakeMenu)
    assert len(window.tray_icon.context_menu.actions) == 2
    assert window.tray_icon.show_called is True
    assert window.first_minimize is True


def test_setup_notification_tray_builds_icon_and_shows(monkeypatch):
    window = MainWindow.__new__(MainWindow)
    monkeypatch.setattr(main_window_mod, "QSystemTrayIcon", FakeTray)
    monkeypatch.setattr(main_window_mod, "QIcon", lambda path: f"ICON:{path}")

    window.setup_notification_tray("C:/icons/notify.png")

    assert isinstance(window.notification_tray_icon, FakeTray)
    assert window.notification_tray_icon.icon == "ICON:C:/icons/notify.png"
    assert window.notification_tray_icon.show_called is True


def test_change_event_minimize_to_tray_branch(monkeypatch):
    window = MainWindow.__new__(MainWindow)
    window.is_production = True
    window.first_minimize = True
    window.tray_icon = DummyTrayIcon()
    window.windowState = lambda: Qt.WindowState.WindowMinimized
    hidden = []
    window.hide = lambda: hidden.append(True)
    monkeypatch.setattr(main_window_mod.QSystemTrayIcon, "isSystemTrayAvailable", lambda: True)

    class Event:
        class Type:
            WindowStateChange = "change"

        def __init__(self):
            self.ignored = False

        def type(self):
            return self.Type.WindowStateChange

        def ignore(self):
            self.ignored = True

    event = Event()
    window.changeEvent(event)

    assert event.ignored is True
    assert hidden == [True]
    assert window.first_minimize is False
    assert window.tray_icon.messages


def test_show_page_sets_current_widget_and_checks_button():
    class DummyStack:
        def __init__(self):
            self.current = None

        def setCurrentWidget(self, widget):
            self.current = widget

    class DummyButton:
        def __init__(self):
            self.checked = False

        def setChecked(self, value):
            self.checked = value

    window = MainWindow.__new__(MainWindow)
    window.ui = type("Ui", (), {})()
    window.ui.stacked_widget = DummyStack()
    btn = DummyButton()
    page = object()

    window.show_page(page, btn)

    assert window.ui.stacked_widget.current is page
    assert btn.checked is True
