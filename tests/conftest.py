"""Keep application-flow tests away from the developer's telemetry and settings."""
import sys
import pytest
from PySide6.QtCore import QSettings

from app.services import database_service, ai_provider_service


@pytest.fixture(autouse=True)
def isolated_application_storage(tmp_path, monkeypatch):
    monkeypatch.setattr(ai_provider_service, "_SESSION_KEYS", {})
    monkeypatch.setattr(database_service, "DB_FILE", str(tmp_path / "test-telemetry.db"))
    monkeypatch.setattr(database_service, "KEY_FILE", str(tmp_path / "test-telemetry.key"))
    def settings(*_args, **_kwargs):
        # The explicit organization/application overload uses the registry on
        # Windows even when Qt's default format has been changed.
        return QSettings(str(tmp_path / "settings.ini"), QSettings.Format.IniFormat)
    for name, module in list(sys.modules.items()):
        if name.startswith("app.") and getattr(module, "QSettings", None) is QSettings:
            monkeypatch.setattr(module, "QSettings", settings)
