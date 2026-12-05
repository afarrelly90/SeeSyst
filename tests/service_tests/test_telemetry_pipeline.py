import json
import sqlite3
from datetime import datetime, timedelta

import pytest

from app.services import database_service as db
from app.services.analysis_service import AnalysisService
from app.pages.analysis_page import DisplayUnits
from app.services.telemetry_statistics import add_sample, merge_summaries, percentile
from app.services.telemetry_store import TelemetryStore, read_analysis_buckets


@pytest.fixture
def store(monkeypatch, tmp_path):
    path = tmp_path / "integration.sqlite"
    monkeypatch.setattr(db, "connect_sqlCipher", lambda: sqlite3.connect(path))
    repository = TelemetryStore()
    repository.initialize()
    yield repository
    repository.close()


def test_peaks_counts_and_weighted_means_survive_chart_aggregation(store):
    now = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
    for index in range(100):
        store.save({"timestamp": now - timedelta(days=1) + timedelta(seconds=index * 3),
                    "cpu_temp": 45 if index else 95, "ram": 10})
    store.save({"timestamp": now, "cpu_temp": 45, "ram": 100})
    service = AnalysisService(DisplayUnits("C"))
    series = service.load_series("Last 7 days", "All Metrics")
    stats = service.series_info(series)
    assert stats["cpu_temp_peak"] == 95
    assert stats["ram_avg"] == pytest.approx(1100 / 101)
    assert series["statistics"]["sample_count"] == 101
    assert service.ai_payload(series, "Last 7 days", "All Metrics")["sample_count"] == 101
    assert service.measurement_rows(series)
    # Put both observations in one plot month even when today is month-end/start.
    points = [{**row, "ts": datetime(2026, 1, 15) + timedelta(days=index)}
              for index, row in enumerate(service.range_points("7d"))]
    plotted, _ = service.plot_points(points, "1y")
    assert plotted[0]["ram_usage"] == pytest.approx(1100 / 101)


def test_retention_preserves_statistics_after_raw_observations_are_removed(store, monkeypatch):
    monkeypatch.setattr(db, "RAW_RETENTION_DAYS", 7)
    monkeypatch.setattr(db, "RETENTION_DAYS", 365)
    old = datetime.now() - timedelta(days=40)
    store.save({"timestamp": old, "cpu_temp": 97, "ram": 91})
    store.maintain()
    assert store.connection.execute("SELECT COUNT(*) FROM stats").fetchone()[0] == 0
    summary = json.loads(store.connection.execute("SELECT summary FROM telemetry_rollups").fetchone()[0])
    assert summary["metrics"]["cpu_temp"]["max"] == 97
    assert store.connection.execute("SELECT COUNT(*) FROM daily_stats").fetchone()[0] == 1
    assert db.has_saved_data()


def test_paired_cpu_gpu_history_survives_raw_retention_and_does_not_invent_missing_pairs(store, monkeypatch):
    monkeypatch.setattr(db, "RAW_RETENTION_DAYS", 7)
    old = datetime.now() - timedelta(days=40)
    store.save({"timestamp": old, "cpu": 95, "gpu": 20})
    store.save({"timestamp": old + timedelta(seconds=3), "cpu": 20, "gpu": None})
    store.maintain()
    assert store.connection.execute("SELECT COUNT(*) FROM stats").fetchone()[0] == 0
    stored = json.loads(store.connection.execute("SELECT summary FROM telemetry_rollups").fetchone()[0])
    assert stored["sample_count"] == 2
    assert stored["paired_load"] == {"count": 1, "cpu_busy_gpu_lower": 1, "gpu_busy_cpu_lower": 0, "both_busy": 0}


