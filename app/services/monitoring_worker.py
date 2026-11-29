"""Hardware and database objects live exclusively on this worker's thread."""
import logging
from datetime import datetime

from PySide6.QtCore import QObject, QTimer, Signal, Slot

from app.services.telemetry_store import TelemetryStore
from app.services import system_service

logger = logging.getLogger(__name__)


class MonitoringWorker(QObject):
    ready = Signal(list)
    collected = Signal(dict)
    failed = Signal(str)
    cleared = Signal()
    stopped = Signal()

    def __init__(self, running=False):
        super().__init__()
        self.running = running
        self.store = None
        self.timer = None
        self.snapshot = None
        self.last_maintenance = None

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
