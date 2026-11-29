from pathlib import Path

from app.services import settings_service


class FakeApp:
    def __init__(self):
        self.stylesheet = None
        self.calls = []

    def setStyleSheet(self, value):
        self.calls.append(value)
        self.stylesheet = value

    def style(self):
        return type(
            "FakeStyle",
            (),
            {
                "unpolish": lambda *_args, **_kwargs: None,
                "polish": lambda *_args, **_kwargs: None,
            },
        )()

    def allWidgets(self):
        return []

    def processEvents(self):
        return None


def test_startup_cmd_quotes_executable_path(monkeypatch):
    monkeypatch.setattr(settings_service.sys, "executable", r"C:\\Program Files\\SeeSyst\\SeeSyst.exe")

    cmd = settings_service.startup_cmd()
    assert cmd.startswith('"C:\\Program Files\\SeeSyst\\SeeSyst.exe"')
    assert settings_service.STARTUP_ARG in cmd


def test_set_startup_returns_false_when_startup_not_supported(monkeypatch):
    monkeypatch.setattr(settings_service, "can_startup", lambda: False)

    assert settings_service.set_startup(True) is False
    assert settings_service.set_startup(False) is False


def test_can_startup_requires_windows_and_packaged(monkeypatch):
    monkeypatch.setattr(settings_service.os, "name", "nt", raising=False)
    monkeypatch.setattr(settings_service.sys, "frozen", True, raising=False)
    assert settings_service.can_startup() is True

    monkeypatch.setattr(settings_service.sys, "frozen", False, raising=False)
    assert settings_service.can_startup() is False

    monkeypatch.setattr(settings_service.os, "name", "posix", raising=False)
    monkeypatch.setattr(settings_service.sys, "frozen", True, raising=False)
    assert settings_service.can_startup() is False


def test_startup_on_reflects_startup_file_existence(monkeypatch, tmp_path):
    startup_file = tmp_path / settings_service.STARTUP_FILE
    monkeypatch.setattr(settings_service, "can_startup", lambda: True)
    monkeypatch.setattr(settings_service, "startup_file_path", lambda: str(startup_file))

    assert settings_service.startup_on() is False
    startup_file.write_text("@echo off\n", encoding="utf-8")
    assert settings_service.startup_on() is True


def test_set_startup_enable_then_disable_roundtrip(monkeypatch, tmp_path):
    startup_dir = tmp_path / "startup"
    startup_file = startup_dir / settings_service.STARTUP_FILE

    monkeypatch.setattr(settings_service, "can_startup", lambda: True)
    monkeypatch.setattr(settings_service, "STARTUP_FOLDER", str(startup_dir))
    monkeypatch.setattr(settings_service, "startup_cmd", lambda: '"C:/SeeSyst.exe" --startup')

    assert settings_service.set_startup(True) is True
    assert startup_file.exists()
    content = startup_file.read_text(encoding="utf-8")
    assert "@echo off" in content
    assert 'start "" "C:/SeeSyst.exe" --startup' in content

    assert settings_service.set_startup(False) is True
    assert not startup_file.exists()


def test_refresh_startup_rewrites_file_when_enabled(monkeypatch):
    calls = []
    monkeypatch.setattr(settings_service, "startup_on", lambda: True)
    monkeypatch.setattr(settings_service, "set_startup", lambda enabled: calls.append(enabled) or True)

    assert settings_service.refresh_startup() is True
    assert calls == [True]


def test_refresh_startup_returns_false_when_disabled(monkeypatch):
    monkeypatch.setattr(settings_service, "startup_on", lambda: False)
    assert settings_service.refresh_startup() is False


def test_apply_theme_loads_and_substitutes_variables(monkeypatch, tmp_path):
    themes_dir = tmp_path / "app" / "themes"
    themes_dir.mkdir(parents=True)

    (themes_dir / "base.qss").write_text("QWidget { color: PRIMARY; background: BG; }", encoding="utf-8")
    (themes_dir / "dark.qss").write_text("PRIMARY=#ffffff\nBG=#101010\n", encoding="utf-8")

    monkeypatch.setattr(settings_service.sys, "_MEIPASS", str(tmp_path), raising=False)
    app = FakeApp()

    settings_service.apply_theme(app, "dark", is_production=True)

    assert app.stylesheet is not None
    assert app.calls[0] == ""
    assert "#ffffff" in app.stylesheet
    assert "#101010" in app.stylesheet
    assert "PRIMARY" not in app.stylesheet
    assert "BG" not in app.stylesheet


