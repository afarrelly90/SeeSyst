import os
from datetime import datetime, timedelta

from PySide6.QtCore import QTimer, Qt
from PySide6.QtWidgets import QHeaderView, QTableWidgetItem

from app.services.database_service import (
    get_alert_history,
    get_analysis_report_history,
    get_cleanup_history,
)
from app.services.settings_service import (
    alert_history_enabled,
    cleanup_history_enabled,
    report_export_history_enabled,
)
from app.services.utilities import format_metric, size_fmt, epoch_to_datetime

VIEW_ALL = 0
VIEW_ALERTS = 1
VIEW_CLEANUPS = 2
VIEW_REPORTS = 3

RANGE_24H = 0
RANGE_7D = 1
RANGE_30D = 2


class HistoryPage:
    BASE_SUBTITLE = "Review scans, alerts, and cleanup actions over time."

    def __init__(self, ui):
        self.ui = ui
        self.setup_table()
        self.reset_totals()
        self.bind_signals()
        self.refresh()

    def update_logging_notice(self):
        subtitle = getattr(self.ui, "history_subtitle", None)
        if subtitle is None:
            return

        disabled = []
        if not cleanup_history_enabled():
            disabled.append("cleanup scans")
        if not alert_history_enabled():
            disabled.append("monitoring alerts")
        if not report_export_history_enabled():
            disabled.append("analysis report exports")

        if not disabled:
            subtitle.setText(self.BASE_SUBTITLE)
            return

        disabled_text = ", ".join(disabled)
        subtitle.setText(
            f"{self.BASE_SUBTITLE}\n\nLogging is currently disabled for: {disabled_text}. "
            "\nEnable these in Settings > Logging to save new events."
        )

    def setup_table(self):
        t = self.ui.history_table
        t.setColumnCount(4)
        t.setHorizontalHeaderLabels(["Date / Time", "Type", "Details", "Result"])
        t.setEditTriggers(t.EditTrigger.NoEditTriggers)
        t.setSelectionBehavior(t.SelectionBehavior.SelectRows)
        t.setSelectionMode(t.SelectionMode.SingleSelection)
        t.setSortingEnabled(False)
        t.verticalHeader().setVisible(False)
        t.setWordWrap(True)
        header = t.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)

    def bind_signals(self):
        self.ui.history_refresh_button.clicked.connect(self.refresh)
        self.ui.history_view_combo.currentIndexChanged.connect(self.refresh)
        self.ui.history_range_combo.currentIndexChanged.connect(self.refresh)
        self.ui.stacked_widget.currentChanged.connect(self.on_page_changed)

    def on_page_changed(self, index):
        current_widget = self.ui.stacked_widget.widget(index)
        if current_widget is self.ui.history_page:
            QTimer.singleShot(0, self.refresh)

    def refresh(self):
        self.update_logging_notice()
        view_idx = self.ui.history_view_combo.currentIndex()
        cutoff = self.get_cutoff()
        cleanup_rows, cleanup_totals = self.collect_cleanup_rows(cutoff)
        alert_rows, alert_totals = self.collect_alert_rows(cutoff)
        report_rows, report_totals = self.collect_report_rows(cutoff)
        rows = []

        self.update_totals(view_idx, cleanup_totals, alert_totals, report_totals)

        if view_idx in (VIEW_ALL, VIEW_ALERTS):
            rows.extend(alert_rows)

        if view_idx in (VIEW_ALL, VIEW_CLEANUPS):
            rows.extend(cleanup_rows)

        if view_idx in (VIEW_ALL, VIEW_REPORTS):
            rows.extend(report_rows)

        if not rows:
            if view_idx == VIEW_ALERTS:
                self.show_placeholder("No monitoring alerts recorded yet.")
            elif view_idx == VIEW_REPORTS:
                self.show_placeholder("No analysis reports recorded yet.")
            else:
                self.show_placeholder("No records found for the selected filters.")
            return

        rows.sort(key=lambda r: r[0], reverse=True)
        self.populate_table(rows)

    def get_cutoff(self):
        idx = self.ui.history_range_combo.currentIndex()
        now = datetime.now()
        if idx == RANGE_24H:
            return now - timedelta(hours=24)
        if idx == RANGE_7D:
            return now - timedelta(days=7)
        if idx == RANGE_30D:
            return now - timedelta(days=30)
        return None

    def format_history_timestamp(self, ts, fallback):
        if ts is None:
            return fallback or ""
        return ts.strftime("%d/%m/%Y %H:%M")

    def collect_cleanup_rows(self, cutoff):
        rows = []
        totals = {
            "cleanup_scans": 0,
            "files_deleted": 0,
            "space_freed": 0,
            "areas_cleaned": set(),
        }

        for rec in get_cleanup_history():
            _, ts_str, targets, files_found, files_deleted, size_deleted = rec
            ts = epoch_to_datetime(ts_str)
            if cutoff and (ts is None or ts < cutoff):
                continue
            display_ts = self.format_history_timestamp(ts, ts_str)

            files_deleted = int(files_deleted or 0)
            size_deleted = int(size_deleted or 0)
            totals["cleanup_scans"] += 1
            totals["files_deleted"] += files_deleted
            totals["space_freed"] += size_deleted
            if targets:
                totals["areas_cleaned"].update(
                    target.strip() for target in targets.split(",") if target.strip()
                )

            details = f"Areas: {targets}" if targets else "Areas: Unavailable"
            if files_deleted > 0:
                result = f"{files_deleted} file(s) deleted  |  {size_fmt(size_deleted)} saved"
            elif int(files_found or 0) > 0:
                result = f"{int(files_found)} file(s) found, none deleted"
            else:
                result = "No files found"
            rows.append((ts or datetime.min, display_ts, "Cleanup Scan", details, result))
        return rows, totals

    def collect_alert_rows(self, cutoff):
        rows = []
        totals = {
            "alerts": 0,
            "critical": 0,
            "warning": 0,
        }

        for rec in get_alert_history():
            (
                _,
                ts_str,
                metric_key,
                metric_label,
                severity,
                value,
                threshold,
                active_seconds,
                unit,
            ) = rec
            ts = epoch_to_datetime(ts_str)
            if cutoff and (ts is None or ts < cutoff):
                continue
            display_ts = self.format_history_timestamp(ts, ts_str)

            severity_text = (severity or "warning").lower()
            totals["alerts"] += 1
            if severity_text == "critical":
                totals["critical"] += 1
            else:
                totals["warning"] += 1

            label = metric_label or metric_key or "Metric"
            value_text = format_metric(value, unit)
            threshold_text = format_metric(threshold, unit)
            duration_minutes = max(1, int(active_seconds or 0) // 60)

            details = f"{label} at {value_text} (threshold {threshold_text})"
            result = f"{severity_text.title()} alert sustained for ~{duration_minutes} min"
            rows.append((ts or datetime.min, display_ts, "Monitoring Alert", details, result))

        return rows, totals

    def collect_report_rows(self, cutoff):
        rows = []
        totals = {
            "reports": 0,
            "with_ai": 0,
            "last_30_days": 0,
        }
        now = datetime.now()
        thirty_days_ago = now - timedelta(days=30)

        for rec in get_analysis_report_history():
            _, ts_str, range_text, metric_text, file_path, ai_included = rec
            ts = epoch_to_datetime(ts_str)
            if cutoff and (ts is None or ts < cutoff):
                continue
            display_ts = self.format_history_timestamp(ts, ts_str)

            totals["reports"] += 1
            if bool(ai_included):
                totals["with_ai"] += 1
            if ts and ts >= thirty_days_ago:
                totals["last_30_days"] += 1

            range_label = range_text or "Unavailable"
            metric_label = metric_text or "Unavailable"
            ai_text = "with AI analysis" if bool(ai_included) else ""

            details = f"Range: {range_label}  |  Focus: {metric_label}"
            if ai_text:
                details = f"{details} {ai_text}"

            if file_path:
                file_name = os.path.basename(file_path)
                result = f"Exported {file_name}"
            else:
                result = "Report generated"

            rows.append((ts or datetime.min, display_ts, "Analysis Report", details, result))

        return rows, totals

    def reset_totals(self):
        self.ui.cleanup_scans_title.setText("Cleanup Scans")
        self.ui.cleanup_scans_value.setText("0")
        self.ui.total_space_freed_title.setText("Total Space Freed")
        self.ui.total_space_freed_value.setText("0 B")
        self.ui.total_alerts_title.setText("Areas Cleaned")
        self.ui.total_alerts_value.setText("0")

    def update_totals(self, view_idx, cleanup_totals, alert_totals, report_totals=None):
        self.reset_totals()
        report_totals = report_totals or {"reports": 0, "with_ai": 0, "last_30_days": 0}

        if view_idx == VIEW_ALL:
            self.ui.cleanup_scans_title.setText("Total Cleanups")
            self.ui.cleanup_scans_value.setText(str(cleanup_totals["cleanup_scans"]))
            self.ui.total_space_freed_title.setText("Total Alerts")
            self.ui.total_space_freed_value.setText(str(alert_totals["alerts"]))
            self.ui.total_alerts_title.setText("Total Reports")
            self.ui.total_alerts_value.setText(str(report_totals["reports"]))
            return

        if view_idx == VIEW_ALERTS:
            self.ui.cleanup_scans_title.setText("Monitoring Alerts")
            self.ui.cleanup_scans_value.setText(str(alert_totals["alerts"]))
            self.ui.total_space_freed_title.setText("Critical Alerts")
            self.ui.total_space_freed_value.setText(str(alert_totals["critical"]))
            self.ui.total_alerts_title.setText("Warnings")
            self.ui.total_alerts_value.setText(str(alert_totals["warning"]))
            return

        if view_idx == VIEW_REPORTS:
            self.ui.cleanup_scans_title.setText("Analysis Reports")
            self.ui.cleanup_scans_value.setText(str(report_totals["reports"]))
            self.ui.total_space_freed_title.setText("Reports Exported")
            self.ui.total_space_freed_value.setText(str(report_totals["with_ai"]))
            self.ui.total_alerts_title.setText("Last 30 Days")
            self.ui.total_alerts_value.setText(str(report_totals["last_30_days"]))
            return

        self.ui.cleanup_scans_title.setText("Cleanup Scans")
        self.ui.cleanup_scans_value.setText(str(cleanup_totals["cleanup_scans"]))
        self.ui.total_space_freed_title.setText("Total Space Freed")
        self.ui.total_space_freed_value.setText(size_fmt(cleanup_totals["space_freed"]))
        self.ui.total_alerts_title.setText("Areas Cleaned")
        self.ui.total_alerts_value.setText(str(len(cleanup_totals["areas_cleaned"])))

    def show_placeholder(self, message):
        t = self.ui.history_table
        t.clearSpans()
        t.setRowCount(1)
        item = QTableWidgetItem(message)
        item.setFlags(Qt.ItemFlag.ItemIsEnabled)
        item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
        t.setItem(0, 0, item)
        t.setSpan(0, 0, 1, 4)
        QTimer.singleShot(0, self.update_table_layout)

    def populate_table(self, rows):
        t = self.ui.history_table
        t.clearSpans()
        t.setRowCount(len(rows))
        for row_idx, (_, ts_str, event_type, details, result) in enumerate(rows):
            for col, (text, align) in enumerate([
                (ts_str,     Qt.AlignmentFlag.AlignCenter),
                (event_type, Qt.AlignmentFlag.AlignCenter),
                (details,    Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter),
                (result,     Qt.AlignmentFlag.AlignCenter),
            ]):
                item = QTableWidgetItem(text)
                item.setFlags(Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable)
                item.setTextAlignment(align)
                t.setItem(row_idx, col, item)

        QTimer.singleShot(0, self.update_table_layout)

    def update_table_layout(self):
        t = self.ui.history_table
        header = t.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
        t.resizeRowsToContents()
        t.viewport().update()
