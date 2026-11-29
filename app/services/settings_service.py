# app/services/settings_service.py
# service for app settings behaviors (theme + startup)
import os
import sys
from PySide6.QtCore import QSettings

try:
    import winreg
except ImportError:  # non windows
    winreg = None


APP_NAME = "SeeSyst"
THEME_PATH = r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize"
STARTUP_ARG = "--startup"
CLEANUP_HISTORY_ENABLED_KEY = "logging/cleanup_events_enabled"
ALERT_HISTORY_ENABLED_KEY = "logging/alerts_enabled"
REPORT_EXPORT_HISTORY_ENABLED_KEY = "logging/report_exports_enabled"
STARTUP_FOLDER = os.path.join(
    os.environ.get("APPDATA", ""),
    "Microsoft",
    "Windows",
    "Start Menu",
    "Programs",
    "Startup",
)
STARTUP_FILE = f"{APP_NAME}.cmd"


def app_settings():
    return QSettings(APP_NAME, APP_NAME)


def setting_bool(key, default=True):
    raw = app_settings().value(key, default)
    if isinstance(raw, bool):
        return raw
    if isinstance(raw, str):
        return raw.strip().lower() in {"1", "true", "yes", "on"}
    return bool(raw)


def cleanup_history_enabled():
    return setting_bool(CLEANUP_HISTORY_ENABLED_KEY, True)


def alert_history_enabled():
    return setting_bool(ALERT_HISTORY_ENABLED_KEY, True)


def report_export_history_enabled():
    return setting_bool(REPORT_EXPORT_HISTORY_ENABLED_KEY, True)

## theme settings

def saved_theme_mode():
    raw = app_settings().value("theme/mode", "auto")
    if isinstance(raw, str):
        value = raw.strip().lower()
        if value in {"auto", "dark", "light"}:
            return value
    return "auto"


def is_dark_mode():
    try:
        registry = winreg.ConnectRegistry(None, winreg.HKEY_CURRENT_USER)  # windows registry
        key = winreg.OpenKey(registry, THEME_PATH)
        value = winreg.QueryValueEx(key, "AppsUseLightTheme")[0]
        return value == 0
    except Exception:
        return True


def resolve_theme_name(theme_mode=None):
    mode = saved_theme_mode() if theme_mode is None else str(theme_mode).strip().lower()
    if mode == "dark":
        return "dark"
    if mode == "light":
        return "light"
    return "dark" if is_dark_mode() else "light"


def load_theme_styles(theme_name, is_production=None):
    # set the base path for both dev and packaged exe
    if is_production is None:
        is_production = getattr(sys, "frozen", False)

    if is_production:
        base_path = sys._MEIPASS
    else:
        # running as script
        base_path = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

    themes_path = os.path.join(base_path, "app", "themes")

    # load base stylesheet
    base_qss_path = os.path.join(themes_path, "base.qss")
    with open(base_qss_path, "r", encoding="utf-8") as f:
        base_styles = f.read()

    # load theme key value pairs
    theme_vars = {}
    theme_qss_path = os.path.join(themes_path, f"{theme_name}.qss")
    with open(theme_qss_path, "r", encoding="utf-8") as f:
        for raw_line in f:
            line = raw_line.strip()
            if not line or line.startswith("/*") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            theme_vars[key.strip()] = value.strip().rstrip(";")

    # replace placeholders in QSS file with variables of either dark or light theme
    for key in sorted(theme_vars, key=len, reverse=True):
        value = theme_vars[key]
        base_styles = base_styles.replace(key, value)

    return base_styles


def apply_theme(app, theme_name, is_production=None):
    base_styles = load_theme_styles(theme_name, is_production=is_production)

    # Clear the previous stylesheet first so Qt fully reapplies style rules.
    app.setStyleSheet("")
    app.setStyleSheet(base_styles)

    style = getattr(app, "style", lambda: None)()
    widgets = getattr(app, "allWidgets", lambda: [])()
    if style is not None:
        for widget in widgets:
            try:
                style.unpolish(widget)
                style.polish(widget)
            except Exception:
                continue
            viewport = getattr(widget, "viewport", None)
            if callable(viewport):
                try:
                    viewport().update()
                except TypeError:
                    pass
                except Exception:
                    continue

            update = getattr(widget, "update", None)
            if callable(update):
                try:
                    update()
                except TypeError:
                    pass

    process_events = getattr(app, "processEvents", None)
    if callable(process_events):
        process_events()



## startup settings

def can_startup():
    is_windows = os.name == "nt"
    is_packaged = bool(getattr(sys, "frozen", False))
    return is_windows and is_packaged


def startup_cmd():
    exe_path = os.path.abspath(sys.executable)
    return f'"{exe_path}" {STARTUP_ARG}'


def startup_file_path():
    return os.path.join(STARTUP_FOLDER, STARTUP_FILE)


def startup_on():
    if not can_startup():
        return False

    return os.path.exists(startup_file_path())


def set_startup(enabled):
    if not can_startup():
        return False

    startup_file = startup_file_path()
    try:
        if enabled:
            os.makedirs(STARTUP_FOLDER, exist_ok=True)
            with open(startup_file, "w", encoding="utf-8") as f:
                f.write("@echo off\n")
                f.write(f"start \"\" {startup_cmd()}\n")
        else:
            if os.path.exists(startup_file):
                os.remove(startup_file)
        return True
    except (OSError, ValueError):
        return False


def refresh_startup():
    if not startup_on():
        return False
    return set_startup(True)
