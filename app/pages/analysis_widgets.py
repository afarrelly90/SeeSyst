"""Analysis presentation built independently of the generated Designer file."""
from html import escape

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QFrame, QLabel, QPushButton, QVBoxLayout, QCheckBox, QTableWidget, QTableWidgetItem, QHeaderView


class AnalysisOverview(QFrame):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("analysis_overview")
        layout = QVBoxLayout(self)
        title = QLabel("What needs attention", self)
        font = title.font()
        font.setPointSize(14)
        font.setBold(True)
        title.setFont(font)
        layout.addWidget(title)
        self.coverage = QLabel("Collecting monitoring history…", self)
        self.coverage.setWordWrap(True)
        layout.addWidget(self.coverage)
        self.findings_layout = QVBoxLayout()
        layout.addLayout(self.findings_layout)
        note = QLabel("Observed measurements · 95th percentiles are approximate, with one-unit histogram resolution.", self)
        note.setWordWrap(True)
        layout.addWidget(note)
        self.measurements = QTableWidget(0, 5, self)
        self.measurements.setHorizontalHeaderLabels(["Metric", "Average", "95th percentile", "Peak", "Valid readings"])
        self.measurements.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.measurements.verticalHeader().hide()
        self.measurements.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.measurements.setAccessibleName("Observed telemetry statistics")
        layout.addWidget(self.measurements)

    def clear_findings(self):
        while self.findings_layout.count():
            item = self.findings_layout.takeAt(0)
            item.widget().deleteLater()
        self.measurements.setRowCount(0)

    def update_findings(self, series, findings):
        self.clear_findings()
        updated = series.get("generated_at")
        count = series.get("statistics", {}).get("sample_count", 0)
        self.coverage.setText(
            f"{count:,} observations · approx. {series.get('observed_seconds', 0) / 3600:.1f} monitored hours · "
            f"{series.get('coverage', 0):.1%} period coverage"
            + (f" · Updated {updated:%d %b %H:%M}" if updated else "")
            + "\nTime estimates use the 3-second sampling interval. Offline time is unknown."
            + (f"\n{series['legacy_days']} older daily averages are available for charting; unknown counts and peaks are excluded from statistics."
               if series.get("legacy_days") else "")
        )
        for index, finding in enumerate(findings):
            frame = QFrame(self)
            frame.setObjectName("analysis_finding")
            frame.setProperty("severity", finding["severity"])
            content = QVBoxLayout(frame)
            button = QPushButton(f"{finding['severity'].upper()}  ·  {finding['title']}", frame)
            button.setCheckable(True)
            button.setChecked(index < 3)
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            button.setAccessibleName(f"Expand or collapse {finding['title']}")
            content.addWidget(button)
            # Parenting must happen before setVisible: an unparented visible
            # QLabel is a separate native window, even while the app is hidden.
            detail = QLabel(f"{escape(finding['evidence'])}<br><b>{escape(finding['confidence'])}</b>"
                            f"<br>{escape(finding['action'])}", frame)
            detail.setWordWrap(True)
            detail.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
            detail.setVisible(index < 3)
            content.addWidget(detail)
            button.toggled.connect(detail.setVisible)
            self.findings_layout.addWidget(frame)

    def update_measurements(self, rows):
        self.measurements.setRowCount(len(rows))
        for row_index, row in enumerate(rows):
            for column, text in enumerate(row):
                self.measurements.setItem(row_index, column, QTableWidgetItem(text))
        self.measurements.setFixedHeight(self.measurements.horizontalHeader().height() + len(rows) * 31 + 8)


def install_analysis_controls(page):
    ui = page.ui
    page.overview = AnalysisOverview(ui.analysis_scroll_contents)
    ui.analysis_scroll_contents_layout.insertWidget(0, page.overview)
    page.refresh_button = QPushButton("Refresh", ui.analysis_controls_frame)
    page.refresh_button.setAccessibleName("Refresh historical analysis")
    ui.analysis_controls_layout.addWidget(page.refresh_button)
    page.ai_settings_button = QPushButton("AI settings", ui.analysis_controls_frame)
    def show_settings():
        ui.stacked_widget.setCurrentWidget(ui.settings_page)
        ui.settings_button.setChecked(True)
    page.ai_settings_button.clicked.connect(show_settings)
    ui.analysis_controls_layout.addWidget(page.ai_settings_button)
    page.smoothing_checkbox = QCheckBox("Smooth chart", ui.analysis_controls_frame)
    page.smoothing_checkbox.setToolTip("Visual smoothing only. Statistics and point markers use original bucket averages.")
    ui.analysis_controls_layout.addWidget(page.smoothing_checkbox)
    ui.analysis_range_combo.addItems(["This hour", "Last 24 hours"])
    ui.analysis_subtitle.setText("Review measured changes, supporting evidence, and practical next steps.")
    ui.analysis_graph_subtitle.setText("Average utilisation and temperatures shown separately. Gaps indicate unobserved time.") if hasattr(ui, "analysis_graph_subtitle") else None
    ui.analysis_header_frame.setMaximumHeight(16777215)
    for label in (ui.analysis_graph_summary_cpu, ui.analysis_graph_summary_ram, ui.analysis_graph_summary_disk):
        label.setWordWrap(True)
    # Findings replace the wide five-column table; it stays available to legacy
    # exports and is no longer the primary presentation.
    ui.recommendations_frame.hide()
    ui.bottleneck_status_frame.hide()
    ui.analysis_chart_container.setMinimumHeight(420)
