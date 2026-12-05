import json
import sqlite3
from datetime import datetime, timedelta
from types import SimpleNamespace

import pytest

from app.services import process_resources as resources
from app.services import database_service as db
from app.services.telemetry_store import TelemetryStore


def process(pid=10, name="app.exe", cpu=0, memory=1024, io=0, created=1):
    return SimpleNamespace(info=dict(pid=pid, name=name, create_time=created,
        cpu_times=SimpleNamespace(user=cpu, system=0), memory_info=SimpleNamespace(rss=memory),
        io_counters=SimpleNamespace(read_bytes=io, write_bytes=0)))


def sampler(rows):
    tick = [0]
    value = resources.ProcessSampler(iterator=lambda **_kwargs: iter(rows), clock=lambda: tick[0], epoch=lambda: 10000, cpu_count=4)
    return value, tick


def test_cpu_and_io_are_nonblocking_deltas_and_group_instances_by_basename():
    rows = [process(name="APP.exe"), process(11, "app.exe")]
    value, tick = sampler(rows)
    first = value.collect()
    assert first["duration"] == 0
    assert first["by_metric"]["cpu"] == []
    assert first["by_metric"]["memory"][0]["memory_bytes"] == 2048
    rows[:] = [process(name="APP.exe", cpu=15, io=1500), process(11, "app.exe", cpu=15, io=1500)]
    tick[0] = 15
    result = value.collect()
    app = result["by_metric"]["cpu"][0]
    assert app["cpu_percent"] == 50  # 30 CPU seconds / 15 wall seconds / 4 CPUs.
    assert app["io_bps"] == 200
    assert app["instances"] == 2
    assert result["duration"] == 15
    assert set(app) == {"name", "instances", "cpu_percent", "memory_bytes", "io_bps"}


def test_pid_reuse_counter_resets_and_long_gaps_never_create_fake_cpu_spikes():
    rows = [process(cpu=100, io=10000)]
    value, tick = sampler(rows)
    value.collect()
    rows[:] = [process(cpu=500, created=2)]
    tick[0] = 15
    assert value.collect()["by_metric"]["cpu"] == []
    rows[:] = [process(cpu=1, created=2)]
    tick[0] = 30
    assert value.collect()["by_metric"]["cpu"] == []
    rows[:] = [process(cpu=1000, created=2)]
    tick[0] = 1000
    gap = value.collect()
    assert gap["duration"] == 0
    assert gap["by_metric"]["cpu"] == []
    assert len(value.previous) == 1
    value.reset()
    assert not value.previous


def test_missing_fields_are_unknown_and_process_scan_and_output_are_bounded(monkeypatch):
    rows = [process(i + 1, f"app{i}.exe", memory=i + 1) for i in range(20)]
    rows[0].info["memory_info"] = None
    monkeypatch.setattr(resources, "MAX_PROCESSES", 10)
    value, _tick = sampler(rows)
    result = value.collect()
    assert result["scanned"] == 10
    assert result["capped"]
    assert len(result["by_metric"]["memory"]) == 5
    assert result["unavailable"] == 1
    assert len(value.previous) == 10


def test_inaccessible_processes_are_skipped_before_expensive_stats_reads():
    process = SimpleNamespace(pid=10, as_dict=lambda **_kwargs: pytest.fail("Must not run permission fallbacks"))
    value, _tick = sampler([process])
    value.queryable = lambda _pid: False
    result = value.collect()
    assert result["unavailable"] == 1
    assert all(not rows for rows in result["by_metric"].values())


def test_process_names_are_cached_only_for_the_same_pid_creation_identity():
    names = []
    info = process().info
    info.pop("name")
    fake = SimpleNamespace(pid=10, as_dict=lambda **_kwargs: info, name=lambda: names.append(True) or "app.exe")
    value, tick = sampler([fake])
    value.collect()
    tick[0] = 15
    value.collect()
    assert names == [True]
    info["create_time"] = 2
    tick[0] = 30
    value.collect()
    assert names == [True, True]


@pytest.fixture
def store(tmp_path, monkeypatch):
    path = tmp_path / "resources.sqlite"
    monkeypatch.setattr(db, "connect_sqlCipher", lambda: sqlite3.connect(path))
    value = TelemetryStore()
    value.initialize()
    yield value
    value.close()


