# app/services/database_service.py
# service to handle database operations for system stats
import os
import sys
import ctypes
import ctypes.wintypes
from datetime import datetime, timedelta
from platformdirs import user_data_dir
from app.services.telemetry_statistics import EXTRA_COLUMNS

BASE_DIR = os.path.dirname(os.path.abspath(__file__))  # app/services
PROJECT_ROOT = os.path.abspath(os.path.join(BASE_DIR, "..", ".."))

# Historical summaries and events are retained independently of raw observations.
try:
    RETENTION_DAYS = max(1, int(os.environ.get("SEESYST_RETENTION_DAYS", "365")))
except (TypeError, ValueError):
    RETENTION_DAYS = 365

try:
    RAW_RETENTION_DAYS = max(1, int(os.environ.get("SEESYST_RAW_RETENTION_DAYS", "7")))
except (TypeError, ValueError):
    RAW_RETENTION_DAYS = 7


APP_NAME = "SeeSyst"
APP_AUTHOR = "SeeSyst"

# determine data directory based on whether running as script or packaged exe
if getattr(sys, "frozen", False):
    DATA_DIR = user_data_dir(APP_NAME, APP_AUTHOR)
else:
    DATA_DIR = os.path.join(PROJECT_ROOT, "data")

os.makedirs(DATA_DIR, exist_ok=True)
DB_FILE = os.path.join(DATA_DIR, "system_stats.db")
KEY_FILE = os.path.join(DATA_DIR, "db.key")


# windows dpapi encryption helpers for transparently encrypting the database key on disk
class BLOB(ctypes.Structure): # matches Windows API DATA_BLOB structure
    _fields_ = [
        ("cbData", ctypes.wintypes.DWORD),
        ("pbData", ctypes.POINTER(ctypes.c_char)),
    ]


def dpapi_protect(data:bytes):
    # create a mutable buffer from the input bytes
    buf = (ctypes.c_char * len(data))(*data) # same as char[] buf = data in C
    blob_in = BLOB(len(data), buf)
    blob_out = BLOB()
    if not ctypes.windll.crypt32.CryptProtectData(
        ctypes.byref(blob_in), None, None, None, None, 0, ctypes.byref(blob_out) # pass the input blob and get the output blob with encrypted data
    ):
        raise OSError("CryptProtectData failed")
    result = bytes(ctypes.string_at(blob_out.pbData, blob_out.cbData))
    ctypes.windll.kernel32.LocalFree(blob_out.pbData) # free the memory allocated by Cryptprotectdata
    return result


def dpapi_unprotect(data:bytes):
    # create a mutable buffer from the input bytes
    buf = (ctypes.c_char * len(data)) (*data)
    blob_in = BLOB(len(data), buf)  # same as char[] buf = data in C
    blob_out = BLOB()
    if not ctypes.windll.crypt32.CryptUnprotectData(
        ctypes.byref(blob_in), None, None, None, None, 0, ctypes.byref(blob_out)
    ):
        raise OSError("CryptUnprotectData failed - wrong user or machine")
    result = bytes(ctypes.string_at(blob_out.pbData, blob_out.cbData))
    ctypes.windll.kernel32.LocalFree(blob_out.pbData)
    return result


def get_db_key():
    if os.path.exists(KEY_FILE):
        with open(KEY_FILE, "rb") as f:
            return dpapi_unprotect(f.read()).hex() # return hex string for sqlcipher key

    raw = os.urandom(32) # 256-bit random key
    with open(KEY_FILE, "wb") as f:
        f.write(dpapi_protect(raw)) # store encrypted on disk, but return raw hex string for sqlcipher key
    return raw.hex()


class DatabaseOpenError(RuntimeError):
    """An encrypted database could not be opened; no recovery mutation occurred."""


