# app/services/monitoring_service.py
# service to handle system monitoring in the background
import os
from collections import deque
from datetime import datetime
from PySide6.QtCore import QObject, QTimer, Signal
from app.services.system_service import get_system_stats, debug_list_sensors
from app.services.database_service import init_db, save_stat_entry, finalize_old_stats, clear_all_data, has_saved_data, get_recent_stats
from app.services.utilities import to_datetime

COLLECT_INTERVAL = 3000 # collect every 3 seconds (in ms)
MAX_HISTORY_HOURS = 12
MAX_HISTORY_BUFFER_POINTS = 120
# max amount of points for 12 hours monitoring
MAX_HISTORY_POINTS = int((MAX_HISTORY_HOURS * 60 * 60 * 1000) / COLLECT_INTERVAL) + MAX_HISTORY_BUFFER_POINTS

ENABLE_SENSOR_DEBUG = os.environ.get("SEESYST_DEBUG_SENSORS", "0") == "1"
ENABLE_STATS_LOG = os.environ.get("SEESYST_LOG_STATS", "0") == "1"

class MonitoringService(QObject):
    stats_updated = Signal(dict)
    temp_unit_changed = Signal(str)
    data_cleared = Signal()

    def __init__(self, auto_start=True):
        super().__init__()
        self.latest_stats = {}
        self.temperature_unit = "C"
        self._is_paused = False
        self.disk_io_snapshot = None
        self.max_history_points = MAX_HISTORY_POINTS
        self.last_history_timestamp = None
        init_db()
        self.init_history_buffers()
        self.load_recent_history(reset_latest_stats=False)

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.collect_stats)
        finalize_old_stats()   # roll up + delete rows older than 7 days
        if auto_start:
            self.timer.start(COLLECT_INTERVAL) # collect stats every 3 seconds
            self.collect_stats()   # initial collection
        else:
            self._is_paused = True
        if ENABLE_SENSOR_DEBUG:
            debug_list_sensors()

    def collect_stats(self):
        if self._is_paused:
            return
        try:
            try:
                stats = get_system_stats(self.disk_io_snapshot)
            except TypeError:
                stats = get_system_stats()
            self.disk_io_snapshot = stats.pop("disk_io_snapshot", self.disk_io_snapshot)
            stats["timestamp"] = datetime.now()
            self.latest_stats = stats

            save_stat_entry(stats)  # save to database
            self.append_stats_to_history(stats)
            self.stats_updated.emit(stats)
            if ENABLE_STATS_LOG:
                print("Collected stats:", stats)
        except Exception as exc:
            if ENABLE_STATS_LOG:
                print(f"Monitoring collect failed: {exc}")

    def pause_monitoring(self):
        if self._is_paused:
            return
        if hasattr(self.timer, "stop"):
            self.timer.stop()
        self._is_paused = True

    def resume_monitoring(self):
        if not self._is_paused:
            return
        self._is_paused = False
        self.timer.start(COLLECT_INTERVAL)
        # collect immediately so pages refresh right after resume
        self.collect_stats()

    def toggle_monitoring(self):
        if self._is_paused:
            self.resume_monitoring()
        else:
            self.pause_monitoring()

    def is_paused(self):
        return self._is_paused

    def has_data_to_delete(self):
        if self.latest_stats:
            return True
        return has_saved_data()

    def delete_all_data(self):
        clear_all_data()
        self.clear_history()
        self.disk_io_snapshot = None
        self.data_cleared.emit()

    def init_history_buffers(self):
        maxlen = self.max_history_points
        self.cpu_load_history = deque(maxlen=maxlen)
        self.cpu_temp_history = deque(maxlen=maxlen)
        self.cpu_fan_history = deque(maxlen=maxlen)
        self.gpu_load_history = deque(maxlen=maxlen)
        self.gpu_temp_history = deque(maxlen=maxlen)
        self.gpu_fan_history = deque(maxlen=maxlen)
        self.ram_usage_history = deque(maxlen=maxlen)
        self.disk_usage_history = deque(maxlen=maxlen)

    def clear_history(self, reset_latest_stats=True):
        histories = (
            self.cpu_load_history,
            self.cpu_temp_history,
            self.cpu_fan_history,
            self.gpu_load_history,
            self.gpu_temp_history,
            self.gpu_fan_history,
            self.ram_usage_history,
            self.disk_usage_history,
        )
        for history in histories:
            history.clear()
        self.last_history_timestamp = None
        if reset_latest_stats:
            self.latest_stats = {}

    def append_stats_to_history(self, stats):
        if not stats:
            return
        raw_ts = stats.get("timestamp")
        if raw_ts is not None and raw_ts == self.last_history_timestamp:
            return
        ts = to_datetime(raw_ts)
        if raw_ts is not None:
            self.last_history_timestamp = raw_ts

        if stats.get("cpu") is not None:
            self.cpu_load_history.append((ts, float(stats.get("cpu"))))
        if stats.get("cpu_temp") is not None:
            self.cpu_temp_history.append((ts, float(stats.get("cpu_temp"))))
        if stats.get("fan_rpm") is not None:
            self.cpu_fan_history.append((ts, float(stats.get("fan_rpm"))))
        if stats.get("gpu") is not None:
            self.gpu_load_history.append((ts, float(stats.get("gpu"))))
        if stats.get("gpu_temp") is not None:
            self.gpu_temp_history.append((ts, float(stats.get("gpu_temp"))))
        if stats.get("gpu_fan") is not None:
            self.gpu_fan_history.append((ts, float(stats.get("gpu_fan"))))
        if stats.get("ram") is not None:
            self.ram_usage_history.append((ts, float(stats.get("ram"))))
        if stats.get("disk") is not None:
            self.disk_usage_history.append((ts, float(stats.get("disk"))))

    def load_recent_history(self, hours=MAX_HISTORY_HOURS, reset_latest_stats=False):
        self.clear_history(reset_latest_stats=reset_latest_stats)
        rows = get_recent_stats(hours=hours)
        for row in rows:
            _, ts_raw, cpu, cpu_temp, cpu_fan, gpu, gpu_temp, gpu_fan, ram, disk = row
            self.append_stats_to_history(
                {
                    "timestamp": ts_raw,
                    "cpu": cpu,
                    "cpu_temp": cpu_temp,
                    "fan_rpm": cpu_fan,
                    "gpu": gpu,
                    "gpu_temp": gpu_temp,
                    "gpu_fan": gpu_fan,
                    "ram": ram,
                    "disk": disk,
                }
            )

    def set_temperature_unit(self, unit):
        normalized = (unit or "C").upper()
        normalized = "F" if normalized == "F" else "C"
        if self.temperature_unit == normalized:
            return
        self.temperature_unit = normalized
        self.temp_unit_changed.emit(self.temperature_unit)

    def get_temperature_unit(self):
        return self.temperature_unit

    def get_temp_unit_label(self, degree_symbol=True):
        if self.temperature_unit == "F":
            return "°F" if degree_symbol else "F"
        return "°C" if degree_symbol else "C"

    def convert_temperature(self, value):
        if value is None:
            return None
        if self.temperature_unit == "F":
            return (value * 9 / 5) + 32
        return value

    def format_temperature(self, value, degree_symbol=True):
        if value is None:
            return "Unavailable"
        converted = self.convert_temperature(value)
        label = self.get_temp_unit_label(degree_symbol=degree_symbol)
        return f"{converted:.1f}{label}"
