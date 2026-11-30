"""Bounded process sampling and encrypted, hourly top-app history.

Only process basenames and numeric measurements are retained. PID/create-time
identities exist in memory solely to avoid attributing a reused PID's counters.
"""
import math
import ntpath
import os
import time

import psutil

INTERVAL = 15
TOP_COUNT = 5
HOUR_LIMIT = 20  # Per metric: at most 60 rows per hour, 43,200 over 30 days.
HISTORY_DAYS = 30
MAX_PROCESSES = 4096
ENABLED_KEY = "monitoring/process_resources_enabled"
METRICS = ("cpu", "memory", "io")
FIELDS = {"cpu": "cpu_percent", "memory": "memory_bytes", "io": "io_bps"}
ATTRS = ["pid", "create_time", "cpu_times", "memory_info", "io_counters"]


def windows_query_probe():
    # psutil's Windows permission fallbacks can enumerate all processes for
    # each protected PID. Skip inaccessible apps before those expensive reads.
    # This only opens/closes a query handle; it never reads process memory.
    import ctypes
    from ctypes import wintypes
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    kernel.OpenProcess.restype = wintypes.HANDLE
    kernel.CloseHandle.argtypes = [wintypes.HANDLE]
    kernel.CloseHandle.restype = wintypes.BOOL
    def allowed(pid):
        handle = kernel.OpenProcess(0x0400 | 0x0010, False, pid)
        if not handle:
            return False
        kernel.CloseHandle(handle)
        return True
    return allowed


def number(value):
    return isinstance(value, (int, float)) and math.isfinite(value) and value >= 0


def safe_name(value):
    return "".join(char for char in ntpath.basename(str(value or "")) if char.isprintable()).strip()[:96].casefold()


class ProcessSampler:
    def __init__(self, iterator=None, clock=None, epoch=None, cpu_count=None):
        self.iterator = iterator or psutil.process_iter
        self.clock = clock or time.monotonic
        self.epoch = epoch or time.time
        self.cpu_count = max(1, cpu_count or psutil.cpu_count() or 1)
        self.queryable = windows_query_probe() if os.name == "nt" and iterator is None else None
        self.reset()

    def reset(self):
        self.previous = {}
        self.last_tick = None

    def collect(self):
        tick = self.clock()
        elapsed = tick - self.last_tick if self.last_tick is not None else 0
        rates_valid = 0 < elapsed <= INTERVAL * 3
        previous, current, groups = self.previous, {}, {}
        unavailable, scanned = 0, 0
        # psutil 6+ caches Process objects without checking PID reuse. Fresh
        # objects ensure create_time is re-read, while each as_dict uses oneshot.
        clear_cache = getattr(self.iterator, "cache_clear", None)
        if clear_cache:
            clear_cache()
        for index, process in enumerate(self.iterator()):
            if index >= MAX_PROCESSES:
                break
            scanned += 1
            try:
                if self.queryable is not None and not self.queryable(process.pid):
                    unavailable += 1
                    continue
                info = process.info if isinstance(getattr(process, "info", None), dict) else process.as_dict(attrs=ATTRS, ad_value=None)
                still_running = getattr(process, "is_running", None)
                if still_running is not None and not still_running():
                    unavailable += 1
                    continue
                pid, created = info.get("pid"), info.get("create_time")
                identity = (pid, created) if number(created) else None
                cached = previous.get(identity) if identity is not None else None
                # Process image names do not change while a Windows process
                # lives. Cache only by fresh PID/create-time identity to avoid
                # repeated image-path queries, without storing the image path.
                name = cached[2] if cached else safe_name(info.get("name") or process.name())
                if not name or not pid:
                    unavailable += 1
                    continue
                cpu = info.get("cpu_times")
                cpu_total = cpu.user + cpu.system if cpu is not None else None
                io = info.get("io_counters")
                io_total = io.read_bytes + io.write_bytes if io is not None else None
                memory = info.get("memory_info")
                rss = memory.rss if memory is not None else None
                baseline = cached if rates_valid else None
                cpu_percent, io_bps = None, None
                if baseline:
                    if number(cpu_total) and number(baseline[0]) and cpu_total >= baseline[0]:
                        cpu_percent = min(100, (cpu_total - baseline[0]) / elapsed / self.cpu_count * 100)
                    if number(io_total) and number(baseline[1]) and io_total >= baseline[1]:
                        io_bps = (io_total - baseline[1]) / elapsed
                if identity is not None:
                    current[identity] = (cpu_total, io_total, name)
                group = groups.setdefault(name, dict(name=name, instances=0, cpu_percent=None, memory_bytes=None, io_bps=None))
                group["instances"] += 1
                for field, value in (("cpu_percent", cpu_percent), ("memory_bytes", rss), ("io_bps", io_bps)):
                    if number(value):
                        group[field] = (group[field] or 0) + value
                if cpu is None or memory is None or io is None or (rates_valid and (cpu_percent is None or io_bps is None)):
                    unavailable += 1
            except (psutil.Error, OSError):
                unavailable += 1
        self.previous, self.last_tick = current, tick
        for group in groups.values():
            if group["cpu_percent"] is not None:
                group["cpu_percent"] = min(100, group["cpu_percent"])
        leaders = {metric: sorted((row for row in groups.values() if number(row[FIELDS[metric]]) and row[FIELDS[metric]] > 0),
                                  key=lambda row: (-row[FIELDS[metric]], row["name"]))[:TOP_COUNT] for metric in METRICS}
        return dict(timestamp=self.epoch(), duration=min(elapsed, INTERVAL * 1.5) if rates_valid else 0,
                    by_metric=leaders, scanned=scanned, unavailable=unavailable,
                    rates_ready=rates_valid, capped=scanned >= MAX_PROCESSES)