def connect_sqlCipher():
    import sqlcipher3
    conn = None
    try:
        conn = sqlcipher3.connect(DB_FILE)
        key = get_db_key()
        conn.execute(f"PRAGMA key=\"x'{key}'\"")
        conn.execute("PRAGMA busy_timeout=5000")
        conn.execute("SELECT count(*) FROM sqlite_master").fetchone()
    except Exception as exc:
        if conn is not None:
            conn.close()
        # Never rename or overwrite a user's database on an ambiguous open error.
        raise DatabaseOpenError(f"Could not open the encrypted telemetry database: {exc}") from exc
    return conn


def migrate_db(conn):
    # fix for older installs not having the new columns but still having daily_stats causing an error
    cursor = conn.execute("PRAGMA table_info(daily_stats)")
    columns = {row[1] for row in cursor.fetchall()}
    if "avg_cpu_usage" not in columns:
        conn.execute("ALTER TABLE daily_stats ADD COLUMN avg_cpu_usage REAL")
    if "avg_cpu_temp" not in columns:
        conn.execute("ALTER TABLE daily_stats ADD COLUMN avg_cpu_temp REAL")
    if "avg_cpu_fan" not in columns:
        conn.execute("ALTER TABLE daily_stats ADD COLUMN avg_cpu_fan REAL")
    if "avg_gpu_usage" not in columns:
        conn.execute("ALTER TABLE daily_stats ADD COLUMN avg_gpu_usage REAL")
    if "avg_gpu_temp" not in columns:
        conn.execute("ALTER TABLE daily_stats ADD COLUMN avg_gpu_temp REAL")
    if "avg_gpu_fan" not in columns:
        conn.execute("ALTER TABLE daily_stats ADD COLUMN avg_gpu_fan REAL")
    if "avg_ram_usage" not in columns:
        conn.execute("ALTER TABLE daily_stats ADD COLUMN avg_ram_usage REAL")
    if "avg_disk_usage" not in columns:
        conn.execute("ALTER TABLE daily_stats ADD COLUMN avg_disk_usage REAL")


# schema setup and data access functions
def init_db(connection=None):
    conn = connection if connection is not None else connect_sqlCipher()
    try:
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("""
            CREATE TABLE IF NOT EXISTS stats (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp  INTEGER,
            cpu_usage  REAL,
            cpu_temp   REAL,
            cpu_fan    REAL,
            gpu_usage  REAL,
            gpu_temp   REAL,
            gpu_fan    REAL,
            ram_usage  REAL,
            disk_usage REAL
            )
        """)
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_stats_ts ON stats (timestamp)"
        )
        # daily rollup, keeps long term trend data after raw rows are purged
        conn.execute("""
            CREATE TABLE IF NOT EXISTS daily_stats (
                id             INTEGER PRIMARY KEY AUTOINCREMENT,
                date           TEXT UNIQUE,
                avg_cpu_usage  REAL,
                avg_cpu_temp   REAL,
                avg_cpu_fan    REAL,
                avg_gpu_usage  REAL,
                avg_gpu_temp   REAL,
                avg_gpu_fan    REAL,
                avg_ram_usage  REAL,
                avg_disk_usage REAL
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS cleanup_history (
                id            INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp     TEXT,
                targets       TEXT,
                files_found   INTEGER,
                files_deleted INTEGER,
                size_deleted  INTEGER
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS alert_history (
            id             INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp      TEXT,
            metric_key     TEXT,
            metric_label   TEXT,
            severity       TEXT,
            value          REAL,
            threshold      REAL,
            active_seconds INTEGER,
            unit           TEXT
            )
        """)
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_alert_history_ts ON alert_history (timestamp)"
        )
        conn.execute("""
            CREATE TABLE IF NOT EXISTS analysis_report_history (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp   TEXT,
                range_text  TEXT,
                metric_text TEXT,
                file_path   TEXT,
                ai_included INTEGER
            )
        """)
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_analysis_report_history_ts ON analysis_report_history (timestamp)"
        )
        migrate_db(conn)
        columns = {row[1] for row in conn.execute("PRAGMA table_info(stats)").fetchall()}
        for column in EXTRA_COLUMNS:
            if column not in columns:
                conn.execute(f"ALTER TABLE stats ADD COLUMN {column} REAL")
        conn.execute("CREATE TABLE IF NOT EXISTS telemetry_rollups (bucket INTEGER PRIMARY KEY, summary TEXT NOT NULL)")
        conn.execute("CREATE TABLE IF NOT EXISTS telemetry_metadata (name TEXT PRIMARY KEY, value TEXT NOT NULL)")
        from app.services.process_resources import initialize_history
        initialize_history(conn)
        from app.services import game_sessions
        game_sessions.initialize_history(conn)
        conn.commit()
    finally:
        if connection is None:
            conn.close()


