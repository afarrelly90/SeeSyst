"""Persistent analysis widgets; refresh values without rebuilding the page."""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QFrame, QLabel, QPushButton, QVBoxLayout, QHBoxLayout, QGridLayout,
    QCheckBox, QTableWidget, QTableWidgetItem, QHeaderView, QWidget, QSizePolicy,
)
from app.services.analysis_service import AnalysisService
from app.pages.upgrade_widgets import Card, Disclosure, Meter, SensorAccessBanner, text_label, tone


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


class MetricCard(Card):
    """One reading: average, typical ceiling and a plain-language status badge."""

    def __init__(self, title, parent):
        super().__init__(parent=parent)
        self.setObjectName("analysis_metric_card")
        self.setFixedHeight(118)
        self.setMinimumWidth(150)
        self.box.setSpacing(4)
        row = QHBoxLayout()
        self.title = text_label(title, "eyebrow")
        self.status = text_label("Waiting", "badge")
        row.addWidget(self.title, 1)
        row.addWidget(self.status)
        self.box.addLayout(row)
        self.value = text_label("No readings", "metric")
        self.detail = text_label("Collecting history", "muted")
        self.meter = Meter(self)
        self.box.addWidget(self.value)
        self.box.addWidget(self.detail)
        self.box.addStretch()
        self.box.addWidget(self.meter)

    def update_values(self, model, focused):
        update_text(self.value, model["value"])
        update_text(self.detail, model["detail"])
        update_text(self.status, model["status"])
        self.setToolTip(f"{model['label']}: average for the selected time range. {model['detail']}. {model['status']}. "
                        "The bar shows how often readings reached the alert level.")
        state = {"critical": "critical", "warning": "warning"}.get(model["severity"], "quiet")
        tone(self.status, state if model["severity"] != "info" or model["status"] != "Below the alert level" else "good")
        tone(self, state if state != "quiet" else "")
        fraction = model.get("high_fraction")
        # Scale so 20% of readings at the alert level fills the bar; the exact share is in the tooltip/detail.
        self.meter.set_value(min(1.0, (fraction or 0) * 5), state if state != "quiet" else "accent")
        if self.property("focused") != focused:
            self.setProperty("focused", focused)
            for label in (self.title, self.value, self.detail):
                label.setEnabled(focused)


class FindingCard(Card):
    """A finding that needs attention: what was seen, and what to do about it."""

    def __init__(self, parent=None):
        super().__init__(parent=parent)
        self.setObjectName("analysis_finding")
        row = QHBoxLayout()
        self.title = text_label("", "section")
        self.badge = text_label("", "badge")
        row.addWidget(self.title, 1)
        row.addWidget(self.badge, 0, Qt.AlignmentFlag.AlignTop)
        self.box.addLayout(row)
        self.evidence = text_label("", "muted")
        self.action = text_label("")
        self.box.addWidget(self.evidence)
        self.box.addWidget(self.action)

    def update_finding(self, title, finding):
        update_text(self.title, title)
        update_text(self.badge, SEVERITY_TEXT[finding["severity"]])
        update_text(self.evidence, finding["evidence"])
        update_text(self.action, "Next step: " + finding["action"])
        self.setToolTip("History quality: " + finding["confidence"])
        state = {"critical": "critical", "warning": "warning"}.get(finding["severity"], "accent")
        tone(self, state)
        tone(self.badge, state if state != "accent" else "quiet")


SEVERITY_TEXT = {"critical": "Needs attention", "warning": "Worth checking", "info": "Note"}


