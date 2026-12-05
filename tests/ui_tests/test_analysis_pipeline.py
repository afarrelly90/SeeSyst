import sqlite3
from datetime import datetime, timedelta

import pytest
from PySide6.QtCore import QObject, Signal
from PySide6.QtWidgets import QMainWindow

from app.pages.analysis_page import AnalysisPage
from app.services.telemetry_store import TelemetryStore
from app.services import database_service as db
from ui.form_ui import Ui_MainWindow


class Units(QObject):
    stats_updated = Signal(dict)
    temp_unit_changed = Signal(str)
    history_loaded = Signal()
    data_cleared = Signal()
    unit = "C"

    def get_temperature_unit(self):
        return self.unit

    def get_temp_unit_label(self, degree_symbol=True):
        return ("\u00b0" if degree_symbol else "") + self.unit

    def convert_temperature(self, value):
        return None if value is None else value * 9 / 5 + 32 if self.unit == "F" else value


@pytest.fixture
def analysis_page(qtbot, monkeypatch, tmp_path):
    path = tmp_path / "ui-history.sqlite"
    monkeypatch.setattr(db, "connect_sqlCipher", lambda: sqlite3.connect(path))
    store = TelemetryStore()
    store.initialize()
    now = datetime.now().replace(minute=0, second=0, microsecond=0)
    for index in range(120):
        store.save({"timestamp": now - timedelta(hours=1) + timedelta(seconds=index * 3),
                    "cpu": index % 100, "cpu_temp": 95 if index == 0 else 45,
                    "ram": 90, "disk": 60, "gpu": 40, "gpu_temp": 50})
    window = QMainWindow()
    ui = Ui_MainWindow()
    ui.setupUi(window)
    units = Units()
    page = AnalysisPage(ui, units)
    window.setCentralWidget(ui.central_widget)
    ui.stacked_widget.setCurrentWidget(ui.analysis_page)
    qtbot.addWidget(window)
    window.show()
    qtbot.waitUntil(lambda: page.current_series is not None, timeout=5000)
    yield page, store, units, window
    page.shutdown()
    store.close()


def test_async_analysis_renders_real_peaks_and_separates_units(analysis_page):
    page, _store, _units, _window = analysis_page
    assert page.analysis_service.series_info(page.current_series)["cpu_temp_peak"] == 95
    assert page.curve_plots["cpu_temp"] is not page.curve_plots["cpu_usage"]
    assert page.curve_plots["disk_usage"] is not page.curve_plots["cpu_usage"]
    assert page.overview.measurements.rowCount() == 6
    assert page.ui.export_report_button.isEnabled()
    assert not page.smoothing_checkbox.isChecked()


def test_latest_filter_wins_and_fahrenheit_converts_once(analysis_page, qtbot):
    page, _store, units, _window = analysis_page
    page.ui.analysis_range_combo.setCurrentText("Last 24 hours")
    page.ui.analysis_metric_combo.setCurrentText("Storage")
    page.ui.analysis_metric_combo.setCurrentText("Thermals")
    units.unit = "F"
    units.temp_unit_changed.emit("F")
    qtbot.waitUntil(lambda: page.current_context == ("Last 24 hours", "Thermals", "F"), timeout=5000)
    assert page.analysis_service.series_info(page.current_series)["cpu_temp_peak"] == 203
    generation = page.series_generation
    page._on_series_loaded(generation - 1, {"points": []})
    assert page.current_context[1] == "Thermals"
    page.smoothing_checkbox.setChecked(True)


def test_history_clear_invalidates_inflight_ai_and_local_snapshots(analysis_page, qtbot):
    page, store, units, _window = analysis_page
    page.pending_ai_range_text = page.ui.analysis_range_combo.currentText()
    page.pending_ai_metric_text = page.ui.analysis_metric_combo.currentText()
    page.pending_ai_unit = "C"
    page.pending_ai_cache_epoch = page.ai_cache_epoch if hasattr(page, "ai_cache_epoch") else 0
    store.clear()
    units.data_cleared.emit()
    page.on_ai_analysis_finished("Old report must never reappear")
    qtbot.waitUntil(lambda: page.current_series is not None, timeout=5000)
    assert not page.current_series["statistics"]["sample_count"]
    assert not page.last_ai_analysis_text
    assert page.ai_cache() == {}


