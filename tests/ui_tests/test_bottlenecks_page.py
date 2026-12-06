import json
import threading
from types import SimpleNamespace

import pytest
from PySide6.QtCore import QObject, Signal
from PySide6.QtWidgets import QComboBox

from app.pages import bottlenecks_page as module
from app.pages import upgrade_widgets as upgrade_widgets_module
from app.services.telemetry_statistics import add_sample


class Analysis(QObject):
    series_updated = Signal(dict)

    def __init__(self):
        super().__init__()
        combo = QComboBox()
        combo.addItems(["7 Days", "30 Days", "Last 24 hours"])
        self.ui = SimpleNamespace(analysis_range_combo=combo)
        self.series_loading = False
        self.current_context = ("7 Days", "All Metrics", "C")
        self.refreshes = 0
        statistics = {}
        for index in range(120):
            add_sample(statistics, 1000 + index * 3, {"cpu_usage": 95, "gpu_usage": 30, "ram_usage": 50})
        self.current_series = {"statistics": statistics, "range_key": "7d", "coverage": .2,
                               "observed_seconds": 360, "data_revision": "1", "enough_data": True}

    def refresh(self):
        self.refreshes += 1


class Monitoring(QObject):
    stats_updated = Signal(dict)
    data_cleared = Signal()
    _consent_granted = False
    latest_stats = {}


@pytest.fixture
def page(qtbot, monkeypatch):
    monkeypatch.setattr(module.ai, "load_config", lambda *_: module.ai.AIConfig("groq", "openai/gpt-oss-120b"))
    monkeypatch.setattr(module.ai, "has_api_key", lambda *_: True)
    monkeypatch.setattr(module.ai, "get_api_key", lambda *_: "private-test-key")
    analysis, monitoring = Analysis(), Monitoring()
    widget = module.BottlenecksPage(analysis, monitoring)
    qtbot.addWidget(widget)
    widget.apply_inventory({"cpu": "Test CPU", "gpu": "Test GPU", "motherboard": "Test board",
                            "device_type": "Desktop", "ram_type": "DDR4", "ram_gb": 32,
                            "storage": [], "modules": [], "memory_slots": 2})
    yield widget, analysis, monitoring
    widget.shutdown()


def test_page_is_local_until_explicit_ai_request_and_has_ireland_gaming_defaults(page, monkeypatch):
    widget, analysis, _monitoring = page
    monkeypatch.setattr(module.adviser, "analyse", lambda *_: pytest.fail("must not call AI"))
    widget.show()
    assert widget.tabs.count() == 4
    assert widget.country.currentText() == "Ireland"
    assert widget.currency.currentText() == "EUR"
    assert widget.workload.currentText() == "Gaming"
    assert widget.budget.value() == 0
    assert not widget.needs_consent.isChecked()
    assert not widget.needs_run.isEnabled()
    assert "processor" in widget.headline.text()
    assert widget.verdict_badge.text() == "Processor-limited"
    item = widget.pressure_table.item(0, 1)
    analysis.series_updated.emit({**analysis.current_series, "data_revision": "2"})
    assert widget.pressure_table.item(0, 1) is item
    widget.range.setCurrentText("30 Days")
    assert analysis.ui.analysis_range_combo.currentText() == "30 Days"
    widget.needs_consent.setChecked(True)
    assert not widget.needs_run.isEnabled()
    widget.run_advice("needs")
    assert "Wait for the selected history period" in widget.status.text()


def test_inventory_runs_off_gui_thread_and_preserves_user_edits(page, qtbot, monkeypatch):
    widget, _analysis, _monitoring = page
    started, release = threading.Event(), threading.Event()
    threads = []
    def detect():
        threads.append(threading.get_ident())
        started.set()
        release.wait(2)
        return {"cpu": "New detected CPU", "gpu": "Detected GPU", "device_type": "Desktop", "ram_gb": 16}
    monkeypatch.setattr(module.inventory, "collect", detect)
    main_thread = threading.get_ident()
    widget.detect_hardware()
    qtbot.waitUntil(started.is_set)
    widget.fields["cpu"].setText("My corrected CPU")
    widget.profile_edited("cpu")
    release.set()
    qtbot.waitUntil(lambda: not widget.busy)
    assert threads != [main_thread]
    assert widget.fields["cpu"].text() == "My corrected CPU"
    assert widget.fields["gpu"].text() == "Detected GPU"
    widget.save_preferences()
    assert "My corrected CPU" not in str([widget.settings.value(key) for key in widget.settings.allKeys()])


