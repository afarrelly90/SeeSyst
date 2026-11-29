import json
from datetime import timedelta

import app.pages.analysis_page as analysis_mod
from app.pages.analysis_page import AnalysisPage


class DummySettings:
    def __init__(self, values=None):
        self.values = dict(values or {})
        self.synced = False

    def value(self, key, default=None):
        return self.values.get(key, default)

    def setValue(self, key, value):
        self.values[key] = value

    def remove(self, key):
        self.values.pop(key, None)

    def sync(self):
        self.synced = True


class DummyButton:
    def __init__(self):
        self.enabled = None
        self.text = ""
        self.tooltip = ""

    def setEnabled(self, value):
        self.enabled = value

    def setText(self, value):
        self.text = value

    def setToolTip(self, value):
        self.tooltip = value


class DummyCombo:
    def __init__(self, text):
        self._text = text

    def currentText(self):
        return self._text


class DummyStack:
    def __init__(self):
        self.index = None

    def setCurrentIndex(self, index):
        self.index = index


class DummyLabel:
    def __init__(self, text=""):
        self._text = text

    def setText(self, text):
        self._text = text

    def text(self):
        return self._text


class DummyPlainText:
    def __init__(self):
        self.text = ""

    def setPlainText(self, value):
        self.text = value


class DummyListItem:
    def __init__(self, text):
        self._text = text

    def text(self):
        return self._text


class DummyList:
    def __init__(self, items):
        self._items = [DummyListItem(i) for i in items]

    def count(self):
        return len(self._items)

    def item(self, index):
        return self._items[index]


class DummyTableItem:
    def __init__(self, value):
        self._value = value

    def text(self):
        return self._value


class DummyTable:
    def __init__(self, rows):
        self._rows = rows

    def rowCount(self):
        return len(self._rows)

    def columnCount(self):
        return len(self._rows[0]) if self._rows else 0

    def item(self, row, col):
        return DummyTableItem(self._rows[row][col])


class DummySignal:
    def __init__(self):
        self.connected = None

    def connect(self, callback):
        self.connected = callback


class DummyScene:
    def __init__(self):
        self.sigMouseMoved = DummySignal()


class DummyAxis:
    def __init__(self):
        self.ticks = None

    def setPen(self, *_args, **_kwargs):
        pass

    def setTextPen(self, *_args, **_kwargs):
        pass

    def setTicks(self, ticks):
        self.ticks = ticks


class DummyCurve:
    def __init__(self):
        self.downsampling = None
        self.visible = None
        self.data_calls = []

    def setDownsampling(self, **kwargs):
        self.downsampling = kwargs

    def setVisible(self, value):
        self.visible = value

    def setData(self, *args, **kwargs):
        self.data_calls.append((args, kwargs))

    def getData(self):
        return [], []


class DummyPlotWidget:
    def __init__(self):
        self.downsampling = None
        self.clip_to_view = None
        self.scene_obj = DummyScene()
        self.axes = {"left": DummyAxis(), "bottom": DummyAxis()}
        self.curves = []

    def showGrid(self, *_args, **_kwargs):
        pass

    def setLabel(self, *_args, **_kwargs):
        pass

    def setMenuEnabled(self, *_args, **_kwargs):
        pass

    def setMouseEnabled(self, *_args, **_kwargs):
        pass

    def setDownsampling(self, **kwargs):
        self.downsampling = kwargs

    def setClipToView(self, value):
        self.clip_to_view = value

    def wheelEvent(self, *_args, **_kwargs):
        pass

    def scene(self):
        return self.scene_obj

    def setBackground(self, *_args, **_kwargs):
        pass

    def getAxis(self, axis_name):
        return self.axes[axis_name]

    def plot(self, *args, **kwargs):
        curve = DummyCurve()
        self.curves.append((curve, args, kwargs))
        return curve

    def getViewBox(self):
        return None

    def setVisible(self, *_args, **_kwargs):
        pass

    def setXRange(self, *_args, **_kwargs):
        pass

    def isVisible(self):
        return True

    def setProperty(self, *_args, **_kwargs):
        pass

    def setStyleSheet(self, *_args, **_kwargs):
        pass


