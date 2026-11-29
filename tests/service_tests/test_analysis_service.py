from app.services.analysis_service import AnalysisService
import app.services.analysis_service as analysis_mod

DEGREE_SYMBOL = "\u00b0"

class DummyMonitoringService:
    def __init__(self, unit="C"):
        self.unit = unit

    def get_temperature_unit(self):
        return self.unit

    def get_temp_unit_label(self, degree_symbol=True):
        if self.unit == "F":
            return DEGREE_SYMBOL + "F" if degree_symbol else "F"
        return DEGREE_SYMBOL + "C" if degree_symbol else "C"

    def convert_temperature(self, value):
        if value is None:
            return None
        if self.unit == "F":
            return (value * 9 / 5) + 32
        return value


def test_temp_text_uses_unit_label_without_reconverting_value():
    service = AnalysisService(DummyMonitoringService(unit="F"))

    assert service.temp_text(180.0) == "180.0" + DEGREE_SYMBOL + "F"


def test_metric_key_maps_expected_labels():
    service = AnalysisService(DummyMonitoringService())

    assert service.metric_key("Thermals") == "thermals"
    assert service.metric_key("Resource Usage") == "usage"
    assert service.metric_key("Storage") == "storage"
    assert service.metric_key("Anything Else") == "all"


def test_recommendation_rows_include_thermal_risk_for_fahrenheit_data():
    service = AnalysisService(DummyMonitoringService(unit="F"))
    series = {
        "points": [
        {"cpu_temp": 180.0, "ram_usage": 40.0, "disk_usage": 50.0},
        {"cpu_temp": 181.0, "ram_usage": 42.0, "disk_usage": 50.2},]
    }

    rows = service.recommendation_rows(series)

    assert any(row[0] == "CPU Temperature" for row in rows)
    cpu_row = next(row for row in rows if row[0] == "CPU Temperature")
    assert DEGREE_SYMBOL + "F" in cpu_row[2]


def test_axis_ticks_keeps_last_label_when_sampling():
    service = AnalysisService(DummyMonitoringService())
    points = [{"x_label": f"P{i}"} for i in range(25)]

    ticks = service.axis_ticks(points, max_labels=8)
    assert ticks[-1][0] == len(points)- 1 # last point index
    assert ticks[-1][1] == f"P{len(points) - 1}" # last point label


def test_ai_telemetry_payload_includes_expected_metadata():
    service = AnalysisService(DummyMonitoringService())
    series = {
        "range_key": "7d",
        "points": [
            {"cpu_usage": 25.0, "gpu_usage": 30.0, "ram_usage": 45.0, "disk_usage": 61.0, "cpu_temp": 62.0, "gpu_temp": 60.0},
            {"cpu_usage": 35.0, "gpu_usage": 41.0, "ram_usage": 55.0, "disk_usage": 63.5, "cpu_temp": 65.0, "gpu_temp": 62.0},
        ],
    }

    payload = service.ai_payload(series, "Last 7 days", "All Metrics")

    assert payload["selected_range"] == "Last 7 days"
    assert payload["metric_focus"] == "All Metrics"
    assert payload["range_key"] == "7d"
    assert payload["sample_count"] == 2
    assert payload["latest_snapshot"]["cpu_usage"] == 35.0
    assert isinstance(payload["trend_alerts"], list)
    assert isinstance(payload["recommendation_rows"], list)


def test_format_ai_analysis_renders_sections_and_severity():
    service = AnalysisService(DummyMonitoringService())
    analysis_text = """
**SUMMARY:**
System is stable with occasional RAM usage spikes.

**ISSUES:**
- High RAM usage during multitasking
- CPU thermal throttling detected

**RECOMMENDATIONS:**
- Close unnecessary background apps
- Clean dust from cooler
""".strip()

    rendered = service.format_ai_analysis(analysis_text)

    assert "SUMMARY" in rendered
    assert "ISSUES" in rendered
    assert "RECOMMENDATIONS" in rendered
    assert "stable" in rendered.lower()
    assert "RAM usage" in rendered


def test_parse_ai_analysis_sections_extracts_three_parts():
    service = AnalysisService(DummyMonitoringService())
    analysis_text = """
**SUMMARY:**
System performing well with minor issues.

**ISSUES:**
- Memory usage at 85%
- Disk space low

**RECOMMENDATIONS:**
- Clear temporary files
- Install more RAM
""".strip()

    sections = service.split_sections(analysis_text)

    assert "System performing well" in sections["summary"]
    assert len(sections["issues"]) == 2
    assert "Memory usage" in sections["issues"][0]
    assert len(sections["recommendations"]) == 2
    assert "temporary files" in sections["recommendations"][0].lower()