def snapshot(timestamp, value=10, duration=15, name="app.exe"):
    return dict(timestamp=timestamp, duration=duration, by_metric={"cpu": [dict(name=name, cpu_percent=value)]})


def test_hourly_history_uses_duration_weighting_and_records_temporal_matches(store):
    now = datetime.now().replace(minute=0, second=0, microsecond=0)
    resources.save_snapshot(store.connection, snapshot(now.timestamp(), value=10), {"cpu": 95, "cpu_temp": 90})
    resources.save_snapshot(store.connection, snapshot(now.timestamp()+15, value=40, duration=5), {"cpu": 20})
    model = resources.read_history(now, now + timedelta(hours=1))
    app = model["by_metric"]["cpu"][0]
    assert app["average"] == 17.5
    assert app["peak"] == 40
    assert app["samples"] == 2
    assert app["busy_samples"] == app["hot_samples"] == 1
    assert model["observed_seconds"] == 20
    assert model["samples"] == 2
    assert "pid" not in json.dumps(model)


def test_history_caps_app_names_per_hour_and_never_stores_process_paths(store):
    now = datetime.now().replace(minute=0, second=0, microsecond=0)
    for index in range(50):
        resources.save_snapshot(store.connection, snapshot(now.timestamp(), value=index + 1, name=f"C:/private/folder/app{index}.exe"), {})
    assert store.connection.execute("SELECT COUNT(*) FROM process_resource_hourly").fetchone()[0] == resources.HOUR_LIMIT
    names = [row[0] for row in store.connection.execute("SELECT name FROM process_resource_hourly")]
    assert all("/" not in name and "private" not in name for name in names)
    assert resources.read_history(now, now + timedelta(hours=1))["by_metric"]["cpu"][0]["name"] == "app49.exe"


def test_resource_history_retention_and_delete_all_data_cover_both_tables(store):
    now = datetime.now().replace(minute=0, second=0, microsecond=0)
    resources.save_snapshot(store.connection, snapshot((now-timedelta(days=40)).timestamp()), {})
    resources.save_snapshot(store.connection, snapshot(now.timestamp()), {})
    store.maintain()
    assert store.connection.execute("SELECT COUNT(*) FROM process_resource_hourly").fetchone()[0] == 1
    assert store.connection.execute("SELECT COUNT(*) FROM process_resource_coverage").fetchone()[0] == 1
    assert db.has_saved_data()
    store.clear()
    assert store.connection.execute("SELECT COUNT(*) FROM process_resource_hourly").fetchone()[0] == 0
    assert store.connection.execute("SELECT COUNT(*) FROM process_resource_coverage").fetchone()[0] == 0
    assert not db.has_saved_data()


def test_absent_resource_history_is_not_invented_for_legacy_observations(store):
    now = datetime.now()
    result = resources.read_history(now-timedelta(days=7), now+timedelta(hours=1))
    assert result["samples"] == 0
    assert all(not rows for rows in result["by_metric"].values())


def test_worker_samples_apps_at_lower_frequency_and_matches_high_readings_between_snapshots(monkeypatch):
    from app.services.monitoring_worker import MonitoringWorker
    from app.services import monitoring_worker as module
    connection = sqlite3.connect(":memory:")
    resources.initialize_history(connection)
    tick, current_cpu = [0], [5]
    monkeypatch.setattr(module.time, "monotonic", lambda: tick[0])
    monkeypatch.setattr(module.system_service, "get_system_stats", lambda _snapshot: {"cpu": current_cpu[0]})
    worker = MonitoringWorker(running=True)
    hardware, sampled = [], []
    worker.store = SimpleNamespace(connection=connection, save=hardware.append, flush=lambda: None)
    worker.last_maintenance = datetime.now().date()
    def collect():
        sampled.append(True)
        return snapshot(datetime.now().timestamp(), duration=0 if len(sampled) == 1 else 15)
    worker.process_sampler.collect = collect
    for second, cpu in ((0, 5), (3, 95), (6, 5), (15, 5)):
        tick[0], current_cpu[0] = second, cpu
        worker.collect()
    assert len(hardware) == 4
    assert len(sampled) == 2
    assert connection.execute("SELECT samples,busy_samples FROM process_resource_hourly").fetchone() == (1, 1)
    connection.close()