class DummyPaletteWidget:
    def palette(self):
        return self

    def backgroundRole(self):
        return "#111111"

    def foregroundRole(self):
        return "#eeeeee"

    def color(self, _role):
        return "#111111"


class DummyLayout:
    def __init__(self):
        self.widgets = []

    def addWidget(self, widget):
        self.widgets.append(widget)


class DummyCheckbox:
    def __init__(self):
        self.checked = None
        self.stylesheet = None

    def setChecked(self, value):
        self.checked = value

    def setStyleSheet(self, value):
        self.stylesheet = value

    def addWidget(self, *_args, **_kwargs):
        pass


class DummyAnalysisService:
    AI_LAMBDA_URL = "https://example.invalid"

    def __init__(self):
        self.run_ai_error = None

    def range_key(self, range_text):
        return range_text.lower().replace(" ", "_")

    def split_sections(self, text):
        return {
            "summary": f"summary:{text}",
            "issues": ["issue-a"],
            "recommendations": ["rec-a"],
        }

    def load_series(self, _range_text, _metric_text):
        return {"points": [{"x": 1}], "min_points": 1}

    def ai_payload(self, _series, _range_text, _metric_text):
        return {"payload": True}

    def run_ai(self, endpoint_url, telemetry_payload):
        if self.run_ai_error is not None:
            raise self.run_ai_error
        assert endpoint_url
        assert telemetry_payload
        return "AI output"

    def ai_export_text(self, ai_text):
        return ai_text if isinstance(ai_text, str) else ""

    def export_pdf_report(self, **_kwargs):
        return None


def make_page():
    page = AnalysisPage.__new__(AnalysisPage)
    page.settings = DummySettings()
    page.analysis_service = DummyAnalysisService()
    page.ai_cache_key = "analysis/ai_cache_by_range"
    page.AI_COOLDOWN_HOURS = 1
    page.ai_endpoint = "https://example.invalid"
    page.last_ai_analysis_text = ""
    page.analysis_has_enough_data = True
    page.ai_in_progress = False
    page.ai_thread = None
    page.ai_worker = None

    class Ui:
        pass

    ui = Ui()
    ui.run_ai_analysis_button = DummyButton()
    ui.export_report_button = DummyButton()
    ui.analysis_range_combo = DummyCombo("Last 7 days")
    ui.analysis_metric_combo = DummyCombo("All Metrics")
    ui.ai_analysis_outputs = DummyStack()
    ui.ai_summary_output = DummyPlainText()
    ui.ai_issues_output = DummyPlainText()
    ui.ai_recommendations_output = DummyPlainText()
    ui.ai_analysis_status_value = DummyLabel("")
    ui.analysis_page = object()

    ui.analysis_graph_summary_cpu = DummyLabel("CPU summary")
    ui.analysis_graph_summary_ram = DummyLabel("RAM summary")
    ui.analysis_graph_summary_disk = DummyLabel("Disk summary")
    ui.bottleneck_indicators_list = DummyList(["Alert one", "Alert two"])
    ui.recommendations_table = DummyTable([["A", "B"], ["C", "D"]])

    page.ui = ui
    return page


def test_ai_cache_handles_dict_json_and_invalid_json():
    page = make_page()

    page.settings.values[page.ai_cache_key] = {"x": 1}
    assert page.ai_cache() == {"x": 1}

    page.settings.values[page.ai_cache_key] = '{"x": 2}'
    assert page.ai_cache() == {"x": 2}

    page.settings.values[page.ai_cache_key] = "not-json"
    assert page.ai_cache() == {}


def test_save_ai_cache_persists_as_json_string():
    page = make_page()

    page.save_ai_cache({"slot": {"analysis": "ok"}})

    saved = page.settings.values[page.ai_cache_key]
    assert isinstance(saved, str)
    assert json.loads(saved)["slot"]["analysis"] == "ok"
    assert page.settings.synced is True


