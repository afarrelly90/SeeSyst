"""Persistent analysis widgets; refresh values without rebuilding the page."""
from html import escape

from PySide6.QtCore import Qt, QSize
from PySide6.QtWidgets import (
    QFrame, QLabel, QPushButton, QVBoxLayout, QHBoxLayout, QGridLayout,
    QCheckBox, QTableWidget, QTableWidgetItem, QHeaderView, QListWidget,
    QListWidgetItem, QTextBrowser, QWidget, QSizePolicy,
)
from app.services.analysis_service import AnalysisService


def update_text(widget, text):
    if widget.text() != text:
        widget.setText(text)


def make_table(parent, headers):
    table = QTableWidget(6, len(headers), parent)
    table.setHorizontalHeaderLabels(headers)
    table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
    table.verticalHeader().hide()
    table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
    table.setWordWrap(False)
    table.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
    table.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
    table.setFixedHeight(6 * 34 + 38)
    for row in range(6):
        table.setRowHeight(row, 34)
        for column in range(len(headers)):
            table.setItem(row, column, QTableWidgetItem("—"))
    return table


def update_table(table, rows):
    # All six rows/items are allocated once. Selection and scroll state survive.
    for row_index, values in enumerate(rows):
        for column, text in enumerate(values):
            item = table.item(row_index, column)
            if item.text() != text:
                item.setText(text)
            item.setToolTip(text)


class MetricCard(QFrame):
    def __init__(self, title, parent):
        super().__init__(parent)
        self.setObjectName("analysis_metric_card")
        self.setFixedHeight(106)
        self.setMinimumWidth(150)
        layout = QVBoxLayout(self)
        layout.setSpacing(3)
        layout.setContentsMargins(10, 8, 10, 8)
        self.title = QLabel(title, self)
        self.value = QLabel("No readings", self)
        font = self.value.font()
        font.setPointSize(19)
        font.setBold(True)
        self.value.setFont(font)
        self.detail = QLabel("Collecting history", self)
        self.status = QLabel("Waiting for monitoring", self)
        for label in (self.title, self.value, self.detail, self.status):
            label.setTextFormat(Qt.TextFormat.PlainText)
            layout.addWidget(label)

    def update_values(self, model, focused):
        update_text(self.value, model["value"])
        update_text(self.detail, model["detail"])
        update_text(self.status, model["status"])
        self.setToolTip(f"{model['label']}: average for the selected time range. {model['detail']}. {model['status']}.")
        state = (focused, model["severity"])
        if getattr(self, "_state", None) != state:
            self._state = state
            self.setProperty("focused", focused)
            self.setProperty("severity", model["severity"])
            self.style().unpolish(self)
            self.style().polish(self)


