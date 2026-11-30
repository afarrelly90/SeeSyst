"""Hardware and database objects live exclusively on this worker's thread."""
import logging
import time
from datetime import datetime

from PySide6.QtCore import QObject, QTimer, Signal, Slot

from app.services.telemetry_store import TelemetryStore
from app.services import system_service
from app.services import process_resources

logger = logging.getLogger(__name__)


class MonitoringWorker(QObject):
    ready = Signal(list)
    collected = Signal(dict)
    resources_collected = Signal(dict)
    failed = Signal(str)
    cleared = Signal()
    stopped = Signal()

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

    @Slot()
    def initialize(self):
        try:
            self.store = TelemetryStore()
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
            self.store.save(stats)
            self.collected.emit(stats)
            if self.resources_enabled:
                for key in ("cpu", "ram", "cpu_temp", "disk_active_time"):
                    value = stats.get(key)
                    if process_resources.number(value):
                        self.resource_window[key] = max(self.resource_window.get(key, value), value)
            if self.resources_enabled and time.monotonic() >= self.resource_due:
                self.resource_due = time.monotonic() + process_resources.INTERVAL
                try:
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

    @Slot()
    def clear(self):
        try:
            if self.store is None:
                raise RuntimeError("Monitoring storage is not ready yet. Please try again shortly.")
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
            if self.store is not None:
                self.store.close()
            system_service.close_hardware()
        except Exception:
            logger.exception("Monitoring shutdown failed")
        finally:
            self.stopped.emit()