def test_clear_ai_cache_removes_cache_and_refreshes_current_range(monkeypatch):
    page = make_page()
    page.settings.values[page.ai_cache_key] = json.dumps({"last_7_days": {"analysis": "cached"}})
    page.last_ai_analysis_text = "cached"

    refreshed = {"range": None}
    monkeypatch.setattr(page, "load_ai_for_range", lambda range_text: refreshed.__setitem__("range", range_text))

    page.clear_ai_cache()

    assert page.ai_cache_key not in page.settings.values
    assert page.settings.synced is True
    assert page.last_ai_analysis_text == ""
    assert refreshed["range"] == "Last 7 days"


def test_update_ai_button_state_for_not_enough_data_and_ready(monkeypatch):
    page = make_page()

    page.analysis_has_enough_data = False
    page.update_ai_button_state("Last 7 days")
    assert page.ui.run_ai_analysis_button.enabled is False
    assert page.ui.run_ai_analysis_button.text == "Not enough data"

    page.analysis_has_enough_data = True
    monkeypatch.setattr(page, "cooldown_remaining", lambda _range: timedelta(0))
    page.update_ai_button_state("Last 7 days")
    assert page.ui.run_ai_analysis_button.enabled is True
    assert page.ui.run_ai_analysis_button.text == "Run AI Analysis"


def test_update_export_button_state_for_not_enough_data_and_ready():
    page = make_page()

    page.analysis_has_enough_data = False
    page.update_export_button_state("Last 7 days")
    assert page.ui.export_report_button.enabled is True
    assert "Not enough data" in page.ui.export_report_button.tooltip

    page.analysis_has_enough_data = True
    page.update_export_button_state("Last 7 days")
    assert page.ui.export_report_button.enabled is True
    assert page.ui.export_report_button.tooltip == ""


def test_update_ai_button_state_clears_cooldown_status_when_ready(monkeypatch):
    page = make_page()
    page.analysis_has_enough_data = True
    page.ui.ai_analysis_status_value.setText("Cooldown - 1 minute left")

    monkeypatch.setattr(page, "cooldown_remaining", lambda _range: timedelta(0))

    page.update_ai_button_state("Last 7 days")

    assert page.ui.run_ai_analysis_button.enabled is True
    assert page.ui.run_ai_analysis_button.text == "Run AI Analysis"
    assert page.ui.run_ai_analysis_button.tooltip == ""
    assert page.ui.ai_analysis_status_value.text() == "Ready"


def test_update_ai_button_state_while_ai_running_stays_disabled(monkeypatch):
    page = make_page()

    page.analysis_has_enough_data = True
    page.ai_in_progress = True
    monkeypatch.setattr(page, "cooldown_remaining", lambda _range: timedelta(0))

    page.update_ai_button_state("Last 7 days")

    assert page.ui.run_ai_analysis_button.enabled is False
    assert page.ui.run_ai_analysis_button.text == "Running..."


def test_load_ai_for_range_with_cache_sets_sections_and_status(monkeypatch):
    page = make_page()
    cache_payload = {"last_7_days": {"analysis": "cached text", "created_at": "2026-01-01T00:00:00"}}
    page.settings.values[page.ai_cache_key] = json.dumps(cache_payload)

    status = {"value": None}
    monkeypatch.setattr(page, "set_ai_status", lambda s: status.__setitem__("value", s))

    page.load_ai_for_range("Last 7 days")

    assert page.last_ai_analysis_text == "cached text"
    assert "summary:cached text" in page.ui.ai_summary_output.text
    assert "issue-a" in page.ui.ai_issues_output.text
    assert "rec-a" in page.ui.ai_recommendations_output.text
    assert status["value"] == "Loaded"


def test_ai_confirmation_message_mentions_cooldown():
    page = make_page()

    message = page.ai_confirmation_message("Last 7 days", "All Metrics")

    assert "Run AI analysis for Last 7 days / All Metrics?" in message
    assert "1 hour" in message
    assert "before running AI analysis for this period again" in message


