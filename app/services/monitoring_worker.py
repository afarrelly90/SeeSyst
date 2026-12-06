"""Hardware and database objects live exclusively on this worker's thread."""
import logging
import time
from datetime import datetime

from PySide6.QtCore import QObject, QTimer, Signal, Slot

from app.services.telemetry_store import TelemetryStore
from app.services import system_service
from app.services import process_resources
from app.services import game_sessions

# Commit raw rows and the hourly summary together every N samples (30 s at 3 s).
DB_BATCH_SAMPLES = 10

logger = logging.getLogger(__name__)


def install_pawnio_and_reload():
    from app.services import sensor_access
    result = sensor_access.install_pawnio()
    if result.get("ok") and not result.get("reboot"):
        try:
            # Reopen LibreHardwareMonitor so it picks up the new driver.
            system_service.close_hardware()
            system_service.initialize_hardware()
        except Exception:
            logger.exception("Could not reopen hardware sensors after installing PawnIO")
    try:
        result["status"] = system_service.sensor_access_status()
    except Exception:
        logger.exception("Could not read sensor access status")
    return result


class MonitoringWorker(QObject):
    ready = Signal(list)
    collected = Signal(dict)
    resources_collected = Signal(dict)
    failed = Signal(str)
    cleared = Signal()
    stopped = Signal()
    sensor_setup_finished = Signal(dict)

    def __init__(self, running=False, resources_enabled=True):
        super().__init__()
        self.running = running
        self.store = None
        self.timer = None
        self.snapshot = None
        self.last_maintenance = None
        self.resources_enabled = resources_enabled
        self.process_sampler = process_resources.ProcessSampler()
        self.resource_due = 0
        self.resource_window = {}
        self.sessions = game_sessions.SessionTracker()

    @Slot()
    def initialize(self):
        try:
            self.store = TelemetryStore(batch_size=DB_BATCH_SAMPLES)
            self.store.initialize()
            self.store.maintain()
            rows = self.store.connection.execute(
                "SELECT id, timestamp, cpu_usage, cpu_temp, cpu_fan, gpu_usage, gpu_temp, gpu_fan, ram_usage, disk_usage "
                "FROM stats WHERE timestamp >= ? ORDER BY timestamp", (int(datetime.now().timestamp()) - 43200,)
            ).fetchall()
            self.ready.emit(rows)
            self.timer = QTimer(self)
            self.timer.setInterval(3000)
            self.timer.timeout.connect(self.collect)
            self.last_maintenance = datetime.now().date()
            self.set_running(self.running)
        except Exception as exc:
            logger.exception("Monitoring initialization failed")
            self.failed.emit(str(exc))

    @Slot(bool)
    def set_running(self, running):
        self.running = running
        if self.timer is None:
            return
        if running:
            self.timer.start()
            self.collect()
        else:
            self.timer.stop()
            self._end_session()
            self._flush_store()
            self.snapshot = None
            self.process_sampler.reset()
            self.resource_due = 0
            self.resource_window = {}

    @Slot(bool)
    def set_resources_enabled(self, enabled):
        self.resources_enabled = enabled
        self.process_sampler.reset()
        self.resource_due = 0
        self.resource_window = {}
        if not enabled:
            self.resources_collected.emit({"disabled": True})

    @Slot()
    def collect(self):
        if not self.running or self.store is None:
            return
        try:
            stats = system_service.get_system_stats(self.snapshot)
            self.snapshot = stats.pop("disk_io_snapshot", self.snapshot)
            stats["timestamp"] = datetime.now()
            stats.update(game_sessions.foreground_app(stats.get("gpu")))
            self.store.save(stats)
            finished = self.sessions.observe(int(stats["timestamp"].timestamp()), stats)
            if finished:
                self._save_session(finished)
            self.collected.emit(stats)
            if self.resources_enabled:
                for key in ("cpu", "ram", "cpu_temp", "disk_active_time"):
                    value = stats.get(key)
                    if process_resources.number(value):
                        self.resource_window[key] = max(self.resource_window.get(key, value), value)
            if self.resources_enabled and time.monotonic() >= self.resource_due:
                self.resource_due = time.monotonic() + process_resources.INTERVAL
                try:
                    # save_snapshot commits/rolls back the shared connection.
                    self.store.flush()
                    resources = self.process_sampler.collect()
                    process_resources.save_snapshot(self.store.connection, resources, self.resource_window)
                    self.resources_collected.emit(resources)
                except Exception:
                    logger.exception("App resource sampling failed")
                    self.resources_collected.emit({"error": "App readings are unavailable; hardware monitoring continues."})
                finally:
                    self.resource_window = {}
            if self.last_maintenance != stats["timestamp"].date():
                self.store.maintain()
                self.last_maintenance = stats["timestamp"].date()
        except Exception as exc:
            logger.exception("Monitoring collection failed")
            self.failed.emit(str(exc))

    def _save_session(self, session):
        try:
            self.store.flush()
            game_sessions.save_session(self.store.connection, session)
            self.store.connection.commit()
        except Exception:
            logger.exception("Could not save game session")
            self.store.connection.rollback()

    def _end_session(self):
        finished = self.sessions.finish()
        if finished and self.store is not None:
            self._save_session(finished)

    def _flush_store(self):
        if self.store is None:
            return
        try:
            self.store.flush()
        except Exception:
            logger.exception("Could not write monitoring samples")

    @Slot()
    def install_pawnio(self):
        """Runs on the worker thread, which owns the hardware handles."""
        self.sensor_setup_finished.emit(install_pawnio_and_reload())

    @Slot()
    def clear(self):
        try:
            if self.store is None:
                raise RuntimeError("Monitoring storage is not ready yet. Please try again shortly.")
            self.sessions.reset()
            self.store.clear()
            self.snapshot = None
            self.process_sampler.reset()
            self.resource_due = 0
            self.resource_window = {}
            self.cleared.emit()
        except Exception as exc:
            logger.exception("Could not delete monitoring data")
            self.failed.emit(str(exc))

    @Slot()
    def stop(self):
        if self.timer is not None:
            self.timer.stop()
        try:
            self._end_session()
            if self.store is not None:
                self.store.close()
            system_service.close_hardware()
        except Exception:
            logger.exception("Monitoring shutdown failed")
        finally:
            self.stopped.emit()
