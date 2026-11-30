import hashlib
import time
from pathlib import Path
from types import SimpleNamespace

import pytest
from PySide6.QtWidgets import QApplication, QMainWindow

from app.pages.update_panel import UpdatePanel
from app.services import update_service as updates
from tests.ui_tests.test_no_background_popups import WindowShows


def release():
    return updates.Release("1.1.0", "v1.1.0", "Test release notes", "SeeSyst-windows-x64.exe",
                           "https://github.com/afarrelly90/SeeSyst/releases/download/v1.1.0/SeeSyst-windows-x64.exe", 80,
                           hashlib.sha256(b"test").hexdigest())


@pytest.fixture
def panel(qtbot):
    window = QMainWindow()
    widget = UpdatePanel(window, packaged=False)
    window.setCentralWidget(widget)
    qtbot.addWidget(window)
    yield widget, window
    widget.shutdown()


def test_checks_are_inline_even_while_minimized(panel, qtbot, monkeypatch):
    widget, window = panel
    monkeypatch.setattr(updates, "check_latest", lambda **_kwargs: release())
    window.showMinimized()
    QApplication.processEvents()
    recorder = WindowShows()
    QApplication.instance().installEventFilter(recorder)
    try:
        widget.check_now()
        qtbot.waitUntil(lambda: not widget.busy, timeout=5000)
        assert widget.release.version == "1.1.0"
        assert "1.1.0" in widget.status.text()
        assert recorder.windows == []
        assert window.isMinimized()
        assert not widget.download_button.isEnabled()  # Never replace a source interpreter.
    finally:
        QApplication.instance().removeEventFilter(recorder)


def test_automatic_checks_respect_daily_limit_and_checkbox(panel, monkeypatch):
    widget, _window = panel
    widget.packaged = True
    calls = []
    monkeypatch.setattr(widget, "check_now", lambda: calls.append(True))
    widget.settings.setValue(widget.LAST_CHECK_KEY, time.time())
    widget.maybe_check()
    assert calls == []
    widget.settings.setValue(widget.LAST_CHECK_KEY, time.time() - 90000)
    widget.maybe_check()
    assert calls == [True]
    widget.automatic.setChecked(False)
    widget.maybe_check()
    assert calls == [True]


def test_download_never_installs_until_user_requests_restart(panel, qtbot, monkeypatch, tmp_path):
    widget, _window = panel
    widget.packaged = True
    widget.release = release()
    calls = []
    monkeypatch.setattr(updates, "stage_update", lambda *_args: tmp_path)
    monkeypatch.setattr(updates, "launch_installer", lambda directory, **_kwargs: calls.append(directory) or SimpleNamespace(poll=lambda: None))
    widget.download()
    qtbot.waitUntil(lambda: not widget.busy, timeout=5000)
    assert widget.stage == tmp_path
    assert calls == []
    assert widget.install_button.isEnabled()
    widget.install()
    assert calls == [tmp_path]
    (tmp_path / "ready").write_text("ready")
    with qtbot.waitSignal(widget.restart_requested, timeout=3000):
        widget._poll_installer()
    assert widget.handoff


def test_failed_check_does_not_open_a_dialog_or_offer_installation(panel, qtbot, monkeypatch):
    widget, window = panel
    monkeypatch.setattr(updates, "check_latest", lambda **_kwargs: (_ for _ in ()).throw(RuntimeError("GitHub is unavailable")))
    widget.check_now()
    qtbot.waitUntil(lambda: not widget.busy, timeout=5000)
    assert "GitHub is unavailable" in widget.status.text()
    assert not widget.install_button.isEnabled()
    assert not window.isVisible()


def test_successful_check_for_current_version_shows_installed_version_inline(panel, qtbot, monkeypatch):
    widget, window = panel
    monkeypatch.setattr(updates, "check_latest", lambda **_kwargs: None)
    widget.check_now()
    qtbot.waitUntil(lambda: not widget.busy, timeout=5000)
    assert "No newer published stable release" in widget.status.text()
    assert updates.__version__ in widget.status.text()
    assert not widget.download_button.isEnabled()
    assert not widget.install_button.isEnabled()
    assert not window.isVisible()


