"""Fixed-size top-app tables shared by live monitoring and historical analysis."""
from datetime import datetime

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QGroupBox, QVBoxLayout, QHBoxLayout, QLabel, QCheckBox, QComboBox, QTableWidget, QTableWidgetItem, QHeaderView, QSizePolicy

from app.services.process_resources import METRICS, format_value


class ResourcePanel(QGroupBox):
    enabled_changed = Signal(bool)

    def __init__(self, parent=None, historical=False, enabled=True):
        super().__init__("Apps in this analysis period" if historical else "Highest resource usage by app", parent)
        self.historical = historical
        self.snapshot = {}
        self.focus = "All Metrics"
        self.range_text = ""
        self.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Fixed)
        self.visible_rows = None
        layout = QVBoxLayout(self)
        controls = QHBoxLayout()
        self.ranking = QComboBox(self)
        self.ranking.addItems(["Top CPU", "Top memory", "Top process I/O"])
        self.ranking.setAccessibleName("Rank apps by resource")
        controls.addWidget(self.ranking)
        controls.addStretch()
        self.enabled = QCheckBox("App resource monitoring", self)
        self.enabled.setChecked(enabled)
        self.enabled.setToolTip("Sample top apps every 15 seconds while monitoring runs. Keep only names and numeric hourly summaries in the encrypted local database for up to 30 days.")
        self.enabled.setVisible(not historical)
        self.enabled.toggled.connect(self.enabled_changed.emit)
        controls.addWidget(self.enabled)
        layout.addLayout(controls)
        self.description = QLabel(self)
        self.description.setWordWrap(True)
        self.description.setFixedHeight(44)
        self.description.setTextFormat(Qt.TextFormat.PlainText)
        layout.addWidget(self.description)
        self.table = QTableWidget(5, 4, self)
        self.table.setHorizontalHeaderLabels(["App", "Average while listed", "Peak while listed", "Near high readings"] if historical else
                                            ["App (grouped)", "CPU share", "Memory", "Process I/O"])
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table.verticalHeader().hide()
        self.table.setWordWrap(False)
        self.table.setFixedHeight(5 * 33 + 35)
        self.table.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.table.setAccessibleName("Top observed resource consumers")
        for row in range(5):
            self.table.setRowHeight(row, 33)
            for column in range(4):
                self.table.setItem(row, column, QTableWidgetItem("—"))
        layout.addWidget(self.table)
        self.status = QLabel(self)
        self.status.setTextFormat(Qt.TextFormat.PlainText)
        self.status.setWordWrap(True)
        self.status.setMinimumHeight(36)
        layout.addWidget(self.status)
        self.ranking.currentIndexChanged.connect(self._render)
        self._render()

    def _show_rows(self, count):
        # Only rows with data are shown; empty placeholder rows read as clutter.
        # The height changes only when the number of listed apps changes.
        if count == self.visible_rows:
            return
        self.visible_rows = count
        for row in range(5):
            self.table.setRowHidden(row, row >= max(count, 1))
        self.table.setVisible(count > 0)
        self.table.setFixedHeight(max(count, 1) * 33 + 35)

    def showEvent(self, event):
        super().showEvent(event)
        self._render()

    def accept_snapshot(self, snapshot):
        self.snapshot = snapshot
        if self.isVisible():
            self._render()

    def set_history(self, snapshot, focus, range_text):
        self.snapshot, self.focus, self.range_text = snapshot or {}, focus, range_text
        allowed = [0] if "thermal" in focus.lower() else [2] if "storage" in focus.lower() else [0, 1] if "usage" in focus.lower() else [0, 1, 2]
        for index in range(3):
            self.ranking.model().item(index).setEnabled(index in allowed)
        if self.ranking.currentIndex() not in allowed:
            self.ranking.setCurrentIndex(allowed[0])
        self._render()

    def _render(self, *_args):
        metric = METRICS[self.ranking.currentIndex()]
        rows = self.snapshot.get("by_metric", {}).get(metric, [])
        if self.historical:
            self.description.setText(f"{self.range_text} · Top-five appearances, not every app or every moment. Averages cover only times an app was listed; unlisted time is unknown.")
            if "thermal" in self.focus.lower():
                self.description.setText(f"{self.range_text} · CPU apps sampled near hot CPU readings. This is a time association, not proof of a cause. Per-app GPU usage is not collected.")
            elif metric == "io":
                self.description.setText(f"{self.range_text} · Process I/O is data activity and can include non-disk operations. It does not identify which app filled storage space.")
        else:
            self.description.setText("Updated about every 15 seconds. CPU is a share of total CPU; memory is grouped working sets (shared pages can be counted more than once). I/O can include non-disk activity.")
        for index in range(5):
            row = rows[index] if index < len(rows) else None
            if row and self.historical:
                hot = "thermal" in self.focus.lower() and metric == "cpu"
                matches = row["hot_samples"] if hot else row["busy_samples"]
                label = "hot CPU" if hot else {"cpu": "high CPU", "memory": "high memory", "io": "busy disk"}[metric]
                values = [row["name"], format_value(metric, row["average"]), format_value(metric, row["peak"]), f"{matches} {label} matches"]
                tooltip = f"Listed in {row['samples']} of {self.snapshot.get('samples', 0)} snapshots; {matches} sampled near {label} readings. Top-app sampling cannot establish a cause."
            elif row:
                values = [row["name"] + (f" ({row['instances']})" if row["instances"] > 1 else ""),
                          format_value("cpu", row["cpu_percent"]), format_value("memory", row["memory_bytes"]), format_value("io", row["io_bps"])]
                tooltip = "Grouped process basenames; new or protected processes can have missing measurements."
            else:
                values = ["No observed apps" if index == 0 else "—", "—", "—", "—"]
                tooltip = "No app measurements are available for this selection. Missing readings are never treated as zero."
            for column, value in enumerate(values):
                item = self.table.item(index, column)
                if item.text() != value:
                    item.setText(value)
                item.setToolTip(value + "\n" + tooltip)
        self._show_rows(min(5, len(rows)))
        if self.historical:
            count = self.snapshot.get("samples", 0)
            self.status.setText(f"{count:,} app snapshots · approximately {self.snapshot.get('observed_seconds', 0) / 60:.1f} observed minutes. History covers at most {self.snapshot.get('retention_days', 30)} days. Matches show timing, not a confirmed cause. No per-app GPU data. Names stay local unless you export or run AI analysis." if count else
                                "No app history for this period yet. App attribution starts with this version; older hardware readings have no recorded app names.")
        elif self.snapshot.get("disabled") or not self.enabled.isChecked():
            self.status.setText("App resource collection is off. Previously saved history remains until retention or Delete all data removes it.")
        elif self.snapshot.get("paused"):
            self.status.setText("Monitoring is paused. Resume monitoring to refresh app readings.")
        elif self.snapshot.get("error"):
            self.status.setText(self.snapshot["error"])
        elif self.snapshot.get("timestamp"):
            when = datetime.fromtimestamp(self.snapshot["timestamp"])
            self.status.setText(f"Updated {when:%H:%M:%S} · {self.snapshot.get('scanned', 0)} processes checked; {self.snapshot.get('unavailable', 0)} with partial readings. " +
                                ("CPU and I/O rates need a second sample." if not self.snapshot.get("rates_ready") else "Only basenames and numeric top-app summaries are stored locally for up to 30 days.") +
                                (" This is a partial process scan." if self.snapshot.get("capped") else ""))
        else:
            self.status.setText("Waiting for the next app snapshot. Monitoring must be running; CPU and I/O rates need two samples. No process paths, command lines, window titles, or document titles are collected.")