def test_split_sections_uses_preface_as_summary_when_summary_header_missing():
    service = AnalysisService(DummyMonitoringService())
    analysis_text = """
Overall system health is stable for the selected period with mild RAM pressure during peak hours.

ISSUES:
- Memory usage spikes during multitasking windows

RECOMMENDATIONS:
- Close non-essential background apps
""".strip()

    sections = service.split_sections(analysis_text)

    assert "overall system health" in sections["summary"].lower()
    assert len(sections["issues"]) == 1
    assert "memory usage spikes" in sections["issues"][0].lower()
    assert len(sections["recommendations"]) == 1


def test_split_sections_ignores_placeholder_but_keeps_real_summary_text():
    service = AnalysisService(DummyMonitoringService())
    analysis_text = """
Summary: no summary returned
System appears generally stable over the selected period with mild RAM pressure under load.
Issues:
- RAM usage is frequently above 90% during peak sessions
Recommendations:
- Close heavy background processes
""".strip()

    sections = service.split_sections(analysis_text)

    assert "generally stable" in sections["summary"].lower()


def test_split_sections_strips_leading_markdown_markers_from_summary():
    service = AnalysisService(DummyMonitoringService())
    analysis_text = """
SUMMARY:
**System remains stable with occasional short RAM spikes.
ISSUES:
- No sustained performance bottlenecks found.
RECOMMENDATIONS:
- Keep monitoring during heavier workloads.
""".strip()

    sections = service.split_sections(analysis_text)

    assert sections["summary"].startswith("System remains stable")
    assert not sections["summary"].startswith("**")


def test_range_key_and_min_points_defaults():
    service = AnalysisService(DummyMonitoringService())

    assert service.range_key("Last 7 days") == "7d"
    assert service.range_key("Last 30 days") == "30d"
    assert service.range_key("Last 6 months") == "6m"
    assert service.range_key("Past year") == "1y"
    assert service.range_key("unknown") == "7d"

    assert service.min_points("7d") == 3
    assert service.min_points("30d") == 7
    assert service.min_points("6m") == 4
    assert service.min_points("1y") == 3
    assert service.min_points("other") == 2


def test_to_celsius_converts_only_when_unit_is_fahrenheit():
    c_service = AnalysisService(DummyMonitoringService(unit="C"))
    f_service = AnalysisService(DummyMonitoringService(unit="F"))

    assert c_service.to_celsius(50) == 50.0
    assert f_service.to_celsius(212) == 100.0
    assert f_service.to_celsius(None) is None


def test_summary_labels_and_analysis_rules_cover_threshold_paths(monkeypatch):
    service = AnalysisService(DummyMonitoringService(unit="C"))
    series = {"points": [{"cpu_temp": 82.0, "gpu_temp": 79.0, "ram_usage": 86.0, "disk_usage": 10.0}, {"cpu_temp": 84.0, "gpu_temp": 81.0, "ram_usage": 88.0, "disk_usage": 12.5}]}

    labels = service.summary_labels(series)
    rules = service.analysis_rules(series)

    assert "Average CPU Temperature" in labels["cpu"]
    assert "Average GPU Temperature" in labels["cpu"]
    assert labels["disk"].startswith("Average Disk Usage: up")
    assert any("cpu temperature" in rule.lower() for rule in rules)
    assert any("gpu temperature" in rule.lower() for rule in rules)
    assert any("ram usage" in rule.lower() for rule in rules)
    assert any("disk usage" in rule.lower() for rule in rules)

    stable_series = {"points": [{"cpu_temp": 40.0, "ram_usage": 20.0, "disk_usage": 33.2}]}
    stable_rules = service.analysis_rules(stable_series)
    assert stable_rules == ["No persistent bottleneck signals detected for this range."]