def test_ai_advice_is_background_formatted_and_new_telemetry_marks_it_older_without_discarding(page, qtbot, monkeypatch):
    widget, analysis, _monitoring = page
    started, release = threading.Event(), threading.Event()
    captured = []
    def analyse(snapshot, config, key):
        captured.append((snapshot, key))
        started.set()
        release.wait(2)
        return "SUMMARY: **Balance expectation:** A test hypothesis.\nISSUES: **BIOS:** Verify support.\nRECOMMENDATIONS:\n1. **Keep the system:** Test the workload first."
    monkeypatch.setattr(module.adviser, "analyse", analyse)
    widget.needs_consent.setChecked(True)
    widget.run_advice("needs")
    qtbot.waitUntil(started.is_set)
    assert widget.busy
    assert not widget.detect_button.isEnabled()
    analysis.series_updated.emit({**analysis.current_series, "data_revision": "newer"})
    release.set()
    qtbot.waitUntil(lambda: not widget.busy)
    assert "Balance expectation:" in widget.needs_output.toPlainText()
    assert "**" not in widget.needs_output.toPlainText()
    assert "Older inputs/readings" in widget.needs_context.text()
    assert captured[0][1] == "private-test-key"
    assert "private-test-key" not in json.dumps(captured[0][0])
    monkeypatch.setattr(module.ai, "load_config", lambda *_: module.ai.AIConfig("openai", "other-model"))
    widget.update_buttons()
    assert "Advice: Groq / openai/gpt-oss-120b" in widget.needs_context.text()
    assert "Next request: OpenAI / other-model" in widget.needs_context.text()


def test_changed_goals_or_cleared_data_discards_inflight_advice(page, qtbot, monkeypatch):
    widget, _analysis, monitoring = page
    started, release = threading.Event(), threading.Event()
    def analyse(*_args):
        started.set()
        release.wait(2)
        return "SUMMARY: Old request must not appear"
    monkeypatch.setattr(module.adviser, "analyse", analyse)
    widget.needs_consent.setChecked(True)
    widget.run_advice("needs")
    qtbot.waitUntil(started.is_set)
    widget.budget.setValue(500)
    release.set()
    qtbot.waitUntil(lambda: not widget.busy)
    assert "discarded" in widget.status.text()
    assert not widget.reports
    started.clear()
    release.clear()
    widget.run_advice("needs")
    qtbot.waitUntil(started.is_set)
    monitoring.data_cleared.emit()
    release.set()
    qtbot.waitUntil(lambda: not widget.busy)
    assert widget.needs_output.toPlainText() == "Advice cleared."
    assert not widget.reports
    assert not widget.fields["cpu"].text()


def test_optional_gpu_comparison_requires_targets_and_updates_dependency_checks(page, monkeypatch):
    widget, _analysis, _monitoring = page
    monkeypatch.setattr(module.adviser, "analyse", lambda *_: pytest.fail("no request without targets"))
    widget.explore_consent.setChecked(True)
    widget.run_advice("explore")
    assert "resolution" in widget.status.text()
    widget.candidate.setCurrentText("GeForce RTX 5080")
    widget.psu.setValue(500)
    assert "Below reference requirement" in widget.compatibility_output.toPlainText()
    widget.category.setCurrentText("CPU")
    widget.candidate.setCurrentText("Ryzen 7 9800X3D")
    widget.socket.setCurrentText("AM4")
    assert "Replacement required" in widget.compatibility_output.toPlainText()
    widget.device.setCurrentText("Laptop")
    assert "Not a standard desktop-part replacement" in widget.compatibility_output.toPlainText()


