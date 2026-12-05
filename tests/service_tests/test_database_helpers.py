from datetime import datetime
import os
import types
import pytest

from app.services import database_service


def test_convert_to_epoch_accepts_datetime_input():
    dt = datetime(2026, 3, 13, 10, 30, 15)

    assert database_service.convert_to_epoch(dt) == int(dt.timestamp())


def test_convert_to_epoch_accepts_numeric_input():
    assert database_service.convert_to_epoch(1700000000) == 1700000000
    assert database_service.convert_to_epoch(1700000000.9) == 1700000000


def test_convert_to_epoch_parses_expected_string_format():
    text = "2026-03-13 10:30:15"
    expected = int(datetime(2026, 3, 13, 10, 30, 15).timestamp())

    assert database_service.convert_to_epoch(text) == expected


def test_convert_to_epoch_invalid_string_falls_back_to_current_time():
    before = int(datetime.now().timestamp())
    value = database_service.convert_to_epoch("not-a-date")
    after = int(datetime.now().timestamp())

    assert before <= value <= after


def test_day_range_returns_midnight_start_and_24h_span():
    dt = datetime(2026, 3, 13, 10, 30, 15)
    start, end = database_service.day_range(dt)

    expected_start = int(datetime(2026, 3, 13, 0, 0, 0).timestamp())
    assert start == expected_start
    assert end - start == 86400


class DummyCursor:
    def __init__(self, rows=None, row=None, lastrowid=0):
        self.rows = rows if rows is not None else []
        self.row = row
        self.lastrowid = lastrowid
        self.executions = []

    def execute(self, sql, params=None):
        self.executions.append((sql, params))
        return self

    def fetchall(self):
        return self.rows

    def fetchone(self):
        return self.row


class DummyConn:
    def __init__(self, cursor=None):
        self._cursor = cursor or DummyCursor()
        self.executions = []
        self.committed = False
        self.closed = False

    def cursor(self):
        return self._cursor

    def execute(self, sql, params=None):
        self.executions.append((sql, params))
        return self._cursor

    def commit(self):
        self.committed = True

    def close(self):
        self.closed = True


def test_save_stat_entry_maps_expected_fields_and_commits(monkeypatch):
    conn = DummyConn()
    monkeypatch.setattr(database_service, "connect_sqlCipher", lambda: conn)
    monkeypatch.setattr(database_service, "convert_to_epoch", lambda _ts: 123456)

    database_service.save_stat_entry(
        {
            "timestamp": "2026-01-01 01:02:03",
            "cpu": 20,
            "cpu_temp": 70,
            "fan_rpm": 1200,
            "gpu": 30,
            "gpu_temp": 65,
            "gpu_fan": 1100,
            "ram": 50,
            "disk": 40,
        }
    )

    assert conn.committed is True
    assert conn.closed is True
    assert len(conn.executions) == 1
    sql, params = conn.executions[0]
    assert "INSERT INTO stats" in sql
    assert params["timestamp"] == 123456
    assert params["cpu_usage"] == 20
    assert params["gpu_fan"] == 1100


def test_get_recent_stats_clamps_hours_and_returns_rows(monkeypatch):
    fixed_now = datetime(2026, 4, 14, 12, 0, 0)

    class FakeDateTime:
        @staticmethod
        def now():
            return fixed_now

    cursor = DummyCursor(rows=[("a",), ("b",)])
    conn = DummyConn(cursor=cursor)
    monkeypatch.setattr(database_service, "datetime", FakeDateTime)
    monkeypatch.setattr(database_service, "connect_sqlCipher", lambda: conn)

    result = database_service.get_recent_stats(hours=0)

    assert result == [("a",), ("b",)]
    assert conn.closed is True
    assert len(cursor.executions) == 1
    _sql, params = cursor.executions[0]
    expected_start = int(fixed_now.timestamp()) - 3600
    assert params == (expected_start,)


def test_update_daily_averages_uses_day_range_and_commits(monkeypatch):
    fixed_now = datetime(2026, 4, 14, 12, 0, 0)
    class FakeDateTime:
        @staticmethod
        def now():
            return fixed_now

    conn = DummyConn()
    monkeypatch.setattr(database_service, "datetime", FakeDateTime)
    monkeypatch.setattr(database_service, "day_range", lambda _dt: (100, 200))
    monkeypatch.setattr(database_service, "connect_sqlCipher", lambda: conn)

    database_service.update_daily_averages()

    assert conn.committed is True
    assert conn.closed is True
    assert len(conn.executions) == 1
    sql, params = conn.executions[0]
    assert "INSERT OR REPLACE INTO daily_stats" in sql
    assert params == ("2026-04-14", 100, 200)