def test_ai_result_for_old_focus_is_cached_without_overwriting_current_view(analysis_page, qtbot):
    page, _store, _units, _window = analysis_page
    page.pending_ai_range_text = page.ui.analysis_range_combo.currentText()
    page.pending_ai_metric_text = "All Metrics"
    page.pending_ai_unit = "C"
    page.pending_ai_cache_epoch = getattr(page, "ai_cache_epoch", 0)
    page.ui.analysis_metric_combo.setCurrentText("Storage")
    qtbot.waitUntil(lambda: page.current_context is not None and page.current_context[1] == "Storage", timeout=5000)
    page.on_ai_analysis_finished("SUMMARY: Old focus")
    assert not page.last_ai_analysis_text
    assert page.cache_slot(page.pending_ai_range_text, "All Metrics", "C") in page.ai_cache(), (page.settings.fileName(), page.settings.status(), getattr(page, "ai_cache_epoch", 0), page.pending_ai_cache_epoch)


def test_provider_switch_during_request_cannot_overwrite_current_provider(analysis_page):
    from app.services import ai_provider_service as ai
    page, _store, _units, _window = analysis_page
    original = ai.load_config(page.settings)
    page.pending_ai_range_text = page.ui.analysis_range_combo.currentText()
    page.pending_ai_metric_text = page.ui.analysis_metric_combo.currentText()
    page.pending_ai_unit = "C"
    page.pending_ai_provider_identity = original.identity
    page.pending_ai_cache_epoch = 0
    ai.save_config(ai.AIConfig("custom", "another-chat", "http://localhost:1234/v1"), page.settings)
    page.on_ai_configuration_changed()
    page.on_ai_analysis_finished("SUMMARY: Old provider response")
    assert not page.last_ai_analysis_text
    assert page.cache_slot(page.pending_ai_range_text, provider_identity=original.identity) in page.ai_cache()
    page.on_ai_analysis_failed("Old provider failure")
    assert "Old provider failure" not in page.ui.ai_summary_output.toPlainText()


@pytest.mark.parametrize("state", ["visible", "hidden", "minimized"])
def test_timeframe_changes_never_open_additional_windows(analysis_page, qtbot, state):
    from PySide6.QtWidgets import QApplication
    from tests.ui_tests.test_no_background_popups import WindowShows
    page, _store, _units, window = analysis_page
    if state == "hidden":
        window.hide()
    elif state == "minimized":
        window.showMinimized()
    QApplication.processEvents()
    recorder = WindowShows()
    QApplication.instance().installEventFilter(recorder)
    try:
        for index in (1, 2, 4):
            page.ui.analysis_range_combo.setCurrentIndex(index)
            selected = page.ui.analysis_range_combo.currentText()
            qtbot.waitUntil(lambda: page.current_context is not None and page.current_context[0] == selected, timeout=5000)
        assert recorder.windows == []
        if state == "hidden":
            assert not window.isVisible()
        elif state == "minimized":
            assert window.isMinimized()
    finally:
        QApplication.instance().removeEventFilter(recorder)


def test_periodic_analysis_refresh_is_deferred_while_minimized(analysis_page):
    page, _store, units, window = analysis_page
    window.showMinimized()
    page.last_series_refresh = datetime.min
    generation = page.series_generation
    units.stats_updated.emit({"cpu": 25})
    assert page.series_generation == generation