def test_period_slot_and_aggregate_skip_missing_timestamps():
    service = AnalysisService(DummyMonitoringService())
    ts = analysis_mod.datetime(2026, 4, 14, 10, 0, 0)

    assert service.period_slot(ts, "month")[0] == (2026, 4)
    assert service.period_slot(ts, "week")[1].weekday() == 0
    assert service.period_slot(ts, "day")[1].day == 14

    points = [
        {"ts": ts, "cpu_usage": 30, "gpu_usage": 20, "ram_usage": 40, "disk_usage": 50, "cpu_temp": 60, "gpu_temp": 55},
        {"ts": ts, "cpu_usage": 50, "gpu_usage": 30, "ram_usage": 60, "disk_usage": 70, "cpu_temp": 70, "gpu_temp": 65},
        {"ts": None, "cpu_usage": 99},
    ]
    rows = service.aggregate(points, "day", "%a")
    assert len(rows) == 1
    assert rows[0]["cpu_usage"] == 40.0


def test_load_series_uses_plot_points_and_metric_selection(monkeypatch):
    service = AnalysisService(DummyMonitoringService())
    monkeypatch.setattr(service, "range_points", lambda rk: [{"x_label": "a"}] if rk == "30d" else [])
    monkeypatch.setattr(service, "plot_points", lambda points, range_key: ([{"x_label": "P1"}], "Date"))

    result = service.load_series("Last 30 days", "Storage")

    assert result["range_key"] == "30d"
    assert result["keys"] == ["disk_usage"]
    assert result["x_axis_title"] == "Date"
    assert result["points"][0]["x_label"] == "P1"


def test_plot_points_for_6m_includes_year_in_label():
    service = AnalysisService(DummyMonitoringService())
    points = [
        {"ts": analysis_mod.datetime(2025, 11, 5), "cpu_usage": 20, "gpu_usage": 10, "ram_usage": 40, "disk_usage": 50, "cpu_temp": 55, "gpu_temp": 50},
        {"ts": analysis_mod.datetime(2026, 4, 5), "cpu_usage": 30, "gpu_usage": 15, "ram_usage": 45, "disk_usage": 55, "cpu_temp": 58, "gpu_temp": 52},
    ]

    plotted, axis_title = service.plot_points(points, "6m")

    assert axis_title == "Month"
    assert any("2025" in row["x_label"] or "2026" in row["x_label"] for row in plotted)


def test_parse_response_handles_dict_nested_and_raw_text():
    service = AnalysisService(DummyMonitoringService())
    assert service.parse_response('{"analysis":"ok"}') == "ok"
    assert service.parse_response('{"body":"{\\"analysis\\":\\"nested\\"}"}') == "nested"
    assert service.parse_response('{"body":{"analysis":"dict-body"}}') == "dict-body"
    assert service.parse_response("not-json") == "not-json"
    assert service.parse_response('{"x":1}') == ""


def test_convert_temps_in_text_respects_user_unit():
    f_service = AnalysisService(DummyMonitoringService(unit="F"))
    c_service = AnalysisService(DummyMonitoringService(unit="C"))

    assert "212" in f_service.convert_temps_in_text("CPU at 100°C")
    assert "100" in c_service.convert_temps_in_text("CPU at 212°F")
    assert "85°C" in c_service.convert_temps_in_text("CPU at 85°C")


def test_run_ai_success_and_error_paths(monkeypatch):
    service = AnalysisService(DummyMonitoringService())

    class FakeResponse:
        def __init__(self, body):
            self.body = body

        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, tb):
            return False

        def read(self):
            return self.body.encode("utf-8")

    monkeypatch.setattr(analysis_mod.urllib.request, "urlopen", lambda req, timeout=30: FakeResponse('{"analysis":"hello"}'))
    assert service.run_ai("https://example.test", {"x": 1}) == "hello"

    class FakeHTTPError(analysis_mod.urllib.error.HTTPError):
        def __init__(self):
            super().__init__(url="u", code=500, msg="bad", hdrs=None, fp=None)

        def read(self):
            return b"server exploded"

    def raise_http(_req, timeout=30):
        raise FakeHTTPError()

    monkeypatch.setattr(analysis_mod.urllib.request, "urlopen", raise_http)
    try:
        service.run_ai("https://example.test", {"x": 1})
        assert False, "expected RuntimeError"
    except RuntimeError as exc:
        assert "HTTP 500" in str(exc)

    def raise_url(_req, timeout=30):
        raise analysis_mod.urllib.error.URLError("offline")

    monkeypatch.setattr(analysis_mod.urllib.request, "urlopen", raise_url)
    try:
        service.run_ai("https://example.test", {"x": 1})
        assert False, "expected RuntimeError"
    except RuntimeError as exc:
        assert "Could not get an AI response" in str(exc)