def test_finalize_old_stats_runs_retention_cleanup_queries(monkeypatch):
    fixed_now = datetime(2026, 4, 14, 12, 0, 0)

    class FakeDateTime:
        @staticmethod
        def now():
            return fixed_now

    conn = DummyConn()
    monkeypatch.setattr(database_service, "RETENTION_DAYS", 30)
    monkeypatch.setattr(database_service, "datetime", FakeDateTime)
    monkeypatch.setattr(database_service, "day_range", lambda _dt: (111, 222))
    monkeypatch.setattr(database_service, "convert_to_epoch", lambda _dt: 333)
    monkeypatch.setattr(database_service, "connect_sqlCipher", lambda: conn)

    database_service.finalize_old_stats()

    assert conn.committed is True
    assert conn.closed is True
    assert len(conn.executions) == 10
    assert "INSERT OR IGNORE INTO daily_stats" in conn.executions[0][0]
    assert conn.executions[0][1] == (111,)
    assert "DELETE FROM stats" in conn.executions[1][0]
    assert conn.executions[1][1] == (111,)
    assert conn.executions[5][1] == ("2026-03-15",)
    assert all(params == ("333",) for _sql, params in conn.executions[6:9])
    assert "DELETE FROM game_sessions" in conn.executions[9][0]


def test_save_alert_history_defaults_and_returns_rowid(monkeypatch):
    cursor = DummyCursor(lastrowid=77)
    conn = DummyConn(cursor=cursor)
    monkeypatch.setattr(database_service, "connect_sqlCipher", lambda: conn)
    monkeypatch.setattr(database_service, "convert_to_epoch", lambda _ts: 222)

    row_id = database_service.save_alert_history(
        {"key": "cpu", "label": "CPU", "value": 90, "threshold": 80, "active_seconds": None, "unit": "%"},
        timestamp=datetime(2026, 4, 14, 9, 0, 0),
    )

    assert row_id == 77
    assert conn.committed is True
    assert conn.closed is True
    assert len(cursor.executions) == 1
    _sql, params = cursor.executions[0]
    assert params[0] == "222"
    assert params[3] == "warning"
    assert params[6] == 0


def test_save_analysis_report_history_normalizes_ai_flag(monkeypatch):
    cursor = DummyCursor(lastrowid=88)
    conn = DummyConn(cursor=cursor)
    monkeypatch.setattr(database_service, "connect_sqlCipher", lambda: conn)
    monkeypatch.setattr(database_service, "convert_to_epoch", lambda _ts: 999)

    row_id = database_service.save_analysis_report_history(
        "Last 24h",
        "CPU + RAM",
        "C:/tmp/r.txt",
        ai_included="non-empty-string",
        timestamp=datetime(2026, 4, 14, 8, 0, 0),
    )

    assert row_id == 88
    assert conn.committed is True
    assert conn.closed is True
    _sql, params = cursor.executions[0]
    assert params == ("999", "Last 24h", "CPU + RAM", "C:/tmp/r.txt", 1)


def test_history_getters_return_cursor_data(monkeypatch):
    cursor = DummyCursor(rows=[(1, "x")], row=(9, "t"))
    conn = DummyConn(cursor=cursor)
    monkeypatch.setattr(database_service, "connect_sqlCipher", lambda: conn)

    assert database_service.get_last_scan() == (9, "t")
    assert database_service.get_cleanup_history() == [(1, "x")]
    assert database_service.get_alert_history() == [(1, "x")]
    assert database_service.get_analysis_report_history() == [(1, "x")]


def test_get_db_key_reads_existing_encrypted_key(monkeypatch, tmp_path):
    key_file = tmp_path / "db.key"
    key_file.write_bytes(b"encrypted")

    monkeypatch.setattr(database_service, "KEY_FILE", str(key_file))
    monkeypatch.setattr(database_service, "dpapi_unprotect", lambda data: b"\x01\x02\x03")

    key = database_service.get_db_key()
    assert key == "010203"


def test_get_db_key_creates_and_writes_new_key(monkeypatch, tmp_path):
    key_file = tmp_path / "new_db.key"

    monkeypatch.setattr(database_service, "KEY_FILE", str(key_file))
    monkeypatch.setattr(database_service.os.path, "exists", lambda _path: False)
    monkeypatch.setattr(database_service.os, "urandom", lambda n: b"\x11" * n)
    monkeypatch.setattr(database_service, "dpapi_protect", lambda data: b"wrapped-" + data[:2])

    key = database_service.get_db_key()

    assert key.startswith("11")
    assert key_file.read_bytes() == b"wrapped-\x11\x11"