def test_focus_changes_reuse_widgets_and_keep_scroll_position_without_reading_database(analysis_page, qtbot, monkeypatch):
    from app.services.analysis_service import AnalysisService
    from PySide6.QtWidgets import QApplication
    page, _store, _units, window = analysis_page
    window.resize(1200, 800)
    QApplication.processEvents()
    scrollbar = page.ui.analysis_scroll.verticalScrollBar()
    scrollbar.setValue(min(350, scrollbar.maximum()))
    position = scrollbar.value()
    cards = dict(page.overview.cards)
    item = page.overview.weekly_table.item(0, 1)
    chart_height = page.ui.analysis_chart_container.height()
    calls = []
    monkeypatch.setattr(AnalysisService, "load_series", lambda *_args: calls.append(True))
    for focus in ("Storage", "Thermals", "Usage", "All Metrics"):
        page.ui.analysis_metric_combo.setCurrentText(focus)
        QApplication.processEvents()
        assert page.current_context[1] == focus
        assert scrollbar.value() == position
        assert page.ui.analysis_chart_container.height() == chart_height
        assert page.overview.cards == cards
        assert page.overview.weekly_table.item(0, 1) is item
    qtbot.wait(200)
    assert calls == []


def test_background_refresh_keeps_existing_readings_selection_chart_view_and_scroll(analysis_page, qtbot):
    from PySide6.QtWidgets import QApplication
    page, _store, _units, _window = analysis_page
    headline = page.overview.headline.text()
    page.overview.weekly_details.toggle.setChecked(True)
    page.overview.details_button.setChecked(True)
    page.chart_tabs.setCurrentIndex(1)
    chart = page.plots["thermals"]
    chart.setXRange(100, 200, padding=0)
    chart.getViewBox().sigRangeChangedManually.emit([True, False])
    QApplication.processEvents()
    scrollbar = page.ui.analysis_scroll.verticalScrollBar()
    scrollbar.setValue(min(450, scrollbar.maximum()))
    position = scrollbar.value()
    series = page.current_series
    page.refresh()
    assert page.current_series is series
    assert page.series_loading
    assert page.overview.headline.text() == headline
    assert scrollbar.value() == position
    assert not page.ui.export_report_button.isEnabled()
    qtbot.waitUntil(lambda: not page.series_loading, timeout=5000)
    assert page.overview.headline.text() == headline
    assert page.overview.weekly_details.toggle.isChecked()
    assert page.overview.details_button.isChecked()
    assert page.chart_tabs.currentIndex() == 1
    assert chart.viewRange()[0] == pytest.approx([100, 200])
    assert scrollbar.value() == position


def test_failed_refresh_retains_readings_instead_of_collapsing_the_page(analysis_page):
    page, _store, _units, _window = analysis_page
    series = page.current_series
    value = page.overview.cards["ram_usage"].value.text()
    page.refresh()
    page.refresh_timer.stop()
    page._on_series_failed(page.series_generation, "Database unavailable")
    assert page.current_series is series
    assert page.overview.cards["ram_usage"].value.text() == value
    assert "Still showing" in page.overview.status.text()
    assert page.overview.status.toolTip() == "Database unavailable"


def test_refreshing_cached_ai_preserves_the_selected_tab_and_text_selection(analysis_page, qtbot):
    from PySide6.QtGui import QTextCursor
    page, _store, _units, _window = analysis_page
    context = page.current_context
    text = "SUMMARY: " + "A measured observation.\n" * 80
    page.save_ai_cache({page.cache_slot(context[0]): {"analysis": text, "data_revision": page.current_series["data_revision"]}})
    page.load_ai_for_range(context[0])
    page.ui.ai_analysis_outputs.setCurrentIndex(2)
    cursor = page.ui.ai_summary_output.textCursor()
    cursor.setPosition(0)
    cursor.setPosition(10, QTextCursor.MoveMode.KeepAnchor)
    page.ui.ai_summary_output.setTextCursor(cursor)
    selection = page.ui.ai_summary_output.textCursor().selectedText()
    page.refresh()
    qtbot.waitUntil(lambda: not page.series_loading, timeout=5000)
    assert page.ui.ai_analysis_outputs.currentIndex() == 2
    assert page.ui.ai_summary_output.textCursor().selectedText() == selection


