# app/services/monitoring_service.py
# service to handle system monitoring in the background
import os
from collections import deque
from datetime import datetime
from PySide6.QtCore import QObject, QTimer, QThread, Signal, Slot, Qt
from app.services.system_service import get_system_stats, debug_list_sensors
from app.services.database_service import init_db, save_stat_entry, finalize_old_stats, clear_all_data, has_saved_data, get_recent_stats
from app.services.utilities import to_datetime
from app.services.settings_service import app_settings
from app.services.process_resources import ENABLED_KEY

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
    collection_failed = Signal(str)
    history_loaded = Signal()
    resources_updated = Signal(dict)
    _running_requested = Signal(bool)
    _clear_requested = Signal()
    _stop_requested = Signal()
    _resources_requested = Signal(bool)
    sensor_setup_finished = Signal(dict)
    _pawnio_install_requested = Signal()

    def __init__(self, auto_start=True, background=True, require_consent=False):
        super().__init__()
        self.latest_stats = {}
        self.latest_resources = {}
        raw = app_settings().value(ENABLED_KEY, True)
        self.resources_enabled = raw is True or str(raw).lower() in ("1", "true", "yes")
        self.temperature_unit = "C"
        self._is_paused = False
        self.disk_io_snapshot = None
        self.max_history_points = MAX_HISTORY_POINTS
        self.last_history_timestamp = None
        self._consent_granted = not require_consent
        self.background = background
        self.last_error = None
        self.thread = None
        self.worker = None
        self.init_history_buffers()
        if background:
            init_db()  # Small schema setup must precede page history queries.
            from app.services.monitoring_worker import MonitoringWorker
            self._is_paused = not auto_start
            self.thread = QThread(self)
            self.worker = MonitoringWorker(running=auto_start and self._consent_granted, resources_enabled=self.resources_enabled)
            self.worker.moveToThread(self.thread)
            self.thread.started.connect(self.worker.initialize)
            self._running_requested.connect(self.worker.set_running)
            self._clear_requested.connect(self.worker.clear)
            self._stop_requested.connect(self.worker.stop)
            self._resources_requested.connect(self.worker.set_resources_enabled)
            self._pawnio_install_requested.connect(self.worker.install_pawnio)
            self.worker.sensor_setup_finished.connect(self.sensor_setup_finished)
            self.worker.ready.connect(self._accept_history)
            self.worker.collected.connect(self._accept_stats)
            self.worker.resources_collected.connect(self._accept_resources)
            self.worker.failed.connect(self._on_failure)
            self.worker.cleared.connect(self._on_cleared)
            self.worker.stopped.connect(self.thread.quit, Qt.ConnectionType.DirectConnection)
            self.worker.stopped.connect(self.worker.deleteLater)
            self.thread.start()
            return
        init_db()
        self.load_recent_history(reset_latest_stats=False)

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.collect_stats)
        finalize_old_stats()
        if auto_start:
            self.timer.start(COLLECT_INTERVAL) # collect stats every 3 seconds
            self.collect_stats()   # initial collection
        else:
            self._is_paused = True
        if ENABLE_SENSOR_DEBUG:
            debug_list_sensors()

    @Slot(list)
    def _accept_history(self, rows):
        for row in rows:
            _, ts, cpu, cpu_temp, fan, gpu, gpu_temp, gpu_fan, ram, disk = row
            self.append_stats_to_history({"timestamp": ts, "cpu": cpu, "cpu_temp": cpu_temp,
                                          "fan_rpm": fan, "gpu": gpu, "gpu_temp": gpu_temp,
                                          "gpu_fan": gpu_fan, "ram": ram, "disk": disk})
        self.history_loaded.emit()

    @Slot(dict)
    def _accept_stats(self, stats):
        if self._is_paused:
            return
        self.last_error = None
        self.latest_stats = stats
        self.append_stats_to_history(stats)
        self.stats_updated.emit(stats)

    @Slot(str)
    def _on_failure(self, error):
        self.last_error = error
        self.collection_failed.emit(error)

    @Slot(dict)
    def _accept_resources(self, snapshot):
        if self._is_paused or not self.resources_enabled:
            return
        self.latest_resources = snapshot
        self.resources_updated.emit(snapshot)

    def set_resource_monitoring(self, enabled):
        self.resources_enabled = bool(enabled)
        app_settings().setValue(ENABLED_KEY, self.resources_enabled)
        self.latest_resources = {}
        self._resources_requested.emit(self.resources_enabled)
        self.resources_updated.emit({"disabled": not enabled})

    @Slot()
    def _on_cleared(self):
        self.clear_history()
        self.disk_io_snapshot = None
        self.data_cleared.emit()
        self.latest_resources = {}
        self.resources_updated.emit({})

    def install_pawnio(self):
        """Install the bundled PawnIO driver off the GUI thread, then reopen sensors.

        Only call after the user has agreed. Completion arrives on sensor_setup_finished.
        """
        if self.background:
            self._pawnio_install_requested.emit()
            return
        from app.services import monitoring_worker
        self.sensor_setup_finished.emit(monitoring_worker.install_pawnio_and_reload())

    def shutdown(self):
        if self.thread is not None and self.thread.isRunning():
            self._stop_requested.emit()
            # Stop runs on the worker; quit does not require GUI event delivery.
            self.thread.wait()

    def collect_stats(self):
        if self.background:
            return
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
            self._on_failure(str(exc))
            if ENABLE_STATS_LOG:
                print(f"Monitoring collect failed: {exc}")

    def pause_monitoring(self):
        if self._is_paused:
            return
        self.latest_resources = {}
        self.resources_updated.emit({"paused": True})
        if self.background:
            self._is_paused = True
            self._running_requested.emit(False)
            return
        if hasattr(self.timer, "stop"):
            self.timer.stop()
        self._is_paused = True

    def grant_consent(self, resume=True):
        self._consent_granted = True
        if resume:
            self.resume_monitoring()

    def resume_monitoring(self):
        if not self._consent_granted:
            return
        if not self._is_paused:
            return
        self._is_paused = False
        if self.background:
            self._running_requested.emit(True)
            return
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
        return True if self.background else has_saved_data()

    def delete_all_data(self):
        if self.background:
            self._clear_requested.emit()
            return False  # Completion is delivered through data_cleared.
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
        if self.background:
            return  # Worker hydrates the shared buffers once on startup.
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