# helpers
def convert_to_epoch(ts):
    if ts is None:
        return int(datetime.now().timestamp())
    if isinstance(ts, datetime):
        return int(ts.timestamp())
    if isinstance(ts, (int, float)):
        return int(ts)
    try:
        return int(datetime.strptime(str(ts), "%Y-%m-%d %H:%M:%S").timestamp())
    except ValueError:
        return int(datetime.now().timestamp())


def day_range(dt):
    start = int(dt.replace(hour=0, minute=0, second=0, microsecond=0).timestamp())
    return start, int((dt.replace(hour=0, minute=0, second=0, microsecond=0) + timedelta(days=1)).timestamp())


def save_stat_entry(stats, connection=None):
    to_save = {
        "timestamp":  convert_to_epoch(stats.get("timestamp")),
        "cpu_usage":  stats.get("cpu"),
        "cpu_temp":   stats.get("cpu_temp"),
        "cpu_fan":    stats.get("fan_rpm"),
        "gpu_usage":  stats.get("gpu"),
        "gpu_temp":   stats.get("gpu_temp"),
        "gpu_fan":    stats.get("gpu_fan"),
        "ram_usage":  stats.get("ram"),
        "disk_usage": stats.get("disk"),
    }
    to_save.update({column: stats.get(column) for column in EXTRA_COLUMNS})
    conn = connection if connection is not None else connect_sqlCipher()
    try:
        columns = ", ".join(to_save)
        placeholders = ", ".join(":" + column for column in to_save)
        cursor = conn.execute(f"INSERT INTO stats ({columns}) VALUES ({placeholders})", to_save)
        if connection is None:
            conn.commit()
        return cursor.lastrowid
    finally:
        if connection is None:
            conn.close()


def get_all_stats():
    conn = connect_sqlCipher()
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT id, timestamp, cpu_usage, cpu_temp, cpu_fan, gpu_usage, gpu_temp, gpu_fan, ram_usage, disk_usage FROM stats ORDER BY timestamp")
        return cursor.fetchall()
    finally:
        conn.close()


def get_recent_stats(hours=24):
    now_epoch = int(datetime.now().timestamp())
    safe_hours = max(1, int(hours))
    start_epoch = now_epoch - (safe_hours * 3600)
    conn = connect_sqlCipher()
    try:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT id, timestamp, cpu_usage, cpu_temp, cpu_fan, gpu_usage, gpu_temp, gpu_fan, ram_usage, disk_usage FROM stats WHERE timestamp >= ? ORDER BY timestamp",
            (start_epoch,),
        )
        return cursor.fetchall()
    finally:
        conn.close()



def update_daily_averages():
    now = datetime.now()
    today_str = now.strftime("%Y-%m-%d")
    day_start, day_end = day_range(now)
    conn = connect_sqlCipher()
    try:
        conn.execute("""
            INSERT OR REPLACE INTO daily_stats (
                date, avg_cpu_usage, avg_cpu_temp, avg_cpu_fan,
                avg_gpu_usage, avg_gpu_temp, avg_gpu_fan,
                avg_ram_usage, avg_disk_usage
            )
            SELECT ?, AVG(cpu_usage), AVG(cpu_temp), AVG(cpu_fan),
                   AVG(gpu_usage), AVG(gpu_temp), AVG(gpu_fan),
                   AVG(ram_usage), AVG(disk_usage)
            FROM stats
            WHERE timestamp >= ? AND timestamp < ?
        """, (today_str, day_start, day_end))
        conn.commit()
    finally:
        conn.close()