class AnalysisOverview(QFrame):
    friendly_titles = {
        "CPU temperature excursions": "CPU ran hot at times",
        "GPU temperature excursions": "GPU ran hot at times",
        "Memory pressure signal": "Memory usage was often high",
        "Storage capacity pressure": "Storage is getting full",
        "Storage growth": "Storage use is growing",
        "CPU frequently busy": "Processor was often busy",
        "GPU frequently busy": "Graphics card worked hard (normal while gaming)",
        "VRAM pressure signal": "Graphics memory was often nearly full",
        "Available memory": "Lowest free memory",
        "Free storage": "Free storage space",
        "Partial observation": "More monitoring will give a clearer picture",
        "Unavailable sensors": "Some readings are unavailable",
        "No sustained concern established": "No repeated high readings found",
        "Collecting data": "No readings yet for this period",
        "More readings needed": "Not enough readings yet",
    }
    max_cards = 4
    max_notes = 6

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("analysis_overview")
        layout = QVBoxLayout(self)
        layout.setSpacing(12)
        layout.setContentsMargins(16, 16, 16, 16)

        from PySide6.QtCore import QUrl
        from PySide6.QtGui import QDesktopServices
        self.sensor_banner = SensorAccessBanner(lambda url: QDesktopServices.openUrl(QUrl(url)))

        # 1. The main takeaway always comes first.
        self.verdict = Card()
        self.verdict.setObjectName("analysis_verdict")
        top = QHBoxLayout()
        self.title = text_label("Main takeaway", "eyebrow")
        self.verdict_badge = text_label("Loading", "badge")
        top.addWidget(self.title, 1)
        top.addWidget(self.verdict_badge)
        self.verdict.box.addLayout(top)
        self.headline = text_label("A little more monitoring is needed", "title")
        self.headline.setMinimumHeight(30)
        self.lead = text_label("", "body")
        self.next_step = text_label("", "body")
        self.also = text_label("", "muted")
        for label in (self.headline, self.lead, self.next_step, self.also):
            self.verdict.box.addWidget(label)
        tone(self.verdict, "accent")
        layout.addWidget(self.verdict)
        layout.addWidget(self.sensor_banner)

        # 2. The readings that support it.
        heading = QHBoxLayout()
        heading.addWidget(text_label("Your readings", "headline"))
        heading.addStretch()
        self.context = text_label("Selected time range", "muted")
        self.context.setWordWrap(False)
        heading.addWidget(self.context)
        layout.addLayout(heading)
        grid = QGridLayout()
        grid.setSpacing(10)
        self.cards = {}
        for index, (key, title) in enumerate(AnalysisService.metric_labels.items()):
            card = MetricCard(title, self)
            self.cards[key] = card
            grid.addWidget(card, index // 3, index % 3)
        layout.addLayout(grid)
        self.coverage = text_label("Collecting monitoring history…", "muted")
        self.coverage.setMinimumHeight(20)
        layout.addWidget(self.coverage)
        self.status = text_label("Loading observations…", "muted")
        self.status.setMinimumHeight(20)
        layout.addWidget(self.status)

        # 3. Everything that needs a look, each with a next step.
        self.findings_title = text_label("Also worth checking", "headline")
        layout.addWidget(self.findings_title)
        self.finding_cards = [FindingCard(self) for _index in range(self.max_cards)]
        for card in self.finding_cards:
            card.hide()
            layout.addWidget(card)
        self.other_notes = Disclosure("Other notes")
        self.note_labels = [text_label("", "muted") for _index in range(self.max_notes)]
        for note in self.note_labels:
            self.other_notes.content.addWidget(note)
        layout.addWidget(self.other_notes)
        self.finding_data = {}

        # 4. What changed: one line, the table on request.
        layout.addWidget(text_label("What changed since last week", "headline"))
        self.weekly_headline = text_label("Collecting weekly history.")
        layout.addWidget(self.weekly_headline)
        self.weekly_details = Disclosure("Compare every reading")
        self.weekly_table = make_table(self, ["Reading", "Last 7 days", "Week before", "Change"])
        self.weekly_table.setAccessibleName("Weekly comparison of observed averages")
        self.weekly_table.horizontalHeader().setToolTip("Usage changes are percentage points, not relative percentages. About the same means less than 1 point or 1°C change. Missing history is never treated as zero.")
        self.weekly_details.content.addWidget(self.weekly_table)
        self.weekly_coverage = text_label("Collecting weekly history", "muted")
        self.weekly_details.content.addWidget(self.weekly_coverage)
        layout.addWidget(self.weekly_details)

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
        self.finding_data = {}
        for card in self.finding_cards:
            card.hide()
        for note in self.note_labels:
            note.clear()
        self.other_notes.hide()

    def friendly(self, finding):
        return self.friendly_titles.get(finding["title"], finding["title"])

    def update_findings(self, series, findings):
        count = series.get("statistics", {}).get("sample_count", 0)
        concerns = [f for f in findings if f["severity"] in ("critical", "warning")]
        notes = [f for f in findings if f["severity"] not in ("critical", "warning")]
        thin = count < 100 or series.get("coverage", 0) < .1
        if concerns:
            top = concerns[0]
            headline, lead, step = self.friendly(top), top["evidence"], "Next step: " + top["action"]
            badge, state = (f"{len(concerns)} things to check" if len(concerns) > 1 else "1 thing to check"), \
                ("critical" if top["severity"] == "critical" else "warning")
            also = ""
        elif not count:
            headline, lead = "No readings yet for this period", notes[0]["evidence"] if notes else ""
            step, badge, state, also = "Next step: keep monitoring on, then check back in a few minutes.", "No data", "accent", ""
        elif thin:
            headline = "Nothing stands out yet"
            lead = f"Only {series.get('observed_seconds', 0) / 3600:.1f} hours of readings so far, so the picture is incomplete."
            step = "Next step: leave monitoring on while you game or work normally, then check back."
            badge, state, also = "Early picture", "accent", ""
        else:
            headline = "Your PC looks healthy for this period"
            lead = "No reading reached its alert level often enough to be worth acting on."
            step, badge, state, also = "Nothing to do. Check back after heavier use or a change to your setup.", "All clear", "good", ""
        update_text(self.headline, headline)
        update_text(self.lead, lead)
        update_text(self.next_step, step)
        update_text(self.also, also)
        self.also.setVisible(bool(also))
        self.lead.setVisible(bool(lead))
        update_text(self.verdict_badge, badge)
        tone(self.verdict, state)
        tone(self.verdict_badge, state if state in ("warning", "critical", "good") else "quiet")
        updated = series.get("generated_at")
        update_text(self.coverage,
            f"Based on {series.get('observed_seconds', 0) / 3600:.1f} monitored hours ({series.get('coverage', 0):.0%} of this period, "
            f"{count:,} readings). Time when the PC was off or monitoring was paused is not included."
            + (" Older daily averages appear only in the charts." if series.get("legacy_days") else ""))
        self.coverage.setToolTip("Monitoring time is estimated using the nominal 3-second sampling interval." +
                                 (f" Last refreshed {updated:%d %b %Y %H:%M:%S}." if updated else ""))
        self.finding_data = {f"{finding['title']}:{index}": finding for index, finding in enumerate(findings)}
        rest = concerns[1:]
        for index, card in enumerate(self.finding_cards):
            if index < len(rest):
                card.update_finding(self.friendly(rest[index]), rest[index])
            card.setVisible(index < len(rest))
        self.findings_title.setVisible(bool(rest))
        shown = notes[:self.max_notes]
        for index, label in enumerate(self.note_labels):
            if index < len(shown):
                update_text(label, f"{self.friendly(shown[index])}: {shown[index]['evidence']} {shown[index]['action']}")
            label.setVisible(index < len(shown))
        self.other_notes.setVisible(bool(shown))
        update_text(self.other_notes.toggle, f"Other notes ({len(shown)})")

    def update_measurements(self, rows):
        # Callers supply all metrics so focus changes never resize the table.
        update_table(self.measurements, rows)

    def update_overview(self, service, series, context):
        focus = set(series.get("keys", service.analysis_keys))
        update_text(self.context, f"{context[0]} · {context[1]} · averages, with the level 95% of readings stayed under")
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
        update_text(self.weekly_headline, weekly_headline(rows))
        update_text(self.weekly_coverage, service.weekly_summary(series))


def weekly_headline(rows):
    """One sentence that names only the readings that actually moved."""
    changed = [row for row in rows if row.get("delta") is not None and abs(row["delta"]) >= 1]
    compared = [row for row in rows if row.get("delta") is not None]
    if not compared:
        return "Not enough history in both weeks to compare yet. Keep monitoring on for a fuller comparison."
    if not changed:
        return "Everything is about the same as the week before."
    changed.sort(key=lambda row: abs(row["delta"]), reverse=True)
    parts = []
    for row in changed[:3]:
        amount = row["change_text"].split(" · ")[0].lstrip("+-")
        parts.append(f"{row['label']} {'rose' if row['delta'] > 0 else 'fell'} {amount}")
    rest = len(compared) - len(changed)
    text = ", ".join(parts[:-1]) + (" and " if len(parts) > 1 else "") + parts[-1]
    return text[0].upper() + text[1:] + (". Everything else is about the same." if rest else ".")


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