def test_ai_export_text_returns_fallback_for_non_string():
    service = AnalysisService(DummyMonitoringService())

    assert service.ai_export_text({"analysis": "x"}) == "Unable to format AI data"


def test_build_report_html_includes_ai_section_only_when_text_present():
    service = AnalysisService(DummyMonitoringService())

    html_with_ai = service.build_report_html(
        generated_at=analysis_mod.datetime(2026, 4, 19, 9, 30, 0),
        range_text="Last 7 days",
        metric_text="All Metrics",
        trend_alerts=["CPU high"],
        recommendations=[("CPU", "Signal", "Evidence", "Impact", "Action")],
        ai_text="Line one\nLine two",
        summary_cpu="CPU summary",
        summary_ram="RAM summary",
        summary_disk="Disk summary",
    )
    assert "Range: Last 7 days</span> <span class='chip'>Focus: All Metrics" in html_with_ai
    assert "<h2>AI Analysis</h2>" in html_with_ai
    assert "Line one<br>Line two" in html_with_ai

    html_without_ai = service.build_report_html(
        generated_at=analysis_mod.datetime(2026, 4, 19, 9, 30, 0),
        range_text="Last 7 days",
        metric_text="All Metrics",
        trend_alerts=["CPU high"],
        recommendations=[("CPU", "Signal", "Evidence", "Impact", "Action")],
        ai_text="",
        summary_cpu="CPU summary",
        summary_ram="RAM summary",
        summary_disk="Disk summary",
    )
    assert "<h2>AI Analysis</h2>" not in html_without_ai


def test_export_pdf_report_writes_pdf_and_saves_history(monkeypatch):
    service = AnalysisService(DummyMonitoringService())
    captured = {"html": None, "save": None}

    monkeypatch.setattr(
        service,
        "write_pdf_report",
        lambda path, html: captured.update({"path": path, "html": html}),
    )
    monkeypatch.setattr(
        analysis_mod,
        "save_analysis_report_history",
        lambda **kwargs: captured.update({"save": kwargs}),
    )
    monkeypatch.setattr(analysis_mod, "report_export_history_enabled", lambda: True)

    timestamp = analysis_mod.datetime(2026, 4, 19, 10, 0, 0)
    service.export_pdf_report(
        path="C:/tmp/analysis_report.pdf",
        generated_at=timestamp,
        range_text="Last 30 days",
        metric_text="Storage",
        trend_alerts=["Disk usage is trending upward"],
        recommendations=[("Disk", "Up", "+5%", "Risk", "Cleanup")],
        ai_text="",
        summary_cpu="CPU ok",
        summary_ram="RAM ok",
        summary_disk="Disk up",
        ai_included=False,
    )

    assert captured["path"] == "C:/tmp/analysis_report.pdf"
    assert "SeeSyst Analysis Report" in captured["html"]
    assert captured["save"]["file_path"] == "C:/tmp/analysis_report.pdf"
    assert captured["save"]["range_text"] == "Last 30 days"
    assert captured["save"]["metric_text"] == "Storage"
    assert captured["save"]["ai_included"] is False
    assert captured["save"]["timestamp"] == timestamp


def test_export_pdf_report_skips_history_when_disabled(monkeypatch):
    service = AnalysisService(DummyMonitoringService())
    captured = {"save_calls": 0}

    monkeypatch.setattr(service, "write_pdf_report", lambda _path, _html: None)
    monkeypatch.setattr(
        analysis_mod,
        "save_analysis_report_history",
        lambda **_kwargs: captured.__setitem__("save_calls", captured["save_calls"] + 1),
    )
    monkeypatch.setattr(analysis_mod, "report_export_history_enabled", lambda: False)

    service.export_pdf_report(
        path="C:/tmp/analysis_report.pdf",
        generated_at=analysis_mod.datetime(2026, 4, 19, 10, 0, 0),
        range_text="Last 30 days",
        metric_text="Storage",
        trend_alerts=["Disk usage is trending upward"],
        recommendations=[("Disk", "Up", "+5%", "Risk", "Cleanup")],
        ai_text="",
        summary_cpu="CPU ok",
        summary_ram="RAM ok",
        summary_disk="Disk up",
        ai_included=False,
    )

    assert captured["save_calls"] == 0