def test_load_theme_styles_replaces_longer_tokens_first(monkeypatch, tmp_path):
    themes_dir = tmp_path / "app" / "themes"
    themes_dir.mkdir(parents=True)

    (themes_dir / "base.qss").write_text("QWidget { color: @cpu_temp; border-color: @cpu; }", encoding="utf-8")
    (themes_dir / "dark.qss").write_text("@cpu=#2579c2\n@cpu_temp=#d94848\n", encoding="utf-8")

    monkeypatch.setattr(settings_service.sys, "_MEIPASS", str(tmp_path), raising=False)
    styles = settings_service.load_theme_styles("dark", is_production=True)

    assert "#d94848" in styles
    assert "#2579c2" in styles
    assert "#2579c2_temp" not in styles


def test_apply_theme_ignores_widgets_with_update_overloads(monkeypatch, tmp_path):
    themes_dir = tmp_path / "app" / "themes"
    themes_dir.mkdir(parents=True)

    (themes_dir / "base.qss").write_text("QWidget { color: PRIMARY; }", encoding="utf-8")
    (themes_dir / "dark.qss").write_text("PRIMARY=#ffffff\n", encoding="utf-8")

    monkeypatch.setattr(settings_service.sys, "_MEIPASS", str(tmp_path), raising=False)

    class OverloadedUpdateWidget:
        def update(self, required_arg):
            raise AssertionError(f"Unexpected update arg: {required_arg}")

    class AppWithWidget(FakeApp):
        def allWidgets(self):
            return [OverloadedUpdateWidget()]

    app = AppWithWidget()

    settings_service.apply_theme(app, "dark", is_production=True)

    assert "#ffffff" in app.stylesheet


def test_is_dark_mode_returns_true_when_registry_lookup_fails(monkeypatch):
    class BrokenRegistry:
        HKEY_CURRENT_USER = object()

        @staticmethod
        def ConnectRegistry(_machine, _key):
            raise OSError("registry unavailable")

    monkeypatch.setattr(settings_service, "winreg", BrokenRegistry)
    assert settings_service.is_dark_mode() is True


def test_saved_theme_mode_normalizes_invalid_values(monkeypatch):
    class FakeSettings:
        def __init__(self, value):
            self._value = value

        def value(self, _key, default=None):
            return self._value if self._value is not None else default

    monkeypatch.setattr(settings_service, "app_settings", lambda: FakeSettings(" Light "))
    assert settings_service.saved_theme_mode() == "light"

    monkeypatch.setattr(settings_service, "app_settings", lambda: FakeSettings("surprise"))
    assert settings_service.saved_theme_mode() == "auto"


def test_resolve_theme_name_honors_explicit_mode_before_system_theme(monkeypatch):
    monkeypatch.setattr(settings_service, "is_dark_mode", lambda: False)

    assert settings_service.resolve_theme_name("dark") == "dark"
    assert settings_service.resolve_theme_name("light") == "light"
    assert settings_service.resolve_theme_name("auto") == "light"


def test_logging_preferences_default_to_enabled(monkeypatch):
    class FakeSettings:
        def value(self, _key, default=None):
            return default

    monkeypatch.setattr(settings_service, "app_settings", lambda: FakeSettings())

    assert settings_service.cleanup_history_enabled() is True
    assert settings_service.alert_history_enabled() is True
    assert settings_service.report_export_history_enabled() is True


def test_setting_bool_parses_string_values(monkeypatch):
    class FakeSettings:
        def __init__(self, value):
            self._value = value

        def value(self, _key, _default=None):
            return self._value

    monkeypatch.setattr(settings_service, "app_settings", lambda: FakeSettings("on"))
    assert settings_service.setting_bool("any", False) is True

    monkeypatch.setattr(settings_service, "app_settings", lambda: FakeSettings("off"))
    assert settings_service.setting_bool("any", True) is False