def test_backfill_is_idempotent_and_retains_new_optional_measurements(store):
    now = datetime.now()
    db.save_stat_entry({"timestamp": now, "cpu": 30, "cpu_temp": 91, "gpu_memory_usage": 96,
                        "ram_available_bytes": 1024**3, "disk_write_bps": 1234})
    store.initialize()
    store.initialize()
    summaries = read_analysis_buckets(now.replace(hour=0, minute=0, second=0, microsecond=0), now + timedelta(hours=1))
    merged = merge_summaries(row["summary"] for row in summaries)
    assert merged["sample_count"] == 1
    assert merged["metrics"]["gpu_memory_usage"]["max"] == 96
    assert merged["metrics"]["ram_available_bytes"]["min"] == 1024**3
    assert merged["metrics"]["disk_write_bps"]["sum"] == 1234
    assert len(db.get_recent_stats()[0]) == 10  # Stable legacy tuple contract.


def test_failed_save_rolls_back_raw_and_summary_together(store, monkeypatch):
    monkeypatch.setattr(store, "_write_bucket", lambda *_: (_ for _ in ()).throw(RuntimeError("write failed")))
    with pytest.raises(RuntimeError, match="write failed"):
        store.save({"timestamp": datetime.now(), "cpu": 25})
    assert store.connection.execute("SELECT COUNT(*) FROM stats").fetchone()[0] == 0
    assert store.connection.execute("SELECT COUNT(*) FROM telemetry_rollups").fetchone()[0] == 0


def test_clear_deletes_retained_history_and_backfill_watermark(store):
    store.save({"timestamp": datetime.now(), "cpu": 25})
    store.clear()
    store.initialize()
    assert not db.has_saved_data()
    assert store.connection.execute("SELECT value FROM telemetry_metadata").fetchone()[0] == "0"


def test_missing_data_never_produces_a_healthy_assessment(store):
    service = AnalysisService(DisplayUnits("C"))
    series = service.load_series("Last 7 days", "All Metrics")
    assert not series["enough_data"]
    assert service.findings(series)[0]["confidence"] == "Insufficient data"
    store.save({"timestamp": datetime.now(), "cpu": 25})
    findings = service.findings(service.load_series("Last 7 days", "All Metrics"))
    assert any(f["title"] == "Unavailable sensors" for f in findings)
    assert any(f["title"] == "Partial observation" for f in findings)


def test_merge_preserves_percentile_distribution_without_averaging_percentiles():
    a, b = {}, {}
    for index in range(100):
        add_sample(a, index * 3, {"ram_usage": 10.2})
    add_sample(b, 400, {"ram_usage": 100})
    merged = merge_summaries([a, b])
    assert percentile(merged["metrics"]["ram_usage"]) == 11
    assert merged["metrics"]["ram_usage"]["max"] == 100
    assert a["metrics"]["ram_usage"]["count"] == 100


def test_invalid_samples_are_excluded_and_fahrenheit_statistics_convert_once():
    summary = add_sample({}, 100, {"cpu_temp": float("nan"), "ram_usage": float("inf")})
    add_sample(summary, 103, {"cpu_temp": 100, "ram_usage": 90})
    service = AnalysisService(DisplayUnits("F"))
    series = {"statistics": summary, "keys": ["cpu_temp", "ram_usage"], "coverage": .5}
    assert service.series_info(series)["cpu_temp_peak"] == 212
    assert "212.0" in service.measurement_rows(series)[0][3]
    assert any(f["severity"] == "critical" for f in service.findings(series))


def test_legacy_schema_migration_does_not_replace_existing_observations(monkeypatch):
    conn = sqlite3.connect(":memory:")
    conn.execute("CREATE TABLE stats (id INTEGER PRIMARY KEY, timestamp INTEGER, cpu_usage REAL, cpu_temp REAL, cpu_fan REAL, gpu_usage REAL, gpu_temp REAL, gpu_fan REAL, ram_usage REAL, disk_usage REAL)")
    conn.execute("INSERT INTO stats VALUES (1, 1700000000, 50, 98, NULL, NULL, NULL, NULL, 90, 40)")
    repository = TelemetryStore(conn)
    repository.initialize()
    assert conn.execute("SELECT cpu_temp FROM stats").fetchone()[0] == 98
    assert "disk_write_bps" in {row[1] for row in conn.execute("PRAGMA table_info(stats)")}
    assert json.loads(conn.execute("SELECT summary FROM telemetry_rollups").fetchone()[0])["metrics"]["cpu_temp"]["max"] == 98
    conn.close()


