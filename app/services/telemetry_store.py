"""Thread-owned persistence and bounded, mergeable hourly history."""
import json
from datetime import datetime, timedelta

from app.services import database_service as db
from app.services.telemetry_statistics import METRICS, add_sample


class TelemetryStore:
    """Owns the worker's database connection.

    batch_size=1 commits every sample (used by tests and one-off callers). The
    monitoring worker batches: raw rows and the current hour's summary are
    kept in one open transaction and committed together every batch_size
    samples, on an hour change and on close. Because the backfill watermark is
    committed in that same transaction, a crash loses at most one batch and
    can never double count.
    """

    def __init__(self, connection=None, batch_size=1):
        self.connection = connection if connection is not None else db.connect_sqlCipher()
        self.owns_connection = connection is None
        self.batch_size = max(1, int(batch_size))
        self._bucket = None
        self._summary = None
        self._pending = 0
        self._last_row_id = None

    def initialize(self):
        db.init_db(self.connection)
        # Backfill older installations once, streaming observations rather than
        # materialising a year's worth of rows. The watermark and rollups commit
        # together, so a failed migration can be retried without double counting.
        row = self.connection.execute("SELECT value FROM telemetry_metadata WHERE name='last_rollup_id'").fetchone()
        watermark = int(row[0]) if row else 0
        cursor = self.connection.execute("SELECT * FROM stats WHERE id > ? ORDER BY timestamp, id", (watermark,))
        columns = [column[0] for column in cursor.description]
        bucket, summary, last_id = None, None, watermark
        try:
            while True:
                rows = cursor.fetchmany(2000)
                if not rows:
                    break
                for values in rows:
                    sample = dict(zip(columns, values))
                    ts = db.convert_to_epoch(sample["timestamp"])
                    new_bucket = ts // 3600 * 3600
                    if new_bucket != bucket:
                        if summary is not None:
                            self._write_bucket(bucket, summary)
                        bucket, summary = new_bucket, self._read_bucket(new_bucket)
                    add_sample(summary, ts, sample)
                    last_id = max(last_id, sample["id"])
            if summary is not None:
                self._write_bucket(bucket, summary)
            self._watermark(last_id)
            self.connection.commit()
        except Exception:
            self.connection.rollback()
            raise

    def _read_bucket(self, bucket):
        row = self.connection.execute("SELECT summary FROM telemetry_rollups WHERE bucket=?", (bucket,)).fetchone()
        return json.loads(row[0]) if row else {}

    def _write_bucket(self, bucket, summary):
        self.connection.execute("INSERT OR REPLACE INTO telemetry_rollups VALUES (?, ?)",
                                (bucket, json.dumps(summary, separators=(",", ":"))))

    def _watermark(self, row_id):
        self.connection.execute("INSERT OR REPLACE INTO telemetry_metadata VALUES ('last_rollup_id', ?)", (str(row_id),))

    def save(self, stats):
        ts = db.convert_to_epoch(stats.get("timestamp"))
        bucket = ts // 3600 * 3600
        try:
            if self._pending and bucket != self._bucket:
                self._flush()
            row_id = db.save_stat_entry(stats, self.connection)
            if bucket != self._bucket or self._summary is None:
                self._bucket, self._summary = bucket, self._read_bucket(bucket)
            values = {key: stats.get(source) for key, (source, *_rest) in METRICS.items()}
            values["game_active"] = stats.get("game_active")
            add_sample(self._summary, ts, values)
            self._last_row_id = row_id
            self._pending += 1
            if self._pending >= self.batch_size:
                self._flush()
        except Exception:
            self._discard()
            raise

    def _flush(self):
        if not self._pending:
            return
        self._write_bucket(self._bucket, self._summary)
        self._watermark(self._last_row_id)
        self.connection.commit()
        self._pending = 0

    def _discard(self):
        """Roll back the open batch and forget the cached summary with it."""
        self.connection.rollback()
        self._bucket = self._summary = self._last_row_id = None
        self._pending = 0

    def flush(self):
        """Commit pending samples now (before other writers share the connection)."""
        try:
            self._flush()
        except Exception:
            self._discard()
            raise

    def maintain(self):
        self.flush()
        db.finalize_old_stats(self.connection)

    def clear(self):
        self._discard()
        db.clear_all_data(self.connection)

    def close(self):
        try:
            self.flush()
        finally:
            if self.owns_connection:
                self.connection.close()


def read_analysis_buckets(start, end, bucket_seconds=3600):
    """Read a bounded range using hourly boundaries and return a data revision.

    Requests align to local midnight or whole hours, keeping comparisons and
    cache identities stable and avoiding partial-hour approximations.
    """
    conn = db.connect_sqlCipher()
    try:
        if bucket_seconds in (60, 900):
            cursor = conn.execute("SELECT * FROM stats WHERE timestamp >= ? AND timestamp < ? ORDER BY timestamp",
                                  (int(start.timestamp()), int(end.timestamp())))
            columns = [column[0] for column in cursor.description]
            buckets = {}
            while True:
                rows = cursor.fetchmany(2000)
                if not rows:
                    break
                for values in rows:
                    sample = dict(zip(columns, values))
                    timestamp = db.convert_to_epoch(sample["timestamp"])
                    bucket = timestamp // bucket_seconds * bucket_seconds
                    add_sample(buckets.setdefault(bucket, {}), timestamp, sample)
            return [{"ts": datetime.fromtimestamp(bucket), "summary": summary} for bucket, summary in sorted(buckets.items())]
        exists = conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='telemetry_rollups'").fetchone()
        if not exists:
            return []
        rows = conn.execute("SELECT bucket, summary FROM telemetry_rollups WHERE bucket >= ? AND bucket < ? ORDER BY bucket",
                            (int(start.timestamp()), int(end.timestamp()))).fetchall()
        return [{"ts": datetime.fromtimestamp(bucket), "summary": json.loads(summary)} for bucket, summary in rows]
    finally:
        conn.close()


def read_legacy_daily_points(start, end):
    """Preserve old average-only history without inventing counts or extrema."""
    conn = db.connect_sqlCipher()
    try:
        rows = conn.execute(
            "SELECT date, avg_cpu_usage, avg_gpu_usage, avg_ram_usage, avg_disk_usage, avg_cpu_temp, avg_gpu_temp "
            "FROM daily_stats WHERE date >= ? AND date < ? ORDER BY date",
            (start.strftime("%Y-%m-%d"), (end.date() + timedelta(days=int(bool(end.hour or end.minute or end.second)))).strftime("%Y-%m-%d"))
        ).fetchall()
        keys = ("cpu_usage", "gpu_usage", "ram_usage", "disk_usage", "cpu_temp", "gpu_temp")
        return [{"ts": datetime.strptime(row[0], "%Y-%m-%d"), "legacy_average_only": True,
                 **dict(zip(keys, row[1:]))} for row in rows]
    finally:
        conn.close()