def test_run_ai_timeout_error_message(monkeypatch):
    service = AnalysisService(DummyMonitoringService())

    def raise_timeout(_req, timeout=30):
        raise analysis_mod.urllib.error.URLError("timed out")

    monkeypatch.setattr(analysis_mod.urllib.request, "urlopen", raise_timeout)

    try:
        service.run_ai("https://example.test", {"x": 1})
        assert False, "expected RuntimeError"
    except RuntimeError as exc:
        assert "request timed out" in str(exc).lower()


def test_ai_cooldown_hours_and_metric_list_fallbacks():
    service = AnalysisService(DummyMonitoringService())

    assert service.ai_cooldown_hours("Last 7 days") == analysis_mod.AI_COOLDOWN_HOURS_BY_RANGE["7d"]
    assert service.ai_cooldown_hours("Unknown range") == analysis_mod.AI_COOLDOWN_HOURS_BY_RANGE["7d"]
    assert service.metric_list("unexpected") == [
        "cpu_temp",
        "gpu_temp",
        "cpu_usage",
        "gpu_usage",
        "ram_usage",
        "disk_usage",
    ]


def test_summary_labels_cover_collecting_baseline_downward_and_stable_disk_text():
    service = AnalysisService(DummyMonitoringService())

    baseline = service.summary_labels({"points": [{"disk_usage": 40.0}]})
    assert baseline["disk"] == "Average Disk Usage: collecting baseline"

    downward = service.summary_labels(
        {"points": [{"disk_usage": 55.0}, {"disk_usage": 50.0}]}
    )
    assert downward["disk"] == "Average Disk Usage: down 5.0%"

    stable = service.summary_labels(
        {"points": [{"disk_usage": 50.0}, {"disk_usage": 50.2}]}
    )
    assert stable["disk"] == "Average Disk Usage: stable"


def test_recommendation_rows_add_anomaly_entries_and_stable_fallback():
    service = AnalysisService(DummyMonitoringService(unit="C"))

    anomaly_series = {
        "points": [
            {"cpu_usage": 10.0, "cpu_temp": 75.0, "gpu_usage": 10.0, "gpu_temp": 70.0},
            {"cpu_usage": 15.0, "cpu_temp": 76.0, "gpu_usage": 12.0, "gpu_temp": 71.0},
            {"cpu_usage": 90.0, "cpu_temp": 45.0, "gpu_usage": 80.0, "gpu_temp": 50.0},
            {"cpu_usage": 85.0, "cpu_temp": 46.0, "gpu_usage": 82.0, "gpu_temp": 51.0},
        ]
    }

    rows = service.recommendation_rows(anomaly_series)

    assert any(row[0] == "CPU Thermal Anomaly" for row in rows)
    assert any(row[0] == "GPU Thermal Anomaly" for row in rows)

    stable_rows = service.recommendation_rows({"points": [{"cpu_usage": 20.0, "disk_usage": 30.0}]})
    assert stable_rows == [
        (
            "System",
            "Stable",
            "No persistent negative trend",
            "Low",
            "Continue routine monitoring.",
        )
    ]


def test_recommendation_rows_add_cpu_thermal_advisory_without_escalating_to_anomaly():
    service = AnalysisService(DummyMonitoringService(unit="C"))

    advisory_series = {
        "points": [
            {"cpu_usage": 10.0, "cpu_temp": 61.0},
            {"cpu_usage": 15.0, "cpu_temp": 62.0},
            {"cpu_usage": 35.0, "cpu_temp": 58.0},
            {"cpu_usage": 40.0, "cpu_temp": 57.0},
        ]
    }

    rows = service.recommendation_rows(advisory_series)

    assert any(row[0] == "CPU Thermal Advisory" for row in rows)
    assert not any(row[0] == "CPU Thermal Anomaly" for row in rows)


def test_recommendation_rows_add_gpu_thermal_advisory_without_escalating_to_anomaly():
    service = AnalysisService(DummyMonitoringService(unit="C"))

    advisory_series = {
        "points": [
            {"gpu_usage": 10.0, "gpu_temp": 56.0},
            {"gpu_usage": 15.0, "gpu_temp": 57.0},
            {"gpu_usage": 35.0, "gpu_temp": 48.0},
            {"gpu_usage": 40.0, "gpu_temp": 47.0},
        ]
    }

    rows = service.recommendation_rows(advisory_series)

    assert any(row[0] == "GPU Thermal Advisory" for row in rows)
    assert not any(row[0] == "GPU Thermal Anomaly" for row in rows)