def test_format_duration_uses_days_for_long_durations():
    page = make_page()

    assert page.format_duration(timedelta(days=2, hours=3, minutes=15)) == "2 days 3 hours 15 minutes"
    assert page.format_duration(timedelta(days=1)) == "1 day"


def test_run_ai_analysis_confirmation_cancel_does_not_launch(monkeypatch):
    page = make_page()

    page.analysis_service.load_series = lambda _r, _m: {"points": [{"x": 1}], "min_points": 1}
    monkeypatch.setattr(page, "confirm_ai_analysis", lambda *_args, **_kwargs: False)

    launched = {"value": False}
    monkeypatch.setattr(page, "start_ai_analysis", lambda *_args, **_kwargs: launched.__setitem__("value", True))

    status = {"value": None}
    monkeypatch.setattr(page, "set_ai_status", lambda s: status.__setitem__("value", s))

    page.run_ai_analysis()

    assert status["value"] == "Cancelled"
    assert launched["value"] is False


def test_run_ai_analysis_confirmation_accepts_and_launches(monkeypatch):
    page = make_page()

    page.analysis_service.load_series = lambda _r, _m: {"points": [{"x": 1}], "min_points": 1}
    monkeypatch.setattr(page, "confirm_ai_analysis", lambda *_args, **_kwargs: True)

    launched = {"args": None}
    monkeypatch.setattr(
        page,
        "start_ai_analysis",
        lambda range_text, metric_text, telemetry: launched.__setitem__("args", (range_text, metric_text, telemetry)),
    )

    page.run_ai_analysis()

    assert launched["args"][0] == "Last 7 days"
    assert launched["args"][1] == "All Metrics"
    assert launched["args"][2] == {"payload": True}


def test_run_ai_analysis_success_updates_cache_and_status(monkeypatch):
    page = make_page()

    status = {"value": None}
    monkeypatch.setattr(page, "set_ai_status", lambda s: status.__setitem__("value", s))
    monkeypatch.setattr(page, "cooldown_remaining", lambda _r: timedelta(0))
    monkeypatch.setattr(page, "confirm_ai_analysis", lambda *_args, **_kwargs: True)

    page.run_ai_analysis()

    assert page.last_ai_analysis_text == "AI output"
    assert status["value"] == "Complete"
    cached = page.ai_cache()
    assert page.range_slot("Last 7 days") in cached


def test_run_ai_analysis_failure_sets_failed_status(monkeypatch):
    page = make_page()
    page.analysis_service.run_ai_error = RuntimeError("endpoint down")

    status = {"value": None}
    monkeypatch.setattr(page, "set_ai_status", lambda s: status.__setitem__("value", s))
    monkeypatch.setattr(page, "cooldown_remaining", lambda _r: timedelta(0))
    monkeypatch.setattr(page, "confirm_ai_analysis", lambda *_args, **_kwargs: True)

    page.run_ai_analysis()

    assert status["value"] == "Failed"
    assert "failed" in page.ui.ai_summary_output.text.lower()


def test_setup_plot_disables_analysis_autodownsampling(monkeypatch):
    page = AnalysisPage.__new__(AnalysisPage)
    page.ui = type("Ui", (), {})()
    page.ui.analysis_page = DummyPaletteWidget()
    page.ui.analysis_chart_placeholder = type("Placeholder", (), {"hide": lambda self: None})()
    page.ui.analysis_chart_container_layout = DummyLayout()
    page.ui.show_cpu_analysis = DummyCheckbox()
    page.ui.show_gpu_analysis = DummyCheckbox()
    page.ui.show_ram_analysis = DummyCheckbox()
    page.ui.show_disk_analysis = DummyCheckbox()
    page.ui.show_cpu_temp_analysis = DummyCheckbox()
    page.ui.show_gpu_temp_analysis = DummyCheckbox()
    page.colors = {
        "cpu_usage": "#2579c2",
        "gpu_usage": "#d35cff",
        "ram_usage": "#4ff75d",
        "disk_usage": "#f39c35",
        "cpu_temp": "#d94848",
        "gpu_temp": "#f06595",
    }
    page.analysis_checkbox_map = {}
    page.active_analysis_keys = set()
    page.handle_plot_hover = lambda *_args, **_kwargs: None

    dummy_plot = DummyPlotWidget()
    monkeypatch.setattr(analysis_mod.pg, "PlotWidget", lambda *args, **kwargs: dummy_plot)

    page.setup_plot()

    assert dummy_plot.downsampling == {"auto": False, "mode": "peak"}
    assert all(curve.downsampling == {"auto": False} for curve, _args, _kwargs in dummy_plot.curves)