def test_price_search_is_explicit_tokens_are_session_only_and_country_change_clears_quotes(page, qtbot, monkeypatch):
    widget, _analysis, _monitoring = page
    opened, queries = [], []
    monkeypatch.setattr(module.QDesktopServices, "openUrl", lambda url: opened.append(url.toString()) or True)
    def fetch(query, country, token):
        queries.append((query, country, token))
        return {"query": query, "country": country, "checked_at": "2026-12-01T10:00:00+00:00", "note": "Verify fees and fit.",
                "offers": [{"title": "Exact test GPU", "price": {"amount": "450.00", "currency": "EUR"},
                            "shipping": None, "condition": "New", "url": "https://www.ebay.ie/itm/123"}]}
    monkeypatch.setattr(module.prices, "fetch", fetch)
    widget.price_query.setText("Test GPU")
    widget.price_token.setText("session-price-token")
    assert not opened and not queries
    widget.find_prices()
    qtbot.waitUntil(lambda: not widget.busy)
    assert queries == [("Test GPU", "Ireland", "session-price-token")]
    assert "Shipping: Not supplied" in widget.offer_cards[0].detail.text()
    assert widget.offer_cards[0].price.text() == "450.00 EUR"
    assert "session-price-token" not in str([widget.settings.value(key) for key in widget.settings.allKeys()])
    widget.offer_cards[0].choose.click()
    widget.use_price.setChecked(True)
    reference = widget.snapshot_for("explore")["price_reference"]
    assert reference["price"]["amount"] == "450.00"
    assert reference["user_checked_model_and_condition"]
    assert "session-price-token" not in json.dumps(reference)
    widget.open_selected_offer()
    assert opened == ["https://www.ebay.ie/itm/123"]
    widget.country.setCurrentText("United Kingdom")
    assert widget.currency.currentText() == "GBP"
    assert widget.offers == []
    assert widget.snapshot_for("explore")["price_reference"] is None
    assert widget.offer_cards[0].isHidden()
    assert not widget.use_price.isEnabled()
    widget.clear_data()
    assert widget.price_token.text() == ""


def test_upgrade_tabs_use_compact_cards_and_keep_technical_setup_collapsed(page):
    from app.pages.upgrade_widgets import AdviceView
    widget, analysis, _monitoring = page
    assert [widget.tabs.tabText(index) for index in range(4)] == [
        "Overview", "Your system", "Upgrade advice", "Find prices"]
    widget.show_advice_mode("explore")
    assert widget.tabs.currentWidget() is widget.advice_tab
    assert widget.current_advice_mode() == "explore"
    assert widget.advice_panels[0].isHidden() and not widget.advice_panels[1].isHidden()
    assert widget.hardware_details.body.isHidden()
    assert widget.api_details.body.isHidden()
    assert isinstance(widget.needs_output, AdviceView)
    assert len(widget.resource_cards) == 6
    card = widget.resource_cards["cpu_usage"]
    assert card.badge.text() == "Watch"
    assert card.value.text() == "High 100.0% of the time"
    assert "usually under 95%" in card.detail.text()
    assert widget.resource_cards["ram_usage"].badge.text() == "OK"
    assert widget.resource_cards["ram_usage"].action.isHidden()
    analysis.series_updated.emit({**analysis.current_series, "data_revision": "new"})
    assert widget.resource_cards["cpu_usage"] is card


def test_advice_cards_keep_complete_text_available_without_resetting_scroll(page):
    widget, analysis, _monitoring = page
    text = """SUMMARY:
**Balance expectation:** A workload-dependent estimate.
**Evidence:** Memory pressure was measured.
**Upgrade priority:** Check the memory-heavy apps first.
**Confidence:** Partial coverage; frame times are unknown.
ISSUES:
- **Motherboard:** Confirm its BIOS support list before buying.
RECOMMENDATIONS:
1. **Keep the CPU:** No CPU need established. **Why:** Repeated CPU pressure was not measured. **Also needed:** No new parts yet. **Verify:** Compare representative frame times.
"""
    view = widget.needs_output
    view.set_report(text)
    assert view.priority_value.text() == "Check the memory-heavy apps first."
    assert "Keep the CPU" in view.options[0].title.text()
    assert "No new parts yet" in view.options[0].full.text()
    assert view.full_response.body.isHidden()
    view.checks.toggle.setChecked(True)
    analysis.series_updated.emit({**analysis.current_series, "data_revision": "new"})
    assert view.checks.toggle.isChecked()
    assert "Motherboard:" in view.toPlainText()


