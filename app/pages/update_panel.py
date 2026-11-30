"""Quiet update checks, manual restart prompts, and opt-in automatic installs."""
import json
import sys
import time
from pathlib import Path
from threading import Event

from PySide6.QtCore import QObject, QRunnable, QThreadPool, QTimer, QUrl, Qt, Signal
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import QCheckBox, QGroupBox, QHBoxLayout, QLabel, QMessageBox, QPlainTextEdit, QProgressBar, QPushButton, QVBoxLayout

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
        except ImportError:
            self.signals.failed.emit("A Windows update component could not load. Restart SeeSyst and try again; if it continues, download the latest Windows build from GitHub releases.")
        except Exception as exc:
            self.signals.failed.emit(str(exc))


class UpdatePanel(QGroupBox):
    restart_requested = Signal()
    AUTO_KEY = "updates/automatic_checks"
    INSTALL_KEY = "updates/automatic_install"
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
        self.download_origin = "manual"
        self.pending_prompt = False
        self.prompt_box = None
        self.can_restart = lambda: True
        self.auto_attempted_version = None
        self.shutting_down = False
        self.cancelled = Event()
        self.pool = QThreadPool(self)
        self.pool.setMaxThreadCount(1)
        layout = QVBoxLayout(self)
        layout.setSpacing(14)
        self.version = QLabel(f"Installed version: {__version__}" + ("" if self.packaged else " (source checkout)"), self)
        heading = QHBoxLayout()
        heading.addWidget(self.version)
        heading.addStretch()
        self.releases_button = QPushButton("View GitHub releases", self)
        self.releases_button.setFlat(True)
        heading.addWidget(self.releases_button)
        layout.addLayout(heading)
        self.automatic = QCheckBox("Check for stable updates daily", self)
        raw = self.settings.value(self.AUTO_KEY, True)
        self.automatic.setChecked(raw is True or str(raw).lower() in ("true", "1", "yes"))
        layout.addWidget(self.automatic)
        self.auto_install = QCheckBox("Download, install, and restart automatically", self)
        raw_install = self.settings.value(self.INSTALL_KEY, False)
        self.auto_install.setChecked(raw_install is True or str(raw_install).lower() in ("true", "1", "yes"))
        self.auto_install.setEnabled(self.packaged)
        if self.auto_install.isChecked() and self.packaged:
            self.automatic.setChecked(True)
        layout.addWidget(self.auto_install)
        help_text = QLabel("Automatic installation is optional. When enabled, SeeSyst can restart without confirmation after current analysis or cleanup finishes. Background updates return to the background.", self)
        help_text.setWordWrap(True)
        layout.addWidget(help_text)
        buttons = QHBoxLayout()
        buttons.setSpacing(16)
        self.check_button = QPushButton("Check now", self)
        self.download_button = QPushButton("Download update", self)
        self.install_button = QPushButton("Restart to apply", self)
        for button in (self.check_button, self.download_button, self.install_button):
            button.setMinimumHeight(34)
            button.setMinimumWidth(140)
        buttons.addWidget(self.check_button)
        buttons.addStretch()
        buttons.addWidget(self.download_button)
        buttons.addWidget(self.install_button)
        layout.addLayout(buttons)
        self.status = QLabel("Checks stay quiet. Manual downloads offer a restart prompt; automatic installation runs only when you enable it above.", self)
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
        self.auto_install.toggled.connect(self._install_preference_changed)
        self.timer = QTimer(self)
        self.timer.setInterval(60 * 60 * 1000)
        self.timer.timeout.connect(self.maybe_check)
        self.startup_timer = QTimer(self)
        self.startup_timer.setSingleShot(True)
        self.startup_timer.timeout.connect(self.maybe_check)
        self.install_timer = QTimer(self)
        self.install_timer.setInterval(200)
        self.install_timer.timeout.connect(self._poll_installer)
        self.continuation_timer = QTimer(self)
        self.continuation_timer.setSingleShot(True)
        self.continuation_timer.timeout.connect(self._continue_automatic)
        self.prompt_timer = QTimer(self)
        self.prompt_timer.setInterval(500)
        self.prompt_timer.timeout.connect(self._offer_restart)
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
            if self.auto_install.isChecked():
                self.auto_install.setChecked(False)

    def _install_preference_changed(self, enabled):
        self.settings.setValue(self.INSTALL_KEY, enabled)
        self.settings.sync()
        if enabled and self.packaged:
            self.automatic.setChecked(True)
            self.auto_attempted_version = None
            if self.release is None and self.stage is None and not self.busy:
                self.check_now()
            else:
                self.continuation_timer.start(0)
        else:
            self.continuation_timer.stop()
            if self.busy and self.download_origin == "automatic":
                self.cancelled.set()

    def _continue_automatic(self):
        if self.shutting_down or not self.packaged or not self.auto_install.isChecked() or self.busy or self.installer is not None:
            return
        if self.stage is not None:
            if not self.can_restart():
                self.status.setText("Update verified. Automatic restart is waiting for current analysis or cleanup to finish.")
                self.continuation_timer.start(5000)
                return
            self.install(automatic=True)
        elif self.release is not None and self.auto_attempted_version != self.release.version:
            self.auto_attempted_version = self.release.version
            self.download(automatic=True)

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

    def download(self, automatic=False):
        if self.busy or not self.packaged or self.release is None:
            return
        self.cancelled.clear()
        self.download_origin = "automatic" if automatic else "manual"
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
                self.pending_prompt = False
                self.prompt_timer.stop()
            self.release = value
            self.notes.setPlainText(value.notes if value else "")
            self.notes.setVisible(value is not None)
            if value:
                self.status.setText(f"Version {value.version} is available." +
                    (" Download it when ready; a verified download will offer a restart." if self.packaged else
                     " This is a source checkout; use Git to update it, or download the packaged Windows app from GitHub releases."))
            else:
                self.status.setText(f"No newer published stable release is available. Installed version: {__version__}.")
        else:
            self.stage = Path(value)
            self.settings.setValue(self.STAGE_KEY, str(self.stage))
            self.settings.sync()
            self.status.setText("Update verified and ready. Install & restart will close SeeSyst and replace its executable; monitoring data and API keys stay in place.")
            if self.download_origin == "manual":
                self.pending_prompt = True
                self.prompt_timer.start()
        self._buttons()
        if self.auto_install.isChecked():
            self.continuation_timer.start(0)

    def _offer_restart(self):
        if not self.pending_prompt or self.stage is None or self.shutting_down:
            self.prompt_timer.stop()
            return
        window = self.window()
        if (not window.isVisible() or window.isMinimized() or not window.isActiveWindow()
                or not self.can_restart() or self.auto_install.isChecked()):
            return
        self.pending_prompt = False
        self.prompt_timer.stop()
        box = QMessageBox(window)
        box.setWindowTitle("Update ready")
        box.setText(f"Version {self.release.version} is verified and ready. Restart SeeSyst to apply it?")
        box.setInformativeText("Your saved monitoring history and settings will stay in place.")
        restart = box.addButton("Restart now", QMessageBox.ButtonRole.AcceptRole)
        box.addButton("Later", QMessageBox.ButtonRole.RejectRole)
        box.buttonClicked.connect(lambda button: self.install() if button is restart else None)
        box.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        self.prompt_box = box
        box.open()

    def _failed(self, message):
        self.busy = False
        self.progress.hide()
        self.status.setText(message)
        self._buttons()

    def install(self, automatic=False):
        if self.stage is None or self.busy or self.installer is not None:
            return
        try:
            if not self.can_restart():
                self.status.setText("Update ready. Finish current analysis or cleanup before restarting.")
                return
            self.pending_prompt = False
            self.prompt_timer.stop()
            hidden = automatic or not self.window().isVisible() or self.window().isMinimized()
            self.installer = updates.launch_installer(self.stage, restart_hidden=True) if hidden else updates.launch_installer(self.stage)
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
        self.shutting_down = True
        self.timer.stop()
        self.startup_timer.stop()
        self.install_timer.stop()
        self.prompt_timer.stop()
        self.continuation_timer.stop()
        if self.prompt_box is not None:
            try:
                self.prompt_box.close()
            except RuntimeError:
                pass
        self.cancelled.set()
        if self.installer is not None and not self.handoff:
            updates.cancel_install(self.stage)
        self.pool.clear()
        self.pool.waitForDone()