def test_failed_helper_does_not_quit_the_running_app(panel, monkeypatch, tmp_path):
    widget, _window = panel
    widget.stage = tmp_path
    widget.installer = SimpleNamespace(poll=lambda: 1)
    widget.install_deadline = time.monotonic() + 60
    cancelled = []
    monkeypatch.setattr(updates, "cancel_install", lambda directory: cancelled.append(directory))
    widget._poll_installer()
    assert not widget.handoff
    assert widget.stage is None
    assert cancelled == [tmp_path]
    assert "left unchanged" in widget.status.text()


def test_manual_download_offers_one_restart_prompt_and_later_keeps_app_running(panel, qtbot, monkeypatch, tmp_path):
    from PySide6.QtCore import Qt
    widget, window = panel
    widget.packaged = True
    widget.release = release()
    monkeypatch.setattr(updates, "stage_update", lambda *_args: tmp_path)
    launches = []
    monkeypatch.setattr(updates, "launch_installer", lambda *_args, **_kwargs: launches.append(True))
    widget.download()
    qtbot.waitUntil(lambda: not widget.busy, timeout=5000)
    assert widget.pending_prompt
    widget._offer_restart()
    assert widget.prompt_box is None  # No prompt while the window is hidden.
    window.show()
    monkeypatch.setattr(window, "isActiveWindow", lambda: True)
    widget._offer_restart()
    box = widget.prompt_box
    assert box is not None and box.isVisible()
    assert not widget.pending_prompt
    later = next(button for button in box.buttons() if button.text() == "Later")
    qtbot.mouseClick(later, Qt.MouseButton.LeftButton)
    assert launches == []
    assert not widget.handoff
    assert widget.stage == tmp_path


def test_automatic_mode_downloads_and_installs_without_prompting_or_showing_windows(panel, qtbot, monkeypatch, tmp_path):
    widget, window = panel
    widget.packaged = True
    monkeypatch.setattr(updates, "check_latest", lambda **_kwargs: release())
    monkeypatch.setattr(updates, "stage_update", lambda *_args: tmp_path)
    launches = []
    monkeypatch.setattr(updates, "launch_installer", lambda directory, **kwargs: launches.append((directory, kwargs)) or SimpleNamespace(poll=lambda: None))
    recorder = WindowShows()
    QApplication.instance().installEventFilter(recorder)
    try:
        widget.auto_install.setChecked(True)
        qtbot.waitUntil(lambda: bool(launches), timeout=5000)
        assert launches == [(tmp_path, {"restart_hidden": True})]
        assert widget.prompt_box is None
        assert recorder.windows == []
        assert not window.isVisible()
        (tmp_path / "ready").write_text("ready")
        with qtbot.waitSignal(widget.restart_requested, timeout=3000):
            widget._poll_installer()
        assert widget.handoff
    finally:
        QApplication.instance().removeEventFilter(recorder)


def test_automatic_restart_waits_for_active_work_and_can_be_disabled(panel, qtbot, monkeypatch, tmp_path):
    widget, _window = panel
    widget.packaged = True
    widget.release = release()
    widget.stage = tmp_path
    widget.can_restart = lambda: False
    launches = []
    monkeypatch.setattr(updates, "launch_installer", lambda *_args, **_kwargs: launches.append(True))
    widget.auto_install.setChecked(True)
    widget._continue_automatic()
    assert launches == []
    assert "waiting" in widget.status.text()
    widget.auto_install.setChecked(False)
    widget.can_restart = lambda: True
    widget._continue_automatic()
    assert launches == []
    assert not widget.continuation_timer.isActive()
    assert not widget.settings.value(widget.INSTALL_KEY)


def test_disabling_automatic_install_cancels_an_automatic_download(panel):
    widget, _window = panel
    widget.packaged = True
    widget.busy = True
    widget.auto_install.setChecked(True)
    widget.download_origin = "automatic"
    widget.auto_install.setChecked(False)
    assert widget.cancelled.is_set()