def test_export_writes_report_file(monkeypatch, tmp_path):
    page = make_page()
    page.last_ai_analysis_text = "AI details"

    out = tmp_path / "report"
    monkeypatch.setattr(
        analysis_mod.QFileDialog,
        "getSaveFileName",
        lambda *_args, **_kwargs: (str(out), "PDF Files (*.pdf)"),
    )

    captured = {"path": None, "range": None, "metric": None, "ai_included": None, "ai_text": None}
    monkeypatch.setattr(
        page.analysis_service,
        "export_pdf_report",
        lambda **kwargs: captured.update(
            {
                "path": kwargs.get("path"),
                "range": kwargs.get("range_text"),
                "metric": kwargs.get("metric_text"),
                "ai_included": kwargs.get("ai_included"),
                "ai_text": kwargs.get("ai_text"),
            }
        ),
    )

    page.export()

    assert captured["path"].endswith(".pdf")
    assert captured["range"] == "Last 7 days"
    assert captured["metric"] == "All Metrics"
    assert captured["ai_included"] is True
    assert captured["ai_text"] == "AI details"


def test_export_blocks_when_not_enough_data(monkeypatch):
    page = make_page()
    page.analysis_service.load_series = lambda _r, _m: {"points": [], "min_points": 3}

    warnings = []
    monkeypatch.setattr(
        analysis_mod.QMessageBox,
        "warning",
        lambda parent, title, msg: warnings.append((parent, title, msg)),
    )
    monkeypatch.setattr(
        analysis_mod.QFileDialog,
        "getSaveFileName",
        lambda *_args, **_kwargs: (_ for _ in ()).throw(AssertionError("file dialog should not open")),
    )

    page.export()

    assert page.ui.export_report_button.enabled is True
    assert len(warnings) == 1
    assert warnings[0][1] == "Export Unavailable"
    assert "not enough data" in warnings[0][2].lower()


def test_export_default_filename_includes_selected_range(monkeypatch):
    page = make_page()
    page.ui.analysis_range_combo = DummyCombo("Last 30 days")

    captured = {"default_filename": None}

    def fake_save_file_name(_parent, _title, default_filename, *_args, **_kwargs):
        captured["default_filename"] = default_filename
        return ("", "PDF Files (*.pdf)")

    monkeypatch.setattr(analysis_mod.QFileDialog, "getSaveFileName", fake_save_file_name)

    page.export()

    assert captured["default_filename"].startswith("analysis_report_last_30_days_")
    assert captured["default_filename"].endswith(".pdf")


def test_export_handles_write_failure_with_warning(monkeypatch):
    page = make_page()

    monkeypatch.setattr(
        analysis_mod.QFileDialog,
        "getSaveFileName",
        lambda *_args, **_kwargs: ("C:/forbidden/report.pdf", "PDF Files (*.pdf)"),
    )

    warnings = []
    monkeypatch.setattr(
        analysis_mod.QMessageBox,
        "warning",
        lambda parent, title, msg: warnings.append((parent, title, msg)),
    )
    def boom(**_kwargs):
        raise OSError("cannot write")

    monkeypatch.setattr(page.analysis_service, "export_pdf_report", boom)

    page.export()

    assert len(warnings) == 1
    assert warnings[0][1] == "Export Failed"