class AnalysisOverview(QFrame):
    friendly_titles = {
        "CPU temperature excursions": "CPU ran hot at times",
        "GPU temperature excursions": "GPU ran hot at times",
        "Memory pressure signal": "Memory usage was often high",
        "Storage capacity pressure": "Storage is getting full",
        "Partial observation": "More monitoring will give a clearer picture",
        "Unavailable sensors": "Some readings are unavailable",
        "No sustained concern established": "No repeated high readings found",
    }

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("analysis_overview")
        layout = QVBoxLayout(self)
        layout.setSpacing(10)
        self.title = QLabel("At a glance", self)
        font = self.title.font()
        font.setPointSize(16)
        font.setBold(True)
        self.title.setFont(font)
        self.headline = QLabel("A little more monitoring is needed", self)
        self.headline.setWordWrap(True)
        self.headline.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self.headline.setFixedHeight(36)
        heading = QHBoxLayout()
        heading.addWidget(self.title)
        heading.addWidget(self.headline, 1)
        layout.addLayout(heading)
        self.context = QLabel("Selected time range · averages and observed peaks", self)
        self.context.setFixedHeight(26)
        self.context.setTextFormat(Qt.TextFormat.PlainText)
        layout.addWidget(self.context)
        grid = QGridLayout()
        self.cards = {}
        for index, (key, title) in enumerate(AnalysisService.metric_labels.items()):
            card = MetricCard(title, self)
            self.cards[key] = card
            grid.addWidget(card, index // 3, index % 3)
        layout.addLayout(grid)
        self.coverage = QLabel("Collecting monitoring history…", self)
        self.coverage.setWordWrap(True)
        self.coverage.setFixedHeight(42)
        self.coverage.setTextFormat(Qt.TextFormat.PlainText)
        layout.addWidget(self.coverage)
        self.status = QLabel("Loading observations…", self)
        self.status.setWordWrap(True)
        self.status.setFixedHeight(30)
        self.status.setTextFormat(Qt.TextFormat.PlainText)
        layout.addWidget(self.status)
        weekly_title = QLabel("What changed since last week?", self)
        weekly_title.setFont(font)
        layout.addWidget(weekly_title)
        weekly_note = QLabel("Last 7 days compared with the 7 days before · observed averages, through the last complete hour", self)
        weekly_note.setWordWrap(True)
        weekly_note.setFixedHeight(38)
        layout.addWidget(weekly_note)
        self.weekly_table = make_table(self, ["Reading", "Last 7 days", "Week before", "Change"])
        self.weekly_table.setAccessibleName("Weekly comparison of observed averages")
        self.weekly_table.horizontalHeader().setToolTip("Usage changes are percentage points, not relative percentages. About the same means less than 1 point or 1°C change. Missing history is never treated as zero.")
        layout.addWidget(self.weekly_table)
        self.weekly_coverage = QLabel("Collecting weekly history", self)
        self.weekly_coverage.setWordWrap(True)
        self.weekly_coverage.setFixedHeight(52)
        self.weekly_coverage.setTextFormat(Qt.TextFormat.PlainText)
        layout.addWidget(self.weekly_coverage)
        finding_title = QLabel("What to do next", self)
        finding_title.setFont(font)
        layout.addWidget(finding_title)
        self.findings_list = QListWidget(self)
        self.findings_list.setFixedHeight(138)
        self.findings_list.setAccessibleName("Select a finding to see its evidence and next step")
        layout.addWidget(self.findings_list)
        self.finding_detail = QTextBrowser(self)
        self.finding_detail.setOpenExternalLinks(False)
        self.finding_detail.setFixedHeight(124)
        layout.addWidget(self.finding_detail)
        self.finding_items = {}
        self.finding_data = {}
        self.findings_list.currentItemChanged.connect(self._show_finding)
        self.details_button = QPushButton("Show detailed readings", self)
        self.details_button.setCheckable(True)
        self.details_button.toggled.connect(self._toggle_details)
        layout.addWidget(self.details_button, alignment=Qt.AlignmentFlag.AlignLeft)
        self.measurements = make_table(self, ["Reading", "Average", "Usually below", "Highest", "Readings"])
        self.measurements.setAccessibleName("Detailed observed telemetry statistics")
        self.measurements.horizontalHeaderItem(2).setToolTip("Approximate 95th percentile: 95% of valid readings were at or below this value. Histogram resolution is 1°C or 1 percentage point.")
        self.measurements.hide()
        layout.addWidget(self.measurements)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

    def _toggle_details(self, expanded):
        self.measurements.setVisible(expanded)
        self.details_button.setText("Hide detailed readings" if expanded else "Show detailed readings")

    def clear_findings(self):
        # Used only for explicit history deletion, never during a refresh.
        self.findings_list.clear()
        self.finding_items.clear()
        self.finding_data.clear()
        self.finding_detail.clear()
        self._detail_text = None

    def update_findings(self, series, findings):
        count = series.get("statistics", {}).get("sample_count", 0)
        concerns = [f for f in findings if f["severity"] in ("critical", "warning")]
        headline = (self.friendly_titles.get(concerns[0]["title"], concerns[0]["title"]) if len(concerns) == 1 else
                    f"{len(concerns)} things worth checking" if concerns else
                    "A little more monitoring is needed" if count < 100 or series.get("coverage", 0) < .1 else
                    "No repeated high readings found")
        update_text(self.headline, headline)
        updated = series.get("generated_at")
        update_text(self.coverage,
            f"Based on {series.get('observed_seconds', 0) / 3600:.1f} monitored hours · {count:,} readings · "
            f"{series.get('coverage', 0):.0%} of this time range observed. Offline time is unknown."
            + (" Older daily averages appear only in charts, not peak readings." if series.get("legacy_days") else ""))
        self.coverage.setToolTip("Monitoring time is estimated using the nominal 3-second sampling interval." +
                                 (f" Last refreshed {updated:%d %b %Y %H:%M:%S}." if updated else ""))
        selected = self.findings_list.currentItem()
        selected_key = selected.data(Qt.ItemDataRole.UserRole) if selected else None
        old_scroll = self.findings_list.verticalScrollBar().value()
        occurrences, ordered, data = {}, [], {}
        self.findings_list.blockSignals(True)
        for finding in findings:
            title = finding["title"]
            number = occurrences.get(title, 0)
            occurrences[title] = number + 1
            key = f"{title}:{number}"
            item = self.finding_items.get(key)
            if item is None:
                item = QListWidgetItem()
                item.setData(Qt.ItemDataRole.UserRole, key)
                item.setSizeHint(QSize(0, 31))
                self.finding_items[key] = item
            priority = {"critical": "Needs attention", "warning": "Worth checking", "info": "Info"}[finding["severity"]]
            item.setText(f"{priority} · {self.friendly_titles.get(title, title)}")
            item.setToolTip(finding["evidence"])
            ordered.append(key)
            data[key] = finding
        for key in list(self.finding_items):
            if key not in data:
                item = self.finding_items.pop(key)
                self.findings_list.takeItem(self.findings_list.row(item))
        for index, key in enumerate(ordered):
            item = self.finding_items[key]
            row = self.findings_list.row(item)
            if row != index:
                if row >= 0:
                    self.findings_list.takeItem(row)
                self.findings_list.insertItem(index, item)
        self.finding_data = data
        key = selected_key if selected_key in data else ordered[0] if ordered else None
        self.findings_list.setCurrentItem(self.finding_items[key] if key else None)
        self.findings_list.blockSignals(False)
        self.findings_list.verticalScrollBar().setValue(old_scroll)
        self._show_finding()

    def _show_finding(self, *_args):
        selected = self.findings_list.currentItem()
        finding = self.finding_data.get(selected.data(Qt.ItemDataRole.UserRole)) if selected else None
        text = (f"<b>What we saw:</b> {escape(finding['evidence'])}<br>"
                f"<b>Next step:</b> {escape(finding['action'])}<br>"
                f"<b>History quality:</b> {escape(finding['confidence'])}" if finding else "No findings for this selection.")
        if text != getattr(self, "_detail_text", None):
            self._detail_text = text
            scrollbar = self.finding_detail.verticalScrollBar()
            position = scrollbar.value()
            self.finding_detail.setHtml(text)
            scrollbar.setValue(position)

    def update_measurements(self, rows):
        # Callers supply all metrics so focus changes never resize the table.
        update_table(self.measurements, rows)

    def update_overview(self, service, series, context):
        focus = set(series.get("keys", service.analysis_keys))
        update_text(self.context, f"{context[0]} · {context[1]} focus · averages and observed peaks")
        for model in service.overview_metrics(series):
            self.cards[model["key"]].update_values(model, model["key"] in focus)
        self.update_findings(series, service.findings(series))
        self.update_measurements(service.measurement_rows({**series, "keys": service.analysis_keys}))
        rows = service.weekly_rows(series)
        update_table(self.weekly_table, [(row["label"], row["current_text"], row["previous_text"], row["change_text"]) for row in rows])
        for index, row in enumerate(rows):
            for column in range(4):
                item = self.weekly_table.item(index, column)
                font = item.font()
                font.setBold(len(focus) < len(service.analysis_keys) and row["key"] in focus)
                item.setFont(font)
        update_text(self.weekly_coverage, service.weekly_summary(series))


def install_analysis_controls(page):
    ui = page.ui
    page.overview = AnalysisOverview(ui.analysis_scroll_contents)
    ui.analysis_scroll_contents_layout.insertWidget(0, page.overview)
    from app.pages.resource_panel import ResourcePanel
    page.resource_panel = ResourcePanel(ui.analysis_scroll_contents, historical=True)
    ui.analysis_scroll_contents_layout.insertWidget(1, page.resource_panel)
    actions = QWidget(ui.analysis_header_frame)
    actions_layout = QHBoxLayout(actions)
    actions_layout.setContentsMargins(12, 0, 12, 0)
    page.refresh_button = QPushButton("Refresh readings", actions)
    page.refresh_button.setAccessibleName("Refresh historical analysis")
    actions_layout.addWidget(page.refresh_button)
    page.bottlenecks_button = QPushButton("Bottlenecks && upgrades", actions)
    page.bottlenecks_button.clicked.connect(page.bottlenecks_requested)
    actions_layout.addWidget(page.bottlenecks_button)
    page.ai_settings_button = QPushButton("AI settings", actions)
    def show_settings():
        ui.stacked_widget.setCurrentWidget(ui.settings_page)
        ui.settings_button.setChecked(True)
    page.ai_settings_button.clicked.connect(show_settings)
    actions_layout.addWidget(page.ai_settings_button)
    page.smoothing_checkbox = QCheckBox("Smooth chart", actions)
    page.smoothing_checkbox.setToolTip("Visual smoothing only. Statistics and point markers use original bucket averages.")
    actions_layout.addWidget(page.smoothing_checkbox)
    actions_layout.addStretch()
    ui.analysis_header_frame_layout.addWidget(actions)
    ui.analysis_range_combo.addItems(["This hour", "Last 24 hours"])
    ui.analysis_range_label.setMinimumWidth(90)
    ui.analysis_range_label.setMaximumWidth(110)
    ui.analysis_metric_label.setMinimumWidth(50)
    ui.analysis_metric_label.setMaximumWidth(70)
    ui.show_boxes_analysis.setMaximumWidth(440)
    ui.show_boxes_analysis.setMaximumHeight(76)
    ui.analysis_subtitle.setText("See what needs attention, what changed, and what to do next.")
    ui.analysis_graph_title.setText("Explore the readings")
    ui.analysis_graph_subtitle.setText("Choose a chart tab. Values are observed averages; gaps mean monitoring data is missing.")
    ui.analysis_header_frame.setMaximumHeight(16777215)
    ui.analysis_header_frame.setMinimumHeight(0)
    for label in (ui.analysis_graph_summary_cpu, ui.analysis_graph_summary_ram, ui.analysis_graph_summary_disk):
        label.hide()  # At-a-glance cards replace these duplicate summaries.
    ui.recommendations_frame.hide()
    ui.bottleneck_status_frame.hide()
    ui.analysis_chart_container.setMinimumHeight(0)
    ui.analysis_chart_container.setFixedHeight(356)
    ui.analysis_chart_placeholder.setFixedHeight(32)
    ui.analysis_chart_placeholder.setWordWrap(True)
    ui.ai_analysis_outputs.setFixedHeight(300)
    ui.ai_analysis_outputs.setTabText(1, "Findings")
    ui.ai_analysis_outputs.setTabText(2, "Next steps")
    ui.ai_analysis_subtitle.setText("Main finding, meaningful changes, and prioritised next steps. AI interpretations need checking against the readings.")
    for output in (ui.ai_summary_output, ui.ai_issues_output, ui.ai_recommendations_output):
        output.document().setDocumentMargin(14)
        output.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
    ui.ai_analysis_context_frame.setMaximumWidth(16777215)
    ui.ai_analysis_context_frame.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
    ui.ai_analysis_frame_layout.setAlignment(ui.ai_analysis_context_frame, Qt.AlignmentFlag(0))
    ui.ai_analysis_context_layout.setColumnStretch(1, 1)
    ui.ai_analysis_range_title.setText("Report")
    ui.run_ai_analysis_button.setMaximumWidth(240)
    ui.run_ai_analysis_button.setMinimumWidth(210)
    ui.ai_analysis_range_value.setWordWrap(True)
    ui.ai_analysis_range_value.setTextFormat(Qt.TextFormat.PlainText)
    ui.ai_analysis_range_value.setFixedHeight(44)
    ui.ai_analysis_status_value.setWordWrap(True)
    ui.ai_analysis_status_value.setTextFormat(Qt.TextFormat.PlainText)
    ui.ai_analysis_status_value.setFixedHeight(36)
