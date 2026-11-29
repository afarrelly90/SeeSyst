from threading import get_ident

from PySide6.QtCore import QTimer

from app.services import system_service
from app.services.monitoring_service import MonitoringService


def test_worker_collects_off_gui_thread_and_stops_cleanly(qtbot, monkeypatch):
    collected_on = []
    gui_thread = get_ident()

    def collect(_snapshot):
        collected_on.append(get_ident())
        return {"cpu": 25, "ram": 40}

    monkeypatch.setattr(system_service, "get_system_stats", collect)
    monkeypatch.setattr(system_service, "close_hardware", lambda: None)
    service = MonitoringService(auto_start=False)
    try:
        service.resume_monitoring()
        qtbot.waitUntil(lambda: bool(service.latest_stats), timeout=5000)
        assert collected_on and all(thread != gui_thread for thread in collected_on)
        service.pause_monitoring()
        assert service.is_paused()
        with qtbot.waitSignal(service.data_cleared, timeout=5000):
            service.delete_all_data()
        assert not service.latest_stats
    finally:
        service.shutdown()
    assert not service.thread.isRunning()


def test_consent_gate_prevents_settings_from_starting_collection(qtbot, monkeypatch):
    collected = []
    monkeypatch.setattr(system_service, "get_system_stats", lambda snapshot: collected.append(True) or {"cpu": 1})
    monkeypatch.setattr(system_service, "close_hardware", lambda: None)
    service = MonitoringService(auto_start=False, require_consent=True)
    try:
        with qtbot.waitSignal(service.history_loaded, timeout=5000):
            service.resume_monitoring()
        assert service.is_paused()
        assert not collected
        service.grant_consent()
        qtbot.waitUntil(lambda: bool(service.latest_stats), timeout=5000)
        assert collected
    finally:
        service.shutdown()


def test_collection_failure_is_visible_and_next_success_recovers(qtbot, monkeypatch):
    monkeypatch.setattr(system_service, "get_system_stats", lambda snapshot: (_ for _ in ()).throw(RuntimeError("sensor offline")))
    monkeypatch.setattr(system_service, "close_hardware", lambda: None)
    service = MonitoringService(auto_start=False)
    try:
        with qtbot.waitSignal(service.collection_failed, timeout=5000):
            service.resume_monitoring()
        assert "sensor offline" in service.last_error
        monkeypatch.setattr(system_service, "get_system_stats", lambda snapshot: {"cpu": 1})
        service.pause_monitoring()
        service.resume_monitoring()
        qtbot.waitUntil(lambda: bool(service.latest_stats), timeout=5000)
        assert service.last_error is None
    finally:
        service.shutdown()
