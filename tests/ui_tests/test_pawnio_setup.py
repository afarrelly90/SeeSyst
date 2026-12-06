from PySide6.QtCore import QObject, QSettings, Signal

from app import pawnio_setup
from app.services import sensor_access


class FakeService(QObject):
    sensor_setup_finished = Signal(dict)

    def __init__(self):
        super().__init__()
        self.installs = 0

    def install_pawnio(self):
        self.installs += 1


class FakeWindow:
    def __init__(self):
        self.monitoring_service = FakeService()


def settings(tmp_path):
    return QSettings(str(tmp_path / "s.ini"), QSettings.Format.IniFormat)


def test_offer_is_shown_once_and_installs_on_yes(qapp, tmp_path, monkeypatch):
    monkeypatch.setattr(sensor_access, "pawnio_version", lambda: None)
    window, store = FakeWindow(), settings(tmp_path)
    asked = []
    assert pawnio_setup.offer(window, settings=store, ask=lambda _w: asked.append(1) or True)
    assert window.monitoring_service.installs == 1
    assert not pawnio_setup.offer(window, settings=store, ask=lambda _w: asked.append(1) or True)
    assert asked == [1]
    # A button on a page can still offer it again.
    assert pawnio_setup.offer(window, force=True, settings=store, ask=lambda _w: True)
    assert window.monitoring_service.installs == 2


def test_no_offer_when_declined_or_already_installed(qapp, tmp_path, monkeypatch):
    monkeypatch.setattr(sensor_access, "pawnio_version", lambda: None)
    window, store = FakeWindow(), settings(tmp_path)
    assert not pawnio_setup.offer(window, settings=store, ask=lambda _w: False)
    assert window.monitoring_service.installs == 0 and not pawnio_setup.should_offer(store)
    monkeypatch.setattr(sensor_access, "pawnio_version", lambda: "2.2.0")
    assert not pawnio_setup.should_offer(settings(tmp_path / "x"))
