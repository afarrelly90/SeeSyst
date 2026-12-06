import os
import sys

# force inclusion of encodings and stringprep for PyInstaller, for ai analysis
import encodings.idna  # pylint: disable=unused-import
import stringprep  # pylint: disable=unused-import

from PySide6.QtCore import QLockFile, QStandardPaths
from PySide6.QtWidgets import QApplication, QMessageBox, QSystemTrayIcon
from PySide6.QtGui import QIcon

from app.main_window import MainWindow
from app.services.settings_service import apply_theme, resolve_theme_name, saved_theme_mode
from app.services.database_service import DatabaseOpenError
from app.version import __version__
from app.services.utilities import add_messageBox_sync
import pyqtgraph as pg


def get_instance_lock():
    lock_dir = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.TempLocation)
    if not lock_dir:
        lock_dir = os.path.abspath(os.path.dirname(__file__))

    lock_path = os.path.join(lock_dir, "SeeSyst.lock")
    lock = QLockFile(lock_path)
    lock.setStaleLockTime(0)

    if lock.tryLock(100):
        return lock
    return None

def main():
    if "--check-sensors" in sys.argv:
        # Packaged-build check: the bundled sensor library and its dependencies load.
        from pathlib import Path
        import json
        from app.services import system_service
        index = sys.argv.index("--check-sensors")
        try:
            system_service.initialize_hardware()
            sensors = system_service.get_sensors()
            result = {"backend": system_service.monitoring_backend_available,
                      "sensors": len(sensors),
                      "access": system_service.sensor_access_status(),
                      "readings": [[str(hw.HardwareType), str(s.SensorType), str(s.Name), s.Value]
                                   for hw, s in sensors]}
            system_service.close_hardware()
            code = 0 if result["backend"] else 1
        except Exception as exc:
            result, code = {"error_type": type(exc).__name__, "error": str(exc)}, 1
        Path(sys.argv[index + 1]).write_text(json.dumps(result), encoding="utf-8")
        return code
    if "--check-update-components" in sys.argv:
        from pathlib import Path
        import json
        from app.services.update_service import verify_runtime_components
        index = sys.argv.index("--check-update-components")
        try:
            result = verify_runtime_components()
            code = 0
        except Exception as exc:
            result, code = {"error_type": type(exc).__name__}, 1
        Path(sys.argv[index + 1]).write_text(json.dumps(result), encoding="utf-8")
        return code
    pg.setConfigOptions(antialias=True)
    app = QApplication(sys.argv)
    if hasattr(app, "setApplicationVersion"):
        app.setApplicationVersion(__version__)
    startup_launch = "--startup" in sys.argv
    update_background = "--update-background" in sys.argv

    if getattr(sys, "frozen", False):
        base_path = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    else:
        base_path = os.path.dirname(os.path.abspath(__file__))
    app_icon = QIcon(os.path.join(base_path, "icons", "SeeSyst.png"))
    if hasattr(app, "setWindowIcon"):
        app.setWindowIcon(app_icon)
    add_messageBox_sync(app)

    single_instance_lock = get_instance_lock()
    if single_instance_lock is None:
        QMessageBox.information(
            None,
            "SeeSyst",
            "SeeSyst is already running.",
        )
        sys.exit(0)

    # check if running as production build or development script
    is_production = getattr(sys, "frozen", False)

    # decide if dark or light
    theme_name = resolve_theme_name(saved_theme_mode())
    apply_theme(app, theme_name, is_production)

    # start main window (launch)
    try:
        window = MainWindow()
    except DatabaseOpenError as exc:
        QMessageBox.critical(None, "SeeSyst could not start",
                             f"The application could not open its local storage. Your existing database has been preserved.\n\n{exc}")
        return 1
    if getattr(window, "startup_cancelled", False):
        if hasattr(window, "force_close"):
            window.force_close = True
        tray_icon = getattr(window, "tray_icon", None)
        if tray_icon is not None:
            tray_icon.hide()
        window.close()
        return 0
    # startup launch from registry should keep the app in tray when available
    if update_background and is_production:
        if QSystemTrayIcon.isSystemTrayAvailable():
            window.hide()
        else:
            window.showMinimized()
    elif startup_launch and is_production and QSystemTrayIcon.isSystemTrayAvailable():
        window.hide()
    else:
        window.show()
        if is_production:
            # One-time offer to install the bundled PawnIO driver for temperatures and fans.
            from app import pawnio_setup
            pawnio_setup.offer_later(window)
    sys.exit(app.exec())


if __name__ == "__main__":
    sys.exit(main())
