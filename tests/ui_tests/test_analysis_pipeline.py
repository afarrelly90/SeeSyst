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