def test_connect_sqlcipher_preserves_database_when_master_query_fails(monkeypatch):
    class BrokenConn(DummyConn):
        def execute(self, sql, params=None):
            self.executions.append((sql, params))
            if "sqlite_master" in sql:
                raise RuntimeError("bad key")
            return self._cursor

    first = BrokenConn()
    second = DummyConn()
    connections = [first, second]

    def fake_connect(_path):
        return connections.pop(0)

    fake_sqlcipher = types.SimpleNamespace(connect=fake_connect)

    monkeypatch.setattr(database_service, "get_db_key", lambda: "abcd")
    monkeypatch.setattr(database_service, "DB_FILE", "C:/tmp/system_stats.db")
    monkeypatch.setattr(database_service.os.path, "exists", lambda path: path.endswith(".bak"))
    removed = []
    renamed = []
    monkeypatch.setattr(database_service.os, "remove", lambda path: removed.append(path))
    monkeypatch.setattr(database_service.os, "rename", lambda src, dst: renamed.append((src, dst)))
    monkeypatch.setitem(__import__("sys").modules, "sqlcipher3", fake_sqlcipher)

    with pytest.raises(RuntimeError, match="bad key"):
        database_service.connect_sqlCipher()
    assert first.closed is True
    assert removed == []
    assert renamed == []
    assert len(connections) == 1


def test_init_db_creates_schema_and_indexes(monkeypatch):
    conn = DummyConn()
    monkeypatch.setattr(database_service, "connect_sqlCipher", lambda: conn)

    database_service.init_db()

    assert conn.committed is True
    assert conn.closed is True
    assert len(conn.executions) >= 7
    assert any("CREATE TABLE IF NOT EXISTS stats" in sql for sql, _ in conn.executions)
    assert any("idx_stats_ts" in sql for sql, _ in conn.executions)


def test_cleanup_scan_and_update_deleted_paths(monkeypatch):
    cursor = DummyCursor(lastrowid=55)
    conn = DummyConn(cursor=cursor)
    monkeypatch.setattr(database_service, "connect_sqlCipher", lambda: conn)
    monkeypatch.setattr(database_service, "convert_to_epoch", lambda _ts: 123)

    row_id = database_service.save_cleanup_scan(datetime(2026, 4, 14, 10, 0, 0), "Temp, Logs", 5)
    database_service.update_cleanup_deleted(row_id, files_deleted=3, size_deleted=4096)

    assert row_id == 55
    assert conn.committed is True
    assert conn.closed is True
    assert len(cursor.executions) >= 1
    assert "INSERT INTO cleanup_history" in cursor.executions[0][0]
    assert cursor.executions[0][1][0] == "123"
    assert any("UPDATE cleanup_history" in sql for sql, _ in conn.executions)


def test_clear_all_data_deletes_tables_and_commits(monkeypatch):
    conn = DummyConn()
    monkeypatch.setattr(database_service, "connect_sqlCipher", lambda: conn)

    database_service.clear_all_data()

    assert conn.committed is True
    assert conn.closed is True
    assert [sql for sql, _ in conn.executions] == [
        "DELETE FROM telemetry_rollups",
        "DELETE FROM process_resource_hourly",
        "DELETE FROM process_resource_coverage",
        "DELETE FROM telemetry_metadata",
        "DELETE FROM game_sessions",
        "DELETE FROM stats",
        "DELETE FROM daily_stats",
        "DELETE FROM cleanup_history",
        "DELETE FROM alert_history",
        "DELETE FROM analysis_report_history",
    ]


def test_convert_to_epoch_none_uses_current_time():
    before = int(datetime.now().timestamp())
    value = database_service.convert_to_epoch(None)
    after = int(datetime.now().timestamp())

    assert before <= value <= after


def test_migrate_db_adds_only_missing_columns():
    conn = DummyConn(
        cursor=DummyCursor(
            rows=[
                (0, "date"),
                (1, "avg_cpu_usage"),
                (2, "avg_gpu_temp"),
            ]
        )
    )

    database_service.migrate_db(conn)

    alter_statements = [sql for sql, _ in conn.executions if "ALTER TABLE daily_stats" in sql]
    assert any("avg_cpu_temp" in sql for sql in alter_statements)
    assert any("avg_disk_usage" in sql for sql in alter_statements)
    assert not any("avg_cpu_usage" in sql for sql in alter_statements)
    assert not any("avg_gpu_temp" in sql for sql in alter_statements)


def test_getters_and_presence_checks_return_expected_rows(monkeypatch):
    cursor = DummyCursor(rows=[("row",)], row=(1,))
    conn = DummyConn(cursor=cursor)
    monkeypatch.setattr(database_service, "connect_sqlCipher", lambda: conn)
    monkeypatch.setattr(database_service, "day_range", lambda _dt: (100, 200))

    assert database_service.get_all_stats() == [("row",)]
    assert database_service.get_daily_averages() == [("row",)]

    cursor.row = (0,)
    assert database_service.has_saved_data() is False

    cursor.row = (3,)
    assert database_service.has_saved_data() is True

    cursor.row = (None,)
    assert database_service.has_saved_data() is False
