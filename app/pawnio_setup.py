"""One-time offer to install the bundled PawnIO driver (CPU temperature and fan speeds).

Shown once, on an interactive launch, after the window is visible. The answer is
remembered; pages can call offer(window, force=True) from a button later.
"""
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QMessageBox

from app.services import sensor_access
from app.services.settings_service import app_settings

ASKED_KEY = "sensors/pawnio_offer_answered"

TEXT = ("SeeSyst needs a small hardware driver, PawnIO, to read CPU temperature, CPU power and fan speeds.\n\n"
        "PawnIO is free, digitally signed and included with SeeSyst. It replaces the older WinRing0 driver "
        "that Windows Defender warns about. Installing takes a few seconds and needs no restart in most cases.\n\n"
        "Without it, SeeSyst still shows GPU readings and CPU, memory and disk load.")


def should_offer(settings=None):
    settings = settings or app_settings()
    answered = str(settings.value(ASKED_KEY, False)).lower() in ("1", "true", "yes")
    if answered:
        return False
    status = sensor_access.status(True)
    return bool(status.get("can_install"))


def offer(window, force=False, settings=None, ask=None):
    """Ask once; on yes, install through the monitoring worker. Returns True if install started."""
    settings = settings or app_settings()
    if not force and not should_offer(settings):
        return False
    if force and not sensor_access.status(True).get("can_install"):
        return False
    ask = ask or _ask
    accepted = ask(window)
    settings.setValue(ASKED_KEY, True)
    if not accepted:
        return False
    service = getattr(window, "monitoring_service", None)
    if service is None or not hasattr(service, "install_pawnio"):
        return False
    if not getattr(service, "_pawnio_report_connected", False):
        service.sensor_setup_finished.connect(lambda result: _report(window, result))
        service._pawnio_report_connected = True
    service.install_pawnio()
    return True


def offer_later(window, delay_ms=1500):
    """Schedule the first-run offer after startup dialogs (such as telemetry consent)."""
    QTimer.singleShot(delay_ms, lambda: offer(window))


def _ask(window):
    box = QMessageBox(window)
    box.setWindowTitle("Turn on temperature and fan readings")
    box.setIcon(QMessageBox.Icon.Question)
    box.setText(TEXT)
    install = box.addButton("Install PawnIO", QMessageBox.ButtonRole.AcceptRole)
    box.addButton("Not now", QMessageBox.ButtonRole.RejectRole)
    box.setDefaultButton(install)
    box.exec()
    return box.clickedButton() is install


def _report(window, result):
    tray = getattr(window, "tray_icon", None)
    message = result.get("message", "")
    if window.isVisible() or tray is None:
        icon = QMessageBox.Icon.Information if result.get("ok") else QMessageBox.Icon.Warning
        box = QMessageBox(icon, "PawnIO", message, QMessageBox.StandardButton.Ok, window)
        box.open()
    else:
        tray.showMessage("SeeSyst", message)
