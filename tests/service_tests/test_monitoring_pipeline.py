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


def test_app_resources_are_collected_off_gui_thread_and_respect_consent_pause_and_disable(qtbot, monkeypatch):
    from app.services import process_resources
    sampled_on = []
    def sample(_self):
        sampled_on.append(get_ident())
        return dict(timestamp=1, duration=0, scanned=1, by_metric={})
    monkeypatch.setattr(process_resources.ProcessSampler, "collect", sample)
    monkeypatch.setattr(system_service, "get_system_stats", lambda _snapshot: {"cpu": 30})
    monkeypatch.setattr(system_service, "close_hardware", lambda: None)
    service = MonitoringService(auto_start=False, require_consent=True)
    try:
        with qtbot.waitSignal(service.history_loaded, timeout=5000):
            service.resume_monitoring()
        assert not sampled_on
        service.grant_consent()
        qtbot.waitUntil(lambda: bool(service.latest_resources), timeout=5000)
        assert all(thread != get_ident() for thread in sampled_on)
        service.pause_monitoring()
        assert service.latest_resources == {}
        service.set_resource_monitoring(False)
        count = len(sampled_on)
        service.resume_monitoring()
        qtbot.wait(150)
        assert len(sampled_on) == count
    finally:
        service.shutdown()
