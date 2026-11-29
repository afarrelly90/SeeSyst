from PySide6.QtCore import Qt
from PySide6.QtWidgets import QMessageBox

from app.pages.cleanup_page import CleanupPage


class DummyTrayIcon:
    def __init__(self, visible=True):
        self.visible = visible
        self.messages = []

    def isVisible(self):
        return self.visible

    def showMessage(self, title, message, icon, timeout):
        self.messages.append((title, message, icon, timeout))


class DummyWindow:
    def __init__(self, visible, minimized, tray_icon=None):
        self._visible = visible
        self._minimized = minimized
        self.tray_icon = tray_icon

    def isVisible(self):
        return self._visible

    def windowState(self):
        if self._minimized:
            return Qt.WindowState.WindowMinimized
        return Qt.WindowState.WindowNoState


class DummyResultsTable:
    def __init__(self, window):
        self._window = window

    def window(self):
        return self._window


class BrokenResultsTable:
    def window(self):
        raise RuntimeError("no window")


class DummyUi:
    def __init__(self, window):
        self.resultsTable = DummyResultsTable(window)


def make_page(window):
    page = CleanupPage.__new__(CleanupPage)
    page.ui = DummyUi(window)
    return page


def test_notify_cleanup_completed_uses_tray_when_window_hidden(monkeypatch):
    tray_icon = DummyTrayIcon(visible=True)
    window = DummyWindow(visible=False, minimized=False, tray_icon=tray_icon)
    page = make_page(window)

    def should_not_be_called(*args, **kwargs):
        raise AssertionError("QMessageBox.information should not be called when app is hidden and tray is available")

    monkeypatch.setattr(QMessageBox, "information", should_not_be_called)

    page.notify_cleanup_completed(removed=3, size_deleted=2048)

    assert len(tray_icon.messages) == 1
    title, message, _icon, timeout = tray_icon.messages[0]
    assert title == "Cleanup Complete"
    assert "Items cleaned: 3" in message
    assert "Space freed: 2.00 KB" in message
    assert timeout == 5000


def test_notify_cleanup_completed_uses_message_box_when_window_visible(monkeypatch):
    tray_icon = DummyTrayIcon(visible=True)
    window = DummyWindow(visible=True, minimized=False, tray_icon=tray_icon)
    page = make_page(window)

    captured = {}

    def fake_information(parent, title, message):
        captured["parent"] = parent
        captured["title"] = title
        captured["message"] = message

    monkeypatch.setattr(QMessageBox, "information", fake_information)

    page.notify_cleanup_completed(removed=1, size_deleted=1024)

    assert captured["parent"] is window
    assert captured["title"] == "Cleanup Complete"
    assert "Items cleaned: 1" in captured["message"]
    assert "Space freed: 1.00 KB" in captured["message"]
    assert tray_icon.messages == []


def test_notify_cleanup_completed_falls_back_when_window_lookup_fails(monkeypatch):
    page = CleanupPage.__new__(CleanupPage)
    page.ui = type("Ui", (), {"resultsTable": BrokenResultsTable()})()

    captured = {}
    monkeypatch.setattr(QMessageBox, "information", lambda parent, title, message: captured.update({"parent": parent, "title": title, "message": message}))

    page.notify_cleanup_completed(removed=2, size_deleted=2048)

    assert captured["parent"] is None
    assert captured["title"] == "Cleanup Complete"


def test_notify_cleanup_completed_uses_dialog_if_tray_unavailable(monkeypatch):
    tray_icon = DummyTrayIcon(visible=False)
    window = DummyWindow(visible=False, minimized=True, tray_icon=tray_icon)
    page = make_page(window)

    captured = {}
    monkeypatch.setattr(QMessageBox, "information", lambda parent, title, message: captured.update({"parent": parent, "title": title, "message": message}))

    page.notify_cleanup_completed(removed=4, size_deleted=4096)

    assert captured["parent"] is window
    assert "Items cleaned: 4" in captured["message"]
    assert tray_icon.messages == []


def test_notify_cleanup_completed_mentions_failed_files(monkeypatch):
    tray_icon = DummyTrayIcon(visible=True)
    window = DummyWindow(visible=False, minimized=False, tray_icon=tray_icon)
    page = make_page(window)

    monkeypatch.setattr(QMessageBox, "information", lambda *args, **kwargs: None)

    page.notify_cleanup_completed(
        removed=2,
        size_deleted=2048,
        failed_entries=[
            {"path": r"C:\Temp\locked-a.tmp"},
            {"path": r"C:\Temp\locked-b.tmp"},
        ],
    )

    assert len(tray_icon.messages) == 1
    _title, message, _icon, _timeout = tray_icon.messages[0]
    assert "Some files could not be deleted" in message
    assert "Files skipped: 2" in message