def test_ai_reports_render_bold_labels_and_numbered_actions_without_html_injection(analysis_page):
    page, _store, _units, _window = analysis_page
    text = """SUMMARY:
- **Main finding:** GPU heat needs checking: peak 88 C.
- **Change:** Prior-week comparison is limited.
- **Next step:** Watch temperature during a game.
- **Coverage:** 29% observed; other time is unknown.
ISSUES:
- **GPU heat:** 5.2% of valid readings exceeded the app threshold.
RECOMMENDATIONS:
- 1. **Check cooling:** Observe fan operation under GPU load.
- 2. **Keep monitoring:** Include normal use.
"""
    sections = page.analysis_service.split_sections(text)
    page.set_ai_sections(sections["summary"], sections["issues"], sections["recommendations"])
    summary = page.ui.ai_summary_output
    assert "**" not in summary.toPlainText()
    assert "Main finding:" in summary.toPlainText()
    assert "font-weight:700" in summary.toHtml()
    actions = page.ui.ai_recommendations_output
    assert actions.document().firstBlock().textList().count() == 2
    assert actions.document().firstBlock().textList().format().style().name == "ListDecimal"
    assert "2. " not in actions.toPlainText()
    page.set_ai_sections('<img src="file:///private"><script>bad()</script>', [], [])
    assert '<img src="file:///private">' in summary.toPlainText()
    assert "<img " not in summary.toHtml()
    assert "does not establish" in page.ui.ai_issues_output.toPlainText()


def test_chart_palette_changes_with_the_theme_without_refreshing_data(analysis_page, qtbot):
    from PySide6.QtWidgets import QApplication
    from app.services.settings_service import apply_theme
    page, _store, _units, _window = analysis_page
    generation = page.series_generation
    for theme in ("dark", "light"):
        apply_theme(QApplication.instance(), theme, is_production=False)
        qtbot.waitUntil(lambda: all(plot.backgroundBrush().color() == page.ui.analysis_page.palette().color(page.ui.analysis_page.backgroundRole())
                                   for plot in page.plots.values()), timeout=3000)
    assert page.series_generation == generation
    QApplication.instance().setStyleSheet("")


def test_weekly_headline_names_only_readings_that_moved():
    from app.pages.analysis_widgets import weekly_headline
    rows = [dict(label="Memory used", delta=4.0, change_text="+4.0 points · more used"),
            dict(label="CPU load", delta=0.2, change_text="+0.2 points · about the same"),
            dict(label="GPU temperature", delta=-2.5, change_text="-2.5 °C · cooler")]
    assert weekly_headline(rows) == "Memory used rose 4.0 points and GPU temperature fell 2.5 °C. Everything else is about the same."
    assert weekly_headline([dict(label="CPU load", delta=0.1, change_text="x")]) == "Everything is about the same as the week before."
    assert weekly_headline([dict(label="CPU load", delta=None, change_text="No earlier readings")]).startswith("Not enough history")


def test_verdict_leads_with_the_top_concern_and_lists_the_rest_once(qtbot):
    from app.pages.analysis_widgets import AnalysisOverview
    overview = AnalysisOverview()
    qtbot.addWidget(overview)
    findings = [dict(title="Memory pressure signal", evidence="High memory.", action="Close apps.", severity="warning", confidence="Good"),
                dict(title="Storage capacity pressure", evidence="Disk full.", action="Clean up.", severity="critical", confidence="Good"),
                dict(title="Free storage", evidence="10 GiB free.", action="Review.", severity="info", confidence="Good")]
    series = {"statistics": {"sample_count": 5000}, "coverage": .5, "observed_seconds": 36000}
    overview.update_findings(series, findings)
    assert overview.headline.text() == "Memory usage was often high"
    assert overview.next_step.text() == "Next step: Close apps."
    assert not overview.finding_cards[0].isHidden()
    assert overview.finding_cards[0].title.text() == "Storage is getting full"
    assert overview.finding_cards[1].isHidden()
    assert overview.other_notes.toggle.text() == "Other notes (1)"
    overview.update_findings(series, findings[2:])
    assert overview.headline.text() == "Your PC looks healthy for this period"
    assert overview.finding_cards[0].isHidden()
