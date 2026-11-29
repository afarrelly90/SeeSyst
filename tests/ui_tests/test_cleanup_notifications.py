from types import SimpleNamespace

import pytest
from PySide6.QtWidgets import QMessageBox

from app.pages.cleanup_page import CleanupPage


class Tray:
    def __init__(self):
        self.messages = []
    def isVisible(self):
        return True
    def showMessage(self, *_args):
        pytest.fail("Background cleanup must not display a tray balloon")


class Status:
    def __init__(self):
        self.messages = []
    def showMessage(self, message, timeout):
        self.messages.append(message)


class Label:
    def setText(self, text):
        self.text = text


@pytest.mark.parametrize("visible,minimized,has_tray", [(True, False, True), (False, False, True),
                                                       (True, True, True), (False, True, False)])
def test_cleanup_completion_is_inline_in_every_window_state(monkeypatch, visible, minimized, has_tray):
    status = Status()
    tray = Tray() if has_tray else None
    window = SimpleNamespace(isVisible=lambda: visible, isMinimized=lambda: minimized,
                             tray_icon=tray, statusBar=lambda: status)
    page = CleanupPage.__new__(CleanupPage)
    page.ui = SimpleNamespace(resultsTable=SimpleNamespace(window=lambda: window), status_text=Label())
    monkeypatch.setattr(QMessageBox, "information", lambda *_args: pytest.fail("Background completion must not open a dialog"))
    page.notify_cleanup_completed(3, 2048)
    assert "Items cleaned: 3" in page.last_cleanup_message
    assert "Space freed: 2.00 KB" in status.messages[0]
    assert "Cleaned 3 files" in page.ui.status_text.text


def test_cleanup_completion_with_no_window_never_opens_a_fallback_dialog(monkeypatch):
    page = CleanupPage.__new__(CleanupPage)
    def broken_window():
        raise RuntimeError("window unavailable")
    page.ui = SimpleNamespace(resultsTable=SimpleNamespace(window=broken_window), status_text=Label())
    monkeypatch.setattr(QMessageBox, "information", lambda *_args: pytest.fail("No fallback popups allowed"))
    page.notify_cleanup_completed(2, 2048, failed_entries=[{"path": "locked.tmp"}])
    assert "Files skipped: 1" in page.last_cleanup_message
    assert "1 files skipped" in page.ui.status_text.text
