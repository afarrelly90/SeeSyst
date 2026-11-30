import json
from datetime import datetime, timedelta

import pytest

from app.pages.analysis_page import DisplayUnits
from app.services import analysis_service as module
from app.services.analysis_service import AnalysisService
from app.services.telemetry_statistics import add_sample


def bucket(timestamp, count=120, **metrics):
    summary = {}
    for index in range(count):
        add_sample(summary, timestamp.timestamp() + index * 3, metrics)
    return {"ts": timestamp, "summary": summary}


@pytest.fixture
def weekly(monkeypatch):
    now = datetime(2026, 11, 30, 15, 45)
    end = now.replace(minute=0)
    rows = [bucket(end - timedelta(days=10), cpu_usage=10, cpu_temp=55, ram_usage=40),
            bucket(end - timedelta(days=3), 110, cpu_usage=20, cpu_temp=60, ram_usage=50),
            bucket(end - timedelta(days=1), 10, cpu_usage=100, cpu_temp=60, ram_usage=50)]
    calls = []
    def read(start, stop):
        calls.append((start, stop))
        return rows
    monkeypatch.setattr(module, "read_analysis_buckets", read)
    result = AnalysisService(DisplayUnits("C")).load_weekly_comparison(now)
    return result, calls, end


def test_weeks_are_non_overlapping_complete_hours_and_averages_are_sample_weighted(weekly):
    result, calls, end = weekly
    assert calls == [(end - timedelta(days=14), end)]
    assert result["period_start"] == end - timedelta(days=7)
    rows = AnalysisService(DisplayUnits("C")).weekly_rows({"weekly_comparison": result})
    cpu = rows[0]
    assert cpu["current"] == pytest.approx((110 * 20 + 10 * 100) / 120)
    assert cpu["previous"] == 10
    assert cpu["delta"] == pytest.approx(16.6666667)
    assert "points" in cpu["change_text"]
    assert "busier" in cpu["change_text"]
    assert "Limited monitoring" in AnalysisService(DisplayUnits("C")).weekly_summary({"weekly_comparison": result})


def test_week_boundary_samples_are_not_duplicated_and_current_hour_is_excluded(monkeypatch):
    end = datetime(2026, 11, 30, 15)
    start = end - timedelta(days=7)
    previous_start = end - timedelta(days=14)
    rows = [bucket(previous_start - timedelta(hours=1), cpu_usage=99), bucket(previous_start, cpu_usage=10),
            bucket(start, cpu_usage=20), bucket(end, cpu_usage=99)]
    monkeypatch.setattr(module, "read_analysis_buckets", lambda *_args: rows)
    result = AnalysisService(DisplayUnits("C")).load_weekly_comparison(end + timedelta(minutes=45))
    assert result["statistics"]["sample_count"] == 120
    assert result["previous_statistics"]["sample_count"] == 120
    assert result["statistics"]["metrics"]["cpu_usage"]["sum"] == 2400


def test_fahrenheit_delta_is_scaled_without_adding_the_temperature_offset(weekly):
    result, _calls, _end = weekly
    service = AnalysisService(DisplayUnits("F"))
    row = next(row for row in service.weekly_rows({"weekly_comparison": result}) if row["key"] == "cpu_temp")
    assert row["current_text"] == "140.0°F"
    assert row["previous_text"] == "131.0°F"
    assert row["change_text"].startswith("+9.0 °F")
    assert row["delta"] == 5  # Stored/AI values remain Celsius.


def test_missing_sensors_and_short_baselines_never_become_zero_or_no_change(weekly):
    result, _calls, _end = weekly
    service = AnalysisService(DisplayUnits("C"))
    rows = {row["key"]: row for row in service.weekly_rows({"weekly_comparison": result})}
    assert rows["gpu_usage"]["current"] is None
    assert rows["gpu_usage"]["delta"] is None
    assert rows["gpu_usage"]["change_text"] == "No recent readings"
    result["previous_statistics"]["metrics"]["cpu_usage"]["count"] = 1
    row = service.weekly_rows({"weekly_comparison": result})[0]
    assert row["delta"] is None
    assert row["change_text"] == "More readings needed"


def test_ai_weekly_payload_is_json_serializable_with_explicit_coverage_and_units(weekly):
    result, _calls, _end = weekly
    payload = AnalysisService(DisplayUnits("F")).weekly_payload({"weekly_comparison": result})
    assert json.loads(json.dumps(payload))["metrics"][0]["delta"] == pytest.approx(16.6666667)
    assert payload["coverage"] > 0
    assert "Celsius or percentage points" in payload["note"]


def test_ai_readings_use_measured_averages_and_threshold_frequency_in_celsius():
    summary = {}
    for index, temperature in enumerate((60, 90)):
        add_sample(summary, 1000 + index * 3, {"cpu_usage": 10 + index * 40, "gpu_temp": temperature})
    series = {"points": [], "statistics": summary, "keys": AnalysisService.analysis_keys,
              "process_resources": {"samples": 2}, "coverage": .29, "observed_seconds": 6}
    payload = AnalysisService(DisplayUnits("F")).ai_payload(series, "Last 7 days", "All Metrics")
    gpu = payload["measured_metrics"]["gpu_temp"]
    assert gpu["average"] == 75
    assert gpu["peak"] == 90
    assert gpu["fraction_at_or_above_threshold"] == .5
    assert payload["measured_metrics"]["cpu_usage"]["average"] == 30
    assert payload["measured_metrics"]["ram_usage"]["average"] is None
    assert "Top-app summaries" in payload["observation_note"]
    assert "not hardware safety limits" in payload["observation_note"]
    assert payload["process_resources"]["samples"] == 2
    json.dumps(payload, allow_nan=False)


def test_report_includes_weekly_comparison_and_escapes_its_values():
    service = AnalysisService(DisplayUnits("C"))
    html = service.build_report_html(datetime.now(), "Last 7 days", "All Metrics", [], [], "", "CPU", "RAM", "Disk",
        weekly_comparison={"summary": "Limited <history>", "rows": [("Memory used", "50.0%", "40.0%", "+10.0 points")]})
    assert "What changed since last week?" in html
    assert "Limited &lt;history&gt;" in html
    assert "+10.0 points" in html
