from app.services import monitoring_service


class DummyTimeout:
    def __init__(self):
        self.callback = None

    def connect(self, callback):
        self.callback = callback


class DummyTimer:
    def __init__(self, _parent=None):
        self.timeout = DummyTimeout()
        self.started_interval = None
        self.stop_calls = 0

    def start(self, interval):
        self.started_interval = interval

    def stop(self):
        self.stop_calls += 1


class SaveSpy:
    def __init__(self):
        self.calls = []

    def __call__(self, stats):
        self.calls.append(stats)


def patch_common_dependencies(monkeypatch, stats_factory=None, save_handler=None):
    monkeypatch.setattr(monitoring_service, "QTimer", DummyTimer)
    monkeypatch.setattr(monitoring_service, "init_db", lambda: None)
    monkeypatch.setattr(monitoring_service, "finalize_old_stats", lambda: None)
    monkeypatch.setattr(monitoring_service, "debug_list_sensors", lambda: None)
    monkeypatch.setattr(monitoring_service, "ENABLE_SENSOR_DEBUG", False)
    monkeypatch.setattr(monitoring_service, "get_recent_stats", lambda hours=12: [])
    if stats_factory is not None:
        monkeypatch.setattr(monitoring_service, "get_system_stats", stats_factory)
    if save_handler is not None:
        monkeypatch.setattr(monitoring_service, "save_stat_entry", save_handler)


def test_monitoring_init_collects_once_and_uses_configured_interval(monkeypatch):
    save_spy = SaveSpy()

    patch_common_dependencies(
        monkeypatch,
        stats_factory=lambda: {"cpu": 11.0, "ram": 22.0},
        save_handler=save_spy,
    )

    service = monitoring_service.MonitoringService(background=False)
    assert service.timer.started_interval == monitoring_service.COLLECT_INTERVAL
    assert service.latest_stats["cpu"] == 11.0
    assert "timestamp" in service.latest_stats
    assert len(save_spy.calls) == 1


def test_collect_stats_failure_is_handled_without_crash(monkeypatch):
    patch_common_dependencies(
        monkeypatch,
        stats_factory=lambda: {"cpu": 1.0},
        save_handler=lambda _stats: None,
    )

    service = monitoring_service.MonitoringService(background=False)
    latest_before = service.latest_stats.copy()

    def raise_get_stats():
        raise RuntimeError("sensor backend failed")

    monkeypatch.setattr(monitoring_service, "get_system_stats", raise_get_stats)
    service.collect_stats()
    assert service.latest_stats == latest_before


def test_set_temperature_unit_normalizes_and_emits(monkeypatch): # test that setting temperature unit normalizes input and emits change signal
    patch_common_dependencies(
        monkeypatch,
        stats_factory=lambda: {"cpu": 1.0},
        save_handler=lambda _stats: None,
    )

    service = monitoring_service.MonitoringService(background=False)
    seen_units = []
    service.temp_unit_changed.connect(lambda unit: seen_units.append(unit))

    service.set_temperature_unit("f")
    service.set_temperature_unit("invalid")

    assert seen_units == ["F", "C"]
    assert service.get_temp_unit_label(degree_symbol=False) == "C"


def test_collect_stats_uses_typeerror_fallback_call_signature(monkeypatch):
    patch_common_dependencies(
        monkeypatch,
        save_handler=lambda _stats: None,
    )

    calls = {"count": 0}
    def get_stats_no_args():
        calls["count"] += 1
        return {"cpu": 42.0}

    monkeypatch.setattr(monitoring_service, "get_system_stats", get_stats_no_args)

    service = monitoring_service.MonitoringService(background=False)
    service.collect_stats()

    assert calls["count"] >= 2
    assert service.latest_stats["cpu"] == 42.0


def test_collect_stats_error_path_is_swallowed_with_logging(monkeypatch, capsys):
    patch_common_dependencies(
        monkeypatch,
        save_handler=lambda _stats: None,
    )
    monkeypatch.setattr(monitoring_service, "ENABLE_STATS_LOG", True)
    monkeypatch.setattr(monitoring_service, "get_system_stats", lambda *_args, **_kwargs: (_ for _ in ()).throw(RuntimeError("boom")))

    service = monitoring_service.MonitoringService(background=False)
    before = service.latest_stats.copy()
    service.collect_stats()
    after = service.latest_stats

    assert after == before
    assert "Monitoring collect failed" in capsys.readouterr().out


def test_temperature_accessors_and_formatting_cover_units(monkeypatch):
    patch_common_dependencies(
        monkeypatch,
        stats_factory=lambda *_args, **_kwargs: {"cpu": 1.0},
        save_handler=lambda _stats: None,
    )

    service = monitoring_service.MonitoringService(background=False)
    assert service.get_temperature_unit() == "C"
    assert service.convert_temperature(None) is None
    assert service.format_temperature(None) == "Unavailable"

    service.set_temperature_unit("F")
    assert service.get_temp_unit_label() == "°F"
    assert service.get_temp_unit_label(degree_symbol=False) == "F"
    assert round(service.convert_temperature(100), 1) == 212.0
    assert service.format_temperature(100, degree_symbol=False) == "212.0F"


def test_pause_resume_toggle_and_delete_all_data(monkeypatch):
    patch_common_dependencies(
        monkeypatch,
        stats_factory=lambda *_args, **_kwargs: {"cpu": 1.0},
        save_handler=lambda _stats: None,
    )

    clear_calls = {"count": 0}
    monkeypatch.setattr(
        monitoring_service,
        "clear_all_data",
        lambda: clear_calls.__setitem__("count", clear_calls["count"] + 1),
    )

    service = monitoring_service.MonitoringService(background=False)
    assert service.is_paused() is False

    service.pause_monitoring()
    assert service.is_paused() is True
    assert service.timer.stop_calls == 1

    before_stats = service.latest_stats.copy()
    service.collect_stats()
    assert service.latest_stats == before_stats

    service.toggle_monitoring()
    assert service.is_paused() is False
    assert service.timer.started_interval == monitoring_service.COLLECT_INTERVAL

    service.latest_stats = {"cpu": 99.0}
    service.delete_all_data()
    assert clear_calls["count"] == 1
    assert service.latest_stats == {}


def test_has_data_to_delete_uses_latest_stats_and_saved_data(monkeypatch):
    patch_common_dependencies(
        monkeypatch,
        stats_factory=lambda *_args, **_kwargs: {"cpu": 1.0},
        save_handler=lambda _stats: None,
    )

    service = monitoring_service.MonitoringService(background=False)
    service.latest_stats = {}

    monkeypatch.setattr(monitoring_service, "has_saved_data", lambda: False)
    assert service.has_data_to_delete() is False

    monkeypatch.setattr(monitoring_service, "has_saved_data", lambda: True)
    assert service.has_data_to_delete() is True

    service.latest_stats = {"cpu": 2.0}
    monkeypatch.setattr(monitoring_service, "has_saved_data", lambda: False)
    assert service.has_data_to_delete() is True
