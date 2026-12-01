import pytest
from PySide6.QtCore import QObject, Qt, Signal

import app.main_window as main_window_mod

pytestmark = pytest.mark.usefixtures("qapp")


class DummyMonitoringService(QObject):
    stats_updated = Signal(dict)
    temp_unit_changed = Signal(str)

    def __init__(self, *args, **kwargs):
        super().__init__()
        self.resume_calls = 0
        self.pause_calls = 0
        self.paused = True

    def set_temperature_unit(self, unit):
        self.temp_unit_changed.emit(unit)

    def get_temp_unit_label(self, degree_symbol=False):
        return "\u00b0C" if degree_symbol else "C"

    def convert_temperature(self, value):
        return value

    def format_temperature(self, value, degree_symbol=True):
        if value is None:
            return "Unavailable"
        suffix = "\u00b0C" if degree_symbol else "C"
        return f"{value:.1f}{suffix}"

    def resume_monitoring(self):
        self.resume_calls += 1
        self.paused = False

    def pause_monitoring(self):
        self.pause_calls += 1
        self.paused = True

    def toggle_monitoring(self):
        if self.paused:
            self.resume_monitoring()
        else:
            self.pause_monitoring()

    def is_paused(self):
        return self.paused


class DummyAlertService:
    def process_stats(self, _stats):
        return []

    def create_notification_message(self, _event, _temp_formatter):
        return "Alert", "Details"


class DummyPage:
    def __init__(self, *_args, **_kwargs):
        pass


class DummySettingsPage(DummyPage):
    pass


def patch_main_window_dependencies(monkeypatch):
    monkeypatch.setattr(main_window_mod, "MonitoringService", DummyMonitoringService)
    monkeypatch.setattr(main_window_mod, "AlertService", DummyAlertService)
    monkeypatch.setattr(main_window_mod, "DashPage", DummyPage)
    monkeypatch.setattr(main_window_mod, "StatsPage", DummyPage)
    monkeypatch.setattr(main_window_mod, "CleanupPage", DummyPage)
    monkeypatch.setattr(main_window_mod, "AnalysisPage", DummyPage)
    monkeypatch.setattr(main_window_mod, "HistoryPage", DummyPage)
    monkeypatch.setattr(main_window_mod, "SettingsPage", DummySettingsPage)
    monkeypatch.setattr(main_window_mod, "debug_list_sensors", lambda: None)
    monkeypatch.setattr(main_window_mod.QSystemTrayIcon, "isSystemTrayAvailable", lambda: False)
    monkeypatch.setattr(main_window_mod.MainWindow, "request_telemetry_consent", lambda self: False)


def test_startup_with_consent_resumes_monitoring(monkeypatch):
    patch_main_window_dependencies(monkeypatch)
    monkeypatch.setattr(main_window_mod.MainWindow, "telemetry_consent_granted", lambda self: True)

    window = main_window_mod.MainWindow()

    assert window.monitoring_service.resume_calls == 1
    assert window.monitoring_service.is_paused() is False


def test_navigation_buttons_switch_pages(qtbot, monkeypatch):
    patch_main_window_dependencies(monkeypatch)
    window = main_window_mod.MainWindow()
    qtbot.addWidget(window)

    qtbot.mouseClick(window.ui.monitoring_button, Qt.MouseButton.LeftButton)
    assert window.ui.stacked_widget.currentWidget() == window.ui.monitoring_page

    qtbot.mouseClick(window.ui.cleanup_button, Qt.MouseButton.LeftButton)
    assert window.ui.stacked_widget.currentWidget() == window.ui.cleanup_page

    qtbot.mouseClick(window.ui.settings_button, Qt.MouseButton.LeftButton)
    assert window.ui.stacked_widget.currentWidget() == window.ui.settings_page



def test_sidebar_button_starts_toggle_animation(qtbot, monkeypatch):
    patch_main_window_dependencies(monkeypatch)
    window = main_window_mod.MainWindow()
    qtbot.addWidget(window)

    starting_width = window.ui.sidebar.width()
    expected_width = 50 if starting_width > 50 else 250

    qtbot.mouseClick(window.ui.sidebar_button, Qt.MouseButton.LeftButton)

    assert hasattr(window, "sidebar_animation")
    assert window.sidebar_animation.endValue().width() == expected_width


def test_upgrade_page_is_created_once_and_busy_jobs_defer_restart(qtbot, monkeypatch):
    from PySide6.QtWidgets import QWidget
    from app.pages import bottlenecks_page as upgrades
    patch_main_window_dependencies(monkeypatch)
    class Page(QWidget):
        back_requested = Signal()
        busy = False
        def __init__(self, _analysis, _monitoring, parent):
            super().__init__(parent)
    monkeypatch.setattr(upgrades, "BottlenecksPage", Page)
    window = main_window_mod.MainWindow()
    qtbot.addWidget(window)
    assert window.bottlenecks_page is None
    navigation = window.ui.bottlenecks_button
    assert not navigation.icon().isNull()
    assert window.ui.verticalLayout.indexOf(navigation) == window.ui.verticalLayout.indexOf(window.ui.analysis_button) + 1
    assert window.ui.verticalLayout.indexOf(navigation) < window.ui.verticalLayout.indexOf(window.ui.history_button)
    window.analysis_page.series_loading = False
    window.analysis_page.refresh = lambda: None
    navigation.click()
    created = window.bottlenecks_page
    assert window.ui.stacked_widget.currentWidget() is created
    assert navigation.isChecked()
    assert not window.ui.analysis_button.isChecked()
    window.open_bottlenecks()
    assert window.bottlenecks_page is created
    created.busy = True
    assert not window.update_restart_is_safe()
    created.busy = False
    assert window.update_restart_is_safe()
    created.back_requested.emit()
    assert window.ui.stacked_widget.currentWidget() is window.ui.analysis_page
    assert window.ui.analysis_button.isChecked()
    assert not navigation.isChecked()
