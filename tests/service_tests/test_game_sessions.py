import os
import sqlite3
from datetime import datetime, timedelta

from app.services import game_sessions as gs
from app.services.telemetry_statistics import add_sample, merge_summaries


def test_game_detection_by_library_path_and_fullscreen_gpu_use():
    assert gs.is_game("Cyberpunk2077.exe", r"D:\SteamLibrary\steamapps\common\Cyberpunk 2077\bin\x64\Cyberpunk2077.exe", False, 5)
    assert gs.is_game("indie.exe", r"C:\Games\indie.exe", True, 60)
    assert not gs.is_game("indie.exe", r"C:\Games\indie.exe", True, 5)       # fullscreen but idle GPU
    assert not gs.is_game("indie.exe", r"C:\Games\indie.exe", False, 90)     # windowed, unknown folder
    assert not gs.is_game("chrome.exe", "", True, 90)                         # fullscreen video
    assert not gs.is_game("", "", True, 90)


def test_foreground_app_reports_name_only_and_never_raises():
    result = gs.foreground_app(80, window_reader=lambda: (os.getpid(), True))
    assert result["foreground_app"] and os.sep not in result["foreground_app"]
    assert gs.foreground_app(80, window_reader=lambda: (None, False)) == {"foreground_app": None, "game_active": 0}
    boom = lambda: (_ for _ in ()).throw(OSError("no desktop"))
    assert gs.foreground_app(80, window_reader=boom) == {"foreground_app": None, "game_active": 0}


def sample(cpu=30, core=99, gpu=40, app="game.exe", active=1):
    return {"cpu": cpu, "cpu_core_max": core, "gpu": gpu, "foreground_app": app, "game_active": active,
            "gpu_power_limited": 0, "gpu_thermal_limited": 0}


def test_sessions_start_end_and_short_sessions_are_dropped():
    tracker = gs.SessionTracker()
    for t in range(0, 300, 3):
        assert tracker.observe(t, sample()) is None
    finished = tracker.observe(400, sample(active=0, app="explorer.exe"))  # gap ends the session
    assert finished["app"] == "game.exe" and finished["summary"]["sample_count"] == 100
    headline = gs.describe(finished["summary"])
    assert headline["cpu_bound_share"] == 1.0 and headline["busiest_core_maxed_share"] == 1.0
    assert headline["gpu_power_limited_share"] == 0

    tracker.observe(500, sample())
    assert tracker.observe(510, sample(app="other.exe")) is None  # 10 s: too short to keep
    assert tracker.current["app"] == "other.exe"
    assert tracker.finish() is None


def test_sessions_persist_and_read_back_newest_first():
    conn = sqlite3.connect(":memory:")
    gs.initialize_history(conn)
    now = int(datetime.now().timestamp())
    for offset, app in ((-7200, "old.exe"), (-3600, "new.exe")):
        summary = {}
        add_sample(summary, now + offset, {"gpu_usage": 98, "cpu_usage": 40, "game_active": 1})
        gs.save_session(conn, {"app": app, "start_ts": now + offset, "last_ts": now + offset + 600, "summary": summary})
    gs.save_session(conn, None)
    rows = gs.read_sessions(datetime.now() - timedelta(days=1), datetime.now(), connection=conn)
    assert [row["app"] for row in rows] == ["new.exe", "old.exe"]
    assert rows[0]["minutes"] == 10 and rows[0]["headline"]["gpu_busy_share"] == 1.0
    assert gs.read_sessions(datetime.now(), datetime.now(), connection=sqlite3.connect(":memory:")) == []


def test_game_samples_get_their_own_mergeable_summary():
    a, b = {}, {}
    add_sample(a, 0, {"cpu_usage": 20, "gpu_usage": 99, "cpu_core_max": 50, "game_active": 1})
    add_sample(a, 3, {"cpu_usage": 90, "gpu_usage": 10, "cpu_core_max": 99, "game_active": 0})
    add_sample(b, 6, {"cpu_usage": 30, "gpu_usage": 40, "cpu_core_max": 98, "game_active": 1})
    merged = merge_summaries([a, b])
    assert merged["sample_count"] == 3 and merged["game"]["sample_count"] == 2
    assert merged["paired_load"]["core_busy_gpu_lower"] == 2
    game = gs.game_statistics(merged)
    assert game["samples"] == 2 and game["cpu_bound_share"] == 0.5 and game["gpu_bound_share"] == 0.5
    assert gs.game_statistics({"metrics": {}}) is None


def test_worker_records_game_session_and_saves_it_on_stop(monkeypatch, tmp_path):
    from app.services import monitoring_worker as module
    from app.services import database_service as db
    from app.services.telemetry_store import TelemetryStore
    path = tmp_path / "worker.sqlite"
    monkeypatch.setattr(db, "connect_sqlCipher", lambda: sqlite3.connect(path))
    monkeypatch.setattr(gs, "MIN_SESSION_SECONDS", 0)
    monkeypatch.setattr(module.system_service, "get_system_stats", lambda _s: {"cpu": 30, "gpu": 97, "cpu_core_max": 60})
    monkeypatch.setattr(module.system_service, "close_hardware", lambda: None)
    monkeypatch.setattr(module.game_sessions, "foreground_app", lambda _gpu: {"foreground_app": "game.exe", "game_active": 1})
    worker = module.MonitoringWorker(running=True, resources_enabled=False)
    worker.store = TelemetryStore(batch_size=module.DB_BATCH_SAMPLES)
    worker.store.initialize()
    worker.last_maintenance = datetime.now().date()
    for _ in range(3):
        worker.collect()
    worker.stop()
    conn = sqlite3.connect(path)
    assert conn.execute("SELECT app, sample_count FROM game_sessions").fetchone() == ("game.exe", 3)
    assert conn.execute("SELECT COUNT(*) FROM stats WHERE game_active = 1").fetchone()[0] == 3
    conn.close()