def test_free_checks_and_game_sessions_load_off_the_gui_thread(page, qtbot, monkeypatch):
    widget, analysis, _monitoring = page
    threads = []
    main_thread = threading.get_ident()
    def checks():
        threads.append(threading.get_ident())
        return [{"key": "power_plan", "title": "Power saver plan is on", "status": "check", "detail": "Power saver caps clocks.", "action": "Switch to Balanced."},
                {"key": "game_mode", "title": "Game Mode", "status": "ok", "detail": "Game Mode is on.", "action": ""},
                {"key": "pcie", "title": "PCIe link", "status": "unknown", "detail": "Could not read.", "action": ""}]
    sessions = [{"app": "game.exe", "start_ts": 1_700_000_000, "minutes": 42, "headline": {"gpu_busy_share": .9, "cpu_bound_share": 0}}]
    monkeypatch.setattr(module, "run_performance_checks", checks)
    monkeypatch.setattr(module, "read_game_sessions", lambda *_: threads.append(threading.get_ident()) or sessions)
    widget.run_checks()
    qtbot.waitUntil(lambda: not widget.side_jobs)
    assert not widget.checks.rows[0].isHidden()
    assert widget.checks.rows[0].badge.text() == "Fix this"
    assert widget.checks.rows[0].action.text() == "Switch to Balanced."
    assert widget.checks.rows[1].isHidden()
    from datetime import datetime
    analysis.series_updated.emit({**analysis.current_series, "data_revision": "s", "period_start": datetime(2026, 1, 1), "period_end": datetime(2026, 2, 1)})
    qtbot.waitUntil(lambda: not widget.side_jobs)
    holder, name, _when, badge = widget.sessions.rows[0]
    assert not holder.isHidden() and name.text() == "game.exe"
    assert badge.text() == "Graphics card set the pace"
    assert widget.sessions.empty.isHidden()
    assert main_thread not in threads


def test_sensor_banner_offers_pawnio_only_when_sensors_are_limited(page):
    widget, _analysis, _monitoring = page
    widget.sensor_banner.set_status({"level": "limited", "message": "CPU temperature needs PawnIO.",
                                     "install_url": "https://pawnio.eu/", "install_command": "winget install namazso.PawnIO"})
    assert not widget.sensor_banner.isHidden()
    assert "winget install namazso.PawnIO" in widget.sensor_banner.command.text()
    widget.sensor_banner.set_status({"level": "full"})
    assert widget.sensor_banner.isHidden()


def test_extra_readings_describe_core_power_and_limits():
    from app.services.telemetry_statistics import add_sample
    statistics = {}
    for index in range(150):
        add_sample(statistics, 1000 + index * 3, {"cpu_core_max": 99 if index % 2 else 50, "cpu_power": 80,
                                                  "gpu_power": 200, "gpu_power_limited": 1, "game_active": 1})
    text = module.extra_readings(statistics)
    assert text.startswith("While gaming:")
    assert "Busiest processor core maxed out 50%" in text
    assert "Graphics card power 200 W average" in text
    assert "at its power limit 100%" in text
    assert module.extra_readings({}) == ""


def test_sensor_banner_uses_bundled_installer_when_available(page, monkeypatch):
    widget, _analysis, _monitoring = page
    calls = []
    monkeypatch.setattr(upgrade_widgets_module, "install_pawnio", lambda window: calls.append(window) or True)
    opened = []
    widget.sensor_banner.open_url = opened.append
    widget.sensor_banner.set_status({"level": "limited", "message": "CPU temperature needs PawnIO.",
                                     "install_url": "https://pawnio.eu/", "can_install": True})
    assert widget.sensor_banner.button.text() == "Install PawnIO (free)"
    widget.sensor_banner.button.click()
    assert len(calls) == 1 and opened == []