def test_daily_average_only_history_remains_visible_without_invented_peaks(store):
    date = (datetime.now() - timedelta(days=20)).strftime("%Y-%m-%d")
    store.connection.execute("INSERT INTO daily_stats (date, avg_cpu_temp, avg_ram_usage) VALUES (?, 60, 40)", (date,))
    store.connection.commit()
    service = AnalysisService(DisplayUnits("C"))
    series = service.load_series("Last 30 days", "All Metrics")
    assert series["legacy_days"] == 1
    assert series["points"][0]["cpu_temp"] == 60
    assert service.series_info(series)["cpu_temp_peak"] is None
    assert not series["enough_data"]
    assert "historical daily averages" in service.findings(series)[0]["evidence"]


def test_short_ranges_use_minute_detail_instead_of_one_hourly_point(store):
    now = datetime.now().replace(minute=0, second=0, microsecond=0)
    for minute in range(3):
        store.save({"timestamp": now + timedelta(minutes=minute), "cpu_temp": 45 + minute})
    series = AnalysisService(DisplayUnits("C")).load_series("This hour", "Thermals")
    assert len(series["points"]) == 3
    assert series["statistics"]["metrics"]["cpu_temp"]["max"] == 47


def test_weekly_comparison_uses_retained_rollups_after_last_weeks_raw_data_is_trimmed(store):
    now = datetime.now().replace(minute=0, second=0, microsecond=0)
    for day, memory in ((9, 40), (2, 60)):
        for index in range(120):
            store.save({"timestamp": now - timedelta(days=day) + timedelta(seconds=index * 3), "ram": memory})
    store.maintain()
    assert store.connection.execute("SELECT COUNT(*) FROM stats").fetchone()[0] == 120
    service = AnalysisService(DisplayUnits("C"))
    weekly = service.load_weekly_comparison(now)
    memory = next(row for row in service.weekly_rows({"weekly_comparison": weekly}) if row["key"] == "ram_usage")
    assert memory["current"] == 60
    assert memory["previous"] == 40
    assert memory["delta"] == 20
    assert "+20.0 points" in memory["change_text"]


def test_batched_store_commits_rows_and_summary_together(store, monkeypatch, tmp_path):
    batched = TelemetryStore(store.connection, batch_size=3)
    other = sqlite3.connect(tmp_path / "integration.sqlite")
    now = datetime.now().replace(minute=10, second=0, microsecond=0)
    batched.save({"timestamp": now, "cpu": 10, "cpu_core_max": 99, "gpu": 20, "game_active": 1})
    batched.save({"timestamp": now + timedelta(seconds=3), "cpu": 20})
    assert other.execute("SELECT COUNT(*) FROM stats").fetchone()[0] == 0  # not committed yet
    batched.save({"timestamp": now + timedelta(seconds=6), "cpu": 30})
    assert other.execute("SELECT COUNT(*) FROM stats").fetchone()[0] == 3
    summary = json.loads(other.execute("SELECT summary FROM telemetry_rollups").fetchone()[0])
    assert summary["sample_count"] == 3 and summary["game"]["sample_count"] == 1
    assert summary["paired_load"]["core_busy_gpu_lower"] == 1
    batched.save({"timestamp": now + timedelta(hours=1), "cpu": 40})  # new hour: pending batch is flushed
    batched.close()
    assert other.execute("SELECT COUNT(*) FROM telemetry_rollups").fetchone()[0] == 2
    assert other.execute("SELECT value FROM telemetry_metadata").fetchone()[0] == "4"
    other.close()


def test_batched_store_failure_discards_the_whole_batch(store, monkeypatch):
    batched = TelemetryStore(store.connection, batch_size=2)
    batched.save({"timestamp": datetime.now(), "cpu": 10})
    monkeypatch.setattr(batched, "_write_bucket", lambda *_: (_ for _ in ()).throw(RuntimeError("disk full")))
    with pytest.raises(RuntimeError):
        batched.save({"timestamp": datetime.now(), "cpu": 20})
    assert store.connection.execute("SELECT COUNT(*) FROM stats").fetchone()[0] == 0
    assert batched._summary is None and batched._pending == 0