def get_daily_averages():
    conn = connect_sqlCipher()
    try:
        cursor = conn.cursor()
        cursor.execute("""
             SELECT date, avg_cpu_usage, avg_cpu_temp, avg_gpu_usage, avg_gpu_temp,
                 avg_cpu_fan, avg_gpu_fan,
                   avg_ram_usage, avg_disk_usage
            FROM daily_stats
            ORDER BY date
        """)
        return cursor.fetchall()
    finally:
        conn.close()


def finalize_old_stats(connection=None):
    cutoff, _ = day_range(datetime.now() - timedelta(days=min(RAW_RETENTION_DAYS, RETENTION_DAYS)))
    now = datetime.now()
    daily_cutoff = (now - timedelta(days=RETENTION_DAYS)).strftime("%Y-%m-%d")
    cleanup_alert_cutoff = str(convert_to_epoch(now - timedelta(days=RETENTION_DAYS)))

    conn = connection if connection is not None else connect_sqlCipher()
    try:
        # Summarise any past days not yet represented in daily_stats
        conn.execute("""
            INSERT OR IGNORE INTO daily_stats (
                date, avg_cpu_usage, avg_cpu_temp, avg_cpu_fan,
                avg_gpu_usage, avg_gpu_temp, avg_gpu_fan,
                avg_ram_usage, avg_disk_usage
            )
            SELECT
                DATE(timestamp, 'unixepoch', 'localtime'),
                AVG(cpu_usage), AVG(cpu_temp), AVG(cpu_fan),
                AVG(gpu_usage), AVG(gpu_temp), AVG(gpu_fan),
                AVG(ram_usage), AVG(disk_usage)
            FROM stats
            WHERE timestamp < ?
            GROUP BY DATE(timestamp, 'unixepoch', 'localtime')
        """, (cutoff,))
        # delete the old summarised raw rows
        conn.execute("DELETE FROM stats WHERE timestamp < ?", (cutoff,))

        conn.execute("DELETE FROM telemetry_rollups WHERE bucket < ?", (int((now - timedelta(days=RETENTION_DAYS)).timestamp()) // 3600 * 3600,))
        process_cutoff = (int((now - timedelta(days=min(RETENTION_DAYS, 30))).timestamp()) + 3599) // 3600 * 3600
        conn.execute("DELETE FROM process_resource_hourly WHERE bucket < ?", (process_cutoff,))
        conn.execute("DELETE FROM process_resource_coverage WHERE bucket < ?", (process_cutoff,))

        # apply retention to other tables
        conn.execute("DELETE FROM daily_stats WHERE date < ?", (daily_cutoff,))
        conn.execute("DELETE FROM cleanup_history WHERE timestamp < ?", (cleanup_alert_cutoff,))
        conn.execute("DELETE FROM alert_history WHERE timestamp < ?", (cleanup_alert_cutoff,))
        conn.execute("DELETE FROM analysis_report_history WHERE timestamp < ?", (cleanup_alert_cutoff,))
        conn.execute("DELETE FROM game_sessions WHERE start_ts < ?", (int((now - timedelta(days=RETENTION_DAYS)).timestamp()),))
        conn.commit()
    finally:
        if connection is None:
            conn.close()


# cleanup data
def save_cleanup_scan(timestamp, targets, files_found):
    epoch_ts = str(convert_to_epoch(timestamp))
    conn = connect_sqlCipher()
    try:
        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT INTO cleanup_history (
                timestamp, targets, files_found, files_deleted, size_deleted
            ) VALUES (?, ?, ?, 0, 0)
            """,
            (epoch_ts, targets, files_found),
        )
        conn.commit()
        return cursor.lastrowid
    finally:
        conn.close()


def update_cleanup_deleted(scan_id, files_deleted, size_deleted):
    conn = connect_sqlCipher()
    try:
        conn.execute(
            """
            UPDATE cleanup_history
            SET files_deleted = ?, size_deleted = ?
            WHERE id = ?
            """,
            (files_deleted, size_deleted, scan_id),
        )
        conn.commit()
    finally:
        conn.close()


def get_last_scan():
    conn = connect_sqlCipher()
    try:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT id, timestamp
            FROM cleanup_history
            ORDER BY id DESC
            LIMIT 1
            """
        )
        return cursor.fetchone()
    finally:
        conn.close()


def get_cleanup_history():
    conn = connect_sqlCipher()
    try:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT id, timestamp, targets, files_found, files_deleted, size_deleted
            FROM cleanup_history
            ORDER BY id DESC
            """
        )
        return cursor.fetchall()
    finally:
        conn.close()


def save_alert_history(event, timestamp=None):
    epoch_ts = str(convert_to_epoch(timestamp or datetime.now()))
    conn = connect_sqlCipher()
    try:
        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT INTO alert_history (
                timestamp, metric_key, metric_label, severity,
                value, threshold, active_seconds, unit
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                epoch_ts,
                event.get("key"),
                event.get("label"),
                event.get("severity", "warning"),
                event.get("value"),
                event.get("threshold"),
                int(event.get("active_seconds") or 0),
                event.get("unit"),
            ),
        )
        conn.commit()
        return cursor.lastrowid
    finally:
        conn.close()


def get_alert_history():
    conn = connect_sqlCipher()
    try:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT id, timestamp, metric_key, metric_label, severity,
                   value, threshold, active_seconds, unit
            FROM alert_history
            ORDER BY id DESC
            """
        )
        return cursor.fetchall()
    finally:
        conn.close()