def test_range_points_merges_daily_and_recent_rows(monkeypatch):
    service = AnalysisService(DummyMonitoringService(unit="F"))
    now = analysis_mod.datetime.now().replace(hour=12, minute=0, second=0, microsecond=0)
    recent_day = now.strftime("%Y-%m-%d")
    older_day = (now - analysis_mod.timedelta(days=1)).strftime("%Y-%m-%d")
    old_outside_range = (now - analysis_mod.timedelta(days=40)).strftime("%Y-%m-%d")

    monkeypatch.setattr(
        analysis_mod,
        "get_daily_averages",
        lambda: [
            (old_outside_range, 10, 20, 30, 40, None, None, 50, 60),
            (older_day, 21, 31, 41, 51, None, None, 61, 71),
        ],
    )
    monkeypatch.setattr(
        analysis_mod,
        "get_recent_stats",
        lambda hours: [
            (1, now.isoformat(sep=" "), 22, 32, None, 42, 52, None, 62, 72),
        ],
    )

    points = service.range_points("7d")

    assert len(points) == 2
    assert points[0]["cpu_usage"] == 21
    assert points[1]["cpu_usage"] == 22
    assert points[0]["cpu_temp"] == service.monitoring_service.convert_temperature(31)
    assert points[1]["gpu_temp"] == service.monitoring_service.convert_temperature(52)


def test_axis_ticks_returns_empty_for_no_points_and_all_indexes_when_short():
    service = AnalysisService(DummyMonitoringService())

    assert service.axis_ticks([]) == []
    points = [{"x_label": "A"}, {"x_label": "B"}]
    assert service.axis_ticks(points, max_labels=4) == [(0, "A"), (1, "B")]


def test_series_info_and_ai_payload_handle_sparse_points():
    service = AnalysisService(DummyMonitoringService(unit="F"))
    series = {
        "points": [
            {"cpu_usage": 20.0, "disk_usage": 50.0, "cpu_temp": 86.0},
            {"gpu_usage": 30.0, "disk_usage": 49.0, "gpu_temp": 104.0},
        ]
    }

    stats = service.series_info(series)
    payload = service.ai_payload(series, "Last 30 days", "Thermals")

    assert stats["disk_change"] == -1.0
    assert stats["cpu_temp_peak"] == 86.0
    assert stats["gpu_temp_peak"] == 104.0
    assert payload["range_key"] == "30d"
    assert payload["range_days"] == 30
    assert payload["latest_snapshot"]["cpu_usage"] is None
    assert payload["trend_deltas"]["disk_usage"] == -1.0
    assert payload["averages"]["cpu_temp"] == 30.0


def test_parse_response_and_run_ai_raise_when_analysis_missing(monkeypatch):
    service = AnalysisService(DummyMonitoringService())

    assert service.parse_response('{"body":"not-json"}') == ""

    class FakeResponse:
        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, tb):
            return False

        def read(self):
            return b'{"body":"not-json"}'

    monkeypatch.setattr(analysis_mod.urllib.request, "urlopen", lambda req, timeout=60: FakeResponse())

    try:
        service.run_ai("https://example.test", {"x": 1})
        assert False, "expected RuntimeError"
    except RuntimeError as exc:
        assert "did not include an analysis field" in str(exc)


def test_split_sections_supports_inline_alias_headers_and_format_defaults():
    service = AnalysisService(DummyMonitoringService())
    text = """
Executive Summary: Healthy overall with light RAM pressure.
Issues: brief spike in memory use
Recommendations: keep background apps trimmed
""".strip()

    sections = service.split_sections(text)
    rendered = service.format_ai_analysis("Overview: All good overall.")

    assert sections["summary"] == "Healthy overall with light RAM pressure."
    assert sections["issues"] == ["brief spike in memory use"]
    assert sections["recommendations"] == ["keep background apps trimmed"]
    assert rendered == "SUMMARY\nAll good overall.\n\nISSUES\n- No issues found.\n\nRECOMMENDATIONS\n- No recommendations found."


def test_format_ai_analysis_rejects_non_string_input():
    service = AnalysisService(DummyMonitoringService())

    assert service.format_ai_analysis({"summary": "bad"}) == "Invalid analysis data format."


