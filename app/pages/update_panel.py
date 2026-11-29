"""Quiet release checks; downloads and restarts require explicit user actions."""
import json
import sys
import time
from pathlib import Path
from threading import Event

from PySide6.QtCore import QObject, QRunnable, QThreadPool, QTimer, QUrl, Qt, Signal
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import QCheckBox, QGroupBox, QHBoxLayout, QLabel, QPlainTextEdit, QProgressBar, QPushButton, QVBoxLayout

from app.services import update_service as updates
from app.services.settings_service import app_settings
from app.version import __version__


class UpdateSignals(QObject):
    finished = Signal(str, object)
    failed = Signal(str)
    progress = Signal(int)


class UpdateTask(QRunnable):
    def __init__(self, operation, function):
        super().__init__()
        self.operation, self.function = operation, function
        self.signals = UpdateSignals()

    def run(self):
        try:
            self.signals.finished.emit(self.operation, self.function(self.signals.progress.emit))
        except updates.UpdateCancelled:
            self.signals.failed.emit("Update download cancelled. The installed app was not changed.")
        except Exception as exc:
            self.signals.failed.emit(str(exc))


class UpdatePanel(QGroupBox):
    restart_requested = Signal()
    AUTO_KEY = "updates/automatic_checks"
    LAST_CHECK_KEY = "updates/last_check_attempt"
    STAGE_KEY = "updates/last_stage"

    def __init__(self, parent=None, packaged=None):
        super().__init__("Application updates", parent)
        self.packaged = bool(getattr(sys, "frozen", False)) if packaged is None else packaged
        self.settings = app_settings()
        self.release = None
        self.stage = None
        self.busy = False
        self.handoff = False
        self.installer = None
        self.cancelled = Event()
        self.pool = QThreadPool(self)
        self.pool.setMaxThreadCount(1)
        layout = QVBoxLayout(self)
        self.version = QLabel(f"Installed version: {__version__}" + ("" if self.packaged else " (source checkout)"), self)
        layout.addWidget(self.version)
        self.automatic = QCheckBox("Check GitHub for stable updates automatically (daily)", self)
        raw = self.settings.value(self.AUTO_KEY, True)
        self.automatic.setChecked(raw is True or str(raw).lower() in ("true", "1", "yes"))
        layout.addWidget(self.automatic)
        buttons = QHBoxLayout()
        self.check_button = QPushButton("Check now", self)
        self.download_button = QPushButton("Download update", self)
        self.install_button = QPushButton("Install & restart", self)
        self.releases_button = QPushButton("GitHub releases", self)
        for button in (self.check_button, self.download_button, self.install_button, self.releases_button):
            buttons.addWidget(button)
        buttons.addStretch()
        layout.addLayout(buttons)
        self.status = QLabel("Updates come from afarrelly90/SeeSyst releases. Checking never installs or opens another window.", self)
        self.status.setTextFormat(Qt.TextFormat.PlainText)
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        self.notes = QPlainTextEdit(self)
        self.notes.setReadOnly(True)
        self.notes.setMaximumHeight(130)
        self.notes.setAccessibleName("GitHub release notes")
        self.notes.hide()
        layout.addWidget(self.notes)
        self.progress = QProgressBar(self)
        self.progress.hide()
        layout.addWidget(self.progress)
        self.check_button.clicked.connect(self.check_now)
        self.download_button.clicked.connect(self.download)
        self.install_button.clicked.connect(self.install)
        self.releases_button.clicked.connect(lambda: QDesktopServices.openUrl(QUrl(updates.RELEASES_URL)))
        self.automatic.toggled.connect(self._automatic_changed)
        self.timer = QTimer(self)
        self.timer.setInterval(60 * 60 * 1000)
        self.timer.timeout.connect(self.maybe_check)
        self.startup_timer = QTimer(self)
        self.startup_timer.setSingleShot(True)
        self.startup_timer.timeout.connect(self.maybe_check)
        self.install_timer = QTimer(self)
        self.install_timer.setInterval(200)
        self.install_timer.timeout.connect(self._poll_installer)
        if self.packaged and self.automatic.isChecked():
            self.timer.start()
            self.startup_timer.start(3000)
        self._buttons()
        self._previous_result()

    def _buttons(self):
        self.check_button.setEnabled(not self.busy and self.installer is None)
        self.download_button.setEnabled(self.packaged and self.release is not None and not self.busy and self.stage is None)
        self.install_button.setEnabled(self.stage is not None and not self.busy and self.installer is None)

    def _automatic_changed(self, enabled):
        self.settings.setValue(self.AUTO_KEY, enabled)
        self.settings.sync()
        if self.packaged and enabled:
            self.timer.start()
            self.startup_timer.start(3000)
        else:
            self.timer.stop()
            self.startup_timer.stop()

    def maybe_check(self):
        if not self.packaged or not self.automatic.isChecked() or self.busy or self.installer is not None:
            return
        try:
            last = float(self.settings.value(self.LAST_CHECK_KEY, 0))
        except (TypeError, ValueError):
            last = 0
        if time.time() - last >= 86400:
            self.check_now()

    def _start(self, operation, function):
        self.busy = True
        self._buttons()
        task = UpdateTask(operation, function)
        task.signals.finished.connect(self._finished)
        task.signals.failed.connect(self._failed)
        task.signals.progress.connect(self.progress.setValue)
        self.pool.start(task)

    def check_now(self):
        if self.busy or self.installer is not None:
            return
        self.settings.setValue(self.LAST_CHECK_KEY, time.time())
        self.settings.sync()
        self.status.setText("Checking published stable GitHub releases…")
        self._start("check", lambda _progress: updates.check_latest(
            architecture=updates.pe_architecture(sys.executable) if self.packaged else "x64"))

    def download(self):
        if self.busy or not self.packaged or self.release is None:
            return
        self.cancelled.clear()
        self.progress.setValue(0)
        self.progress.show()
        self.status.setText("Downloading and verifying the update. SeeSyst will keep running.")
        release = self.release
        def stage(progress):
            previous = [-1]
            def report(count, total):
                percent = int(count / total * 100)
                if percent != previous[0]:
                    previous[0] = percent
                    progress(percent)
            return updates.stage_update(release, report, self.cancelled.is_set)
        self._start("download", stage)

    def _finished(self, operation, value):
        self.busy = False
        self.progress.hide()
        if operation == "check":
            if value != self.release:
                self.stage = None
            self.release = value
            self.notes.setPlainText(value.notes if value else "")
            self.notes.setVisible(value is not None)
            if value:
                self.status.setText(f"Version {value.version} is available." +
                    (" Download it when ready; installation requires Install & restart." if self.packaged else
                     " This is a source checkout; use Git to update it, or download the packaged Windows app from GitHub releases."))
            else:
                self.status.setText(f"No newer published stable release is available. Installed version: {__version__}.")
        else:
            self.stage = Path(value)
            self.settings.setValue(self.STAGE_KEY, str(self.stage))
            self.settings.sync()
            self.status.setText("Update verified and ready. Install & restart will close SeeSyst and replace its executable; monitoring data and API keys stay in place.")
        self._buttons()

    def _failed(self, message):
        self.busy = False
        self.progress.hide()
        self.status.setText(message)
        self._buttons()

    def install(self):
        if self.stage is None or self.busy or self.installer is not None:
            return
        try:
            self.installer = updates.launch_installer(self.stage)
            self.install_deadline = time.monotonic() + 60
            self.status.setText("Preparing the verified update. SeeSyst will restart after the hidden updater is ready.")
            self._buttons()
            self.install_timer.start()
        except Exception as exc:
            self.stage = None
            self._failed(str(exc))

    def _poll_installer(self):
        result_file = self.stage / "result.json"
        if result_file.exists():
            self.install_timer.stop()
            self.installer = None
            self.stage = None
            self._failed(self._read_result(result_file))
        elif (self.stage / "ready").exists():
            self.install_timer.stop()
            self.handoff = True
            self.restart_requested.emit()
        elif self.installer.poll() is not None or time.monotonic() > self.install_deadline:
            self.install_timer.stop()
            updates.cancel_install(self.stage)
            self.installer = None
            self.stage = None
            self._failed("The updater could not start. The installed application was left unchanged.")

    @staticmethod
    def _read_result(path):
        try:
            return str(json.loads(path.read_text(encoding="utf-8-sig"))['message'])[:3000]
        except (OSError, ValueError, KeyError, TypeError):
            return "The updater could not complete. The installed application was not replaced."

    def _previous_result(self):
        previous = self.settings.value(self.STAGE_KEY, "")
        if not self.packaged or not previous:
            return
        try:
            directory = Path(previous)
            if directory.parent == updates.update_root() and updates.STAGE_ID.fullmatch(directory.name):
                result = directory / "result.json"
                if result.is_file():
                    self.status.setText(self._read_result(result))
        except Exception:
            pass

    def shutdown(self):
        self.timer.stop()
        self.startup_timer.stop()
        self.install_timer.stop()
        self.cancelled.set()
        if self.installer is not None and not self.handoff:
            updates.cancel_install(self.stage)
        self.pool.clear()
        self.pool.waitForDone()