def initialize_history(connection):
    connection.execute("""CREATE TABLE IF NOT EXISTS process_resource_hourly (
        bucket INTEGER NOT NULL, metric TEXT NOT NULL, name TEXT NOT NULL,
        value_time REAL NOT NULL, observed_seconds REAL NOT NULL, peak REAL NOT NULL,
        samples INTEGER NOT NULL, busy_samples INTEGER NOT NULL, hot_samples INTEGER NOT NULL,
        PRIMARY KEY(bucket, metric, name))""")
    connection.execute("""CREATE TABLE IF NOT EXISTS process_resource_coverage (
        bucket INTEGER PRIMARY KEY, samples INTEGER NOT NULL,
        observed_seconds REAL NOT NULL, last_ts INTEGER NOT NULL)""")


def save_snapshot(connection, snapshot, system):
    duration = snapshot.get("duration", 0)
    if not number(duration) or not 0 < duration <= INTERVAL * 1.5:
        return
    timestamp = int(snapshot["timestamp"])
    bucket = timestamp // 3600 * 3600
    high = {"cpu": (system.get("cpu") or 0) >= 90, "memory": (system.get("ram") or 0) >= 85,
            "io": (system.get("disk_active_time") or 0) >= 90}
    hot = (system.get("cpu_temp") or 0) >= 85
    try:
        connection.execute("""INSERT INTO process_resource_coverage VALUES (?,1,?,?)
            ON CONFLICT(bucket) DO UPDATE SET samples=samples+1,
            observed_seconds=observed_seconds+excluded.observed_seconds,last_ts=MAX(last_ts,excluded.last_ts)""",
            (bucket, duration, timestamp))
        for metric in METRICS:
            for row in snapshot.get("by_metric", {}).get(metric, [])[:TOP_COUNT]:
                name, value = safe_name(row.get("name")), row.get(FIELDS[metric])
                if not name or not number(value):
                    continue
                connection.execute("""INSERT INTO process_resource_hourly VALUES (?,?,?,?,?,?,1,?,?)
                    ON CONFLICT(bucket,metric,name) DO UPDATE SET value_time=value_time+excluded.value_time,
                    observed_seconds=observed_seconds+excluded.observed_seconds,peak=MAX(peak,excluded.peak),
                    samples=samples+1,busy_samples=busy_samples+excluded.busy_samples,hot_samples=hot_samples+excluded.hot_samples""",
                    (bucket, metric, name, value * duration, duration, value, int(high[metric]), int(hot and metric == "cpu")))
            connection.execute("""DELETE FROM process_resource_hourly WHERE bucket=? AND metric=? AND name NOT IN (
                SELECT name FROM process_resource_hourly WHERE bucket=? AND metric=? ORDER BY value_time DESC,name LIMIT ?)""",
                (bucket, metric, bucket, metric, HOUR_LIMIT))
        connection.commit()
    except Exception:
        connection.rollback()
        raise


def read_history(start, end):
    from app.services import database_service as db
    connection = db.connect_sqlCipher()
    try:
        exists = connection.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='process_resource_hourly'").fetchone()
        if not exists:
            return {}
        retention = min(HISTORY_DAYS, db.RETENTION_DAYS)
        cutoff = (int(time.time()) - retention * 86400 + 3599) // 3600 * 3600
        bounds = (max(int(start.timestamp()), cutoff), int(end.timestamp()))
        connection.execute("BEGIN")  # Coverage and all rankings share one snapshot.
        samples, seconds, last_ts = connection.execute("""SELECT COALESCE(SUM(samples),0),
            COALESCE(SUM(observed_seconds),0),COALESCE(MAX(last_ts),0) FROM process_resource_coverage WHERE bucket>=? AND bucket<?""", bounds).fetchone()
        leaders = {}
        for metric in METRICS:
            rows = connection.execute("""SELECT name,SUM(value_time)/SUM(observed_seconds),MAX(peak),
                SUM(samples),SUM(busy_samples),SUM(hot_samples) FROM process_resource_hourly
                WHERE bucket>=? AND bucket<? AND metric=? GROUP BY name ORDER BY SUM(value_time) DESC,name LIMIT ?""",
                (*bounds, metric, TOP_COUNT)).fetchall()
            leaders[metric] = [dict(name=row[0], average=row[1], peak=row[2], samples=row[3], busy_samples=row[4], hot_samples=row[5]) for row in rows]
        return dict(by_metric=leaders, samples=samples, observed_seconds=seconds, last_ts=last_ts, retention_days=retention)
    finally:
        connection.close()


def format_value(metric, value):
    if value is None:
        return "—"
    if metric == "cpu":
        return f"{value:.1f}%"
    if metric == "memory":
        return f"{value / 1024**2:,.0f} MiB"
    from app.services.utilities import size_fmt
    return size_fmt(value) + "/s"
