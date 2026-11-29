from datetime import datetime

import app.pages.history_page as history_mod
from app.pages.history_page import HistoryPage


class DummyCombo:
    def __init__(self, index=0):
        self._index = index

    def currentIndex(self):
        return self._index


class DummyLabel:
    def __init__(self):
        self.text = ""

    def setText(self, value):
        self.text = value


class DummyUi:
    def __init__(self):
        self.history_range_combo = DummyCombo(0)
        self.history_subtitle = DummyLabel()
        self.cleanup_scans_title = DummyLabel()
        self.cleanup_scans_value = DummyLabel()
        self.total_space_freed_title = DummyLabel()
        self.total_space_freed_value = DummyLabel()
        self.total_alerts_title = DummyLabel()
        self.total_alerts_value = DummyLabel()


def make_page():
    page = HistoryPage.__new__(HistoryPage)
    page.ui = DummyUi()
    return page


def test_format_history_timestamp_uses_fallback_when_none():
    page = make_page()

    assert page.format_history_timestamp(None, "raw-ts") == "raw-ts"
    assert page.format_history_timestamp(None, None) == ""


def test_get_cutoff_respects_selected_range(monkeypatch):
    fixed_now = datetime(2026, 4, 9, 12, 0)

    class FakeDateTime:
        @staticmethod
        def now():
            return fixed_now

    monkeypatch.setattr(history_mod, "datetime", FakeDateTime)
    page = make_page()

    page.ui.history_range_combo = DummyCombo(history_mod.RANGE_24H)
    assert page.get_cutoff() == datetime(2026, 4, 8, 12, 0)

    page.ui.history_range_combo = DummyCombo(history_mod.RANGE_7D)
    assert page.get_cutoff() == datetime(2026, 4, 2, 12, 0)

    page.ui.history_range_combo = DummyCombo(history_mod.RANGE_30D)
    assert page.get_cutoff() == datetime(2026, 3, 10, 12, 0)

    page.ui.history_range_combo = DummyCombo(99)
    assert page.get_cutoff() is None


def test_collect_cleanup_rows_builds_totals_and_results(monkeypatch):
    page = make_page()

    records = [
        (1, "1760000000", "Temp, Logs", 5, 2, 2048),
        (2, "1760003600", "Caches", 3, 0, 0),
        (3, "1760007200", None, 0, 0, 0),
    ]
    monkeypatch.setattr(history_mod, "get_cleanup_history", lambda: records)

    rows, totals = page.collect_cleanup_rows(cutoff=None)

    assert len(rows) == 3
    assert totals["cleanup_scans"] == 3
    assert totals["files_deleted"] == 2
    assert totals["space_freed"] == 2048
    assert totals["areas_cleaned"] == {"Temp", "Logs", "Caches"}

    results = [r[4] for r in rows]
    assert any("deleted" in text for text in results)
    assert any("none deleted" in text for text in results)
    assert any(text == "No files found" for text in results)


def test_collect_alert_rows_counts_severity_and_formats_values(monkeypatch):
    page = make_page()

    records = [
        (1, "1760000000", "cpu", "CPU", "critical", 95, 90, 600, "percent"),
        (2, "1760003600", "gpu_temp", "GPU Temp", "warning", 85, 80, 120, "temp"),
    ]
    monkeypatch.setattr(history_mod, "get_alert_history", lambda: records)

    rows, totals = page.collect_alert_rows(cutoff=None)

    assert len(rows) == 2
    assert totals == {"alerts": 2, "critical": 1, "warning": 1}
    assert rows[0][2] == "Monitoring Alert"
    assert "threshold" in rows[0][3]
    assert "sustained" in rows[0][4]


def test_collect_report_rows_counts_and_formats(monkeypatch):
    page = make_page()

    records = [
        (1, "1760000000", "Last 7 days", "All Metrics", "C:/tmp/report-a.txt", 1),
        (2, "1760003600", "Last 30 days", "Thermals", "", 0),
    ]
    monkeypatch.setattr(history_mod, "get_analysis_report_history", lambda: records)

    rows, totals = page.collect_report_rows(cutoff=None)

    assert len(rows) == 2
    assert totals["reports"] == 2
    assert totals["with_ai"] == 1
    assert rows[0][2] == "Analysis Report"
    assert "Range:" in rows[0][3]
    assert " |  Focus: " in rows[0][3]
    assert "Exported" in rows[0][4]


def test_update_totals_for_alerts_and_reports_and_cleanup():
    page = make_page()

    cleanup_totals = {"cleanup_scans": 4, "space_freed": 4096, "areas_cleaned": {"Temp", "Logs"}}
    alert_totals = {"alerts": 5, "critical": 2, "warning": 3}
    report_totals = {"reports": 3, "with_ai": 2, "last_30_days": 1}

    page.update_totals(history_mod.VIEW_ALL, cleanup_totals, alert_totals, report_totals)
    assert page.ui.cleanup_scans_title.text == "Total Cleanups"
    assert page.ui.cleanup_scans_value.text == "4"
    assert page.ui.total_space_freed_title.text == "Total Alerts"
    assert page.ui.total_space_freed_value.text == "5"
    assert page.ui.total_alerts_title.text == "Total Reports"
    assert page.ui.total_alerts_value.text == "3"

    page.update_totals(history_mod.VIEW_ALERTS, cleanup_totals, alert_totals)
    assert page.ui.cleanup_scans_title.text == "Monitoring Alerts"
    assert page.ui.cleanup_scans_value.text == "5"
    assert page.ui.total_space_freed_value.text == "2"
    assert page.ui.total_alerts_value.text == "3"

    page.update_totals(history_mod.VIEW_REPORTS, cleanup_totals, alert_totals, report_totals)
    assert page.ui.cleanup_scans_title.text == "Analysis Reports"
    assert page.ui.cleanup_scans_value.text == "3"
    assert page.ui.total_space_freed_value.text == "2"
    assert page.ui.total_alerts_value.text == "1"

    page.update_totals(history_mod.VIEW_CLEANUPS, cleanup_totals, alert_totals)
    assert page.ui.cleanup_scans_title.text == "Cleanup Scans"
    assert page.ui.cleanup_scans_value.text == "4"
    assert page.ui.total_space_freed_value.text == "4.00 KB"
    assert page.ui.total_alerts_value.text == "2"


def test_update_logging_notice_shows_disabled_categories(monkeypatch):
    page = make_page()

    monkeypatch.setattr(history_mod, "cleanup_history_enabled", lambda: False)
    monkeypatch.setattr(history_mod, "alert_history_enabled", lambda: True)
    monkeypatch.setattr(history_mod, "report_export_history_enabled", lambda: False)

    page.update_logging_notice()

    text = page.ui.history_subtitle.text
    assert "Logging is currently disabled for:" in text
    assert "cleanup scans" in text
    assert "analysis report exports" in text
    assert "Settings > Logging" in text


def test_update_logging_notice_resets_to_base_when_all_enabled(monkeypatch):
    page = make_page()

    monkeypatch.setattr(history_mod, "cleanup_history_enabled", lambda: True)
    monkeypatch.setattr(history_mod, "alert_history_enabled", lambda: True)
    monkeypatch.setattr(history_mod, "report_export_history_enabled", lambda: True)

    page.update_logging_notice()

    assert page.ui.history_subtitle.text == history_mod.HistoryPage.BASE_SUBTITLE
