import pytest
from PySide6.QtCore import QEvent, QObject
from PySide6.QtWidgets import QApplication, QLabel, QMainWindow, QWidget, QMessageBox

from app.pages.analysis_widgets import AnalysisOverview
from app.pages.settings_page import SettingsPage
from app.services.utilities import hover_tip_allowed


class WindowShows(QObject):
    """Record transient windows too; inspecting topLevelWidgets later misses flashes."""
    def __init__(self):
        super().__init__()
        self.windows = []

    def eventFilter(self, target, event):
        if event.type() == QEvent.Type.Show and isinstance(target, QWidget) and target.isWindow():
            self.windows.append((type(target).__name__, target.objectName()))
        return False


@pytest.mark.parametrize("state", ["visible", "hidden", "minimized"])
def test_rebuilding_findings_never_shows_a_native_window(qtbot, state):
    window = QMainWindow()
    overview = AnalysisOverview(window)
    window.setCentralWidget(overview)
    qtbot.addWidget(window)
    if state == "visible":
        window.show()
    elif state == "minimized":
        window.showMinimized()
    QApplication.processEvents()
    recorder = WindowShows()
    QApplication.instance().installEventFilter(recorder)
    try:
        findings = [dict(title="Test", evidence="Evidence", confidence="Limited coverage",
                         action="Inspect readings", severity="info")] * 5
        for _ in range(4):
            overview.update_findings({}, findings)
            QApplication.processEvents()
        assert recorder.windows == []
        assert all(not label.isWindow() for label in overview.findChildren(QLabel))
    finally:
        QApplication.instance().removeEventFilter(recorder)


def test_async_delete_completion_stays_in_existing_settings_window(qtbot, monkeypatch):
    window = QMainWindow()
    qtbot.addWidget(window)
    content = QWidget(window)
    window.setCentralWidget(content)
    page = SettingsPage.__new__(SettingsPage)
    page.ui = type("Ui", (), {"settings_page": content})()
    page.data_status = QLabel(content)
    monkeypatch.setattr(QMessageBox, "information", lambda *_args: pytest.fail("Background completion must not open a dialog"))
    page.on_data_deleted()
    assert "deleted" in page.data_status.text()
    assert "deleted" in window.statusBar().currentMessage()
    assert not window.isVisible()


@pytest.mark.parametrize("visible,minimized,active", [(False, False, False), (True, True, True), (True, False, False)])
def test_chart_tooltips_are_blocked_outside_the_active_app(visible, minimized, active):
    window = type("Window", (), {"isVisible": lambda self: visible, "isMinimized": lambda self: minimized,
                                  "isActiveWindow": lambda self: active})()
    widget = type("Widget", (), {"window": lambda self: window, "isVisible": lambda self: True})()
    assert not hover_tip_allowed(widget)