def save_analysis_report_history(range_text, metric_text, file_path, ai_included, timestamp=None):
    epoch_ts = str(convert_to_epoch(timestamp or datetime.now()))
    conn = connect_sqlCipher()
    try:
        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT INTO analysis_report_history (
                timestamp, range_text, metric_text, file_path, ai_included
            ) VALUES (?, ?, ?, ?, ?)
            """,
            (
                epoch_ts,
                range_text,
                metric_text,
                file_path,
                int(bool(ai_included)),
            ),
        )
        conn.commit()
        return cursor.lastrowid
    finally:
        conn.close()


def get_analysis_report_history():
    conn = connect_sqlCipher()
    try:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT id, timestamp, range_text, metric_text, file_path, ai_included
            FROM analysis_report_history
            ORDER BY id DESC
            """
        )
        return cursor.fetchall()
    finally:
        conn.close()


def has_saved_data():
    conn = connect_sqlCipher()
    try:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT (
                (SELECT COUNT(*) FROM stats) +
                (SELECT COUNT(*) FROM daily_stats) +
                (SELECT COUNT(*) FROM telemetry_rollups) +
                (SELECT COUNT(*) FROM process_resource_hourly) +
                (SELECT COUNT(*) FROM cleanup_history) +
                (SELECT COUNT(*) FROM alert_history) +
                (SELECT COUNT(*) FROM analysis_report_history)
            )
            """
        )
        row = cursor.fetchone()
        total_rows = int(row[0]) if row and row[0] is not None else 0
        return total_rows > 0
    finally:
        conn.close()


def clear_all_data(connection=None):
    conn = connection if connection is not None else connect_sqlCipher()
    try:
        conn.execute("DELETE FROM telemetry_rollups")
        conn.execute("DELETE FROM process_resource_hourly")
        conn.execute("DELETE FROM process_resource_coverage")
        conn.execute("DELETE FROM telemetry_metadata")
        conn.execute("DELETE FROM game_sessions")
        conn.execute("DELETE FROM stats")
        conn.execute("DELETE FROM daily_stats")
        conn.execute("DELETE FROM cleanup_history")
        conn.execute("DELETE FROM alert_history")
        conn.execute("DELETE FROM analysis_report_history")
        conn.commit()
    finally:
        if connection is None:
            conn.close()
