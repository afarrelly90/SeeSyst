from collections import deque
from datetime import datetime, timedelta

import app.services.dashboard_service as dash_mod
from app.services import database_service
from app.services.dashboard_service import DashboardService
from app.services.utilities import avg, downsample_series_points, safe_max, to_datetime
from app.main_window import MainWindow

def test_dash_page_exists(qtbot, monkeypatch):
    monkeypatch.setattr(MainWindow, "request_telemetry_consent", lambda self: False)
    monkeypatch.setattr(MainWindow, "telemetry_consent_granted", lambda self: False)
    window = MainWindow()
    qtbot.addWidget(window)

    assert hasattr(window.ui, "dash_page"), "dash_page missing from UI"
    assert window.ui.stacked_widget.currentWidget() == window.ui.dash_page


class DummyMonitoringService:
    def __init__(self):
        self.cpu_load_history = deque()
        self.gpu_load_history = deque()
        self.ram_usage_history = deque()
        self.disk_usage_history = deque()
        self.cpu_temp_history = deque()
        self.gpu_temp_history = deque()

    def format_temperature(self, value, degree_symbol=False):
        if value is None:
            return "Unavailable"
        suffix = "C" if not degree_symbol else "degC"
        return f"{value:.1f}{suffix}"

    def load_recent_history(self, hours=12, reset_latest_stats=False):
        self.cpu_load_history.clear()
        self.gpu_load_history.clear()
        self.ram_usage_history.clear()
        self.disk_usage_history.clear()
        self.cpu_temp_history.clear()
        self.gpu_temp_history.clear()

        for row in database_service.get_recent_stats(hours=hours):
            _, ts_raw, cpu, cpu_temp, _, gpu, gpu_temp, _, ram, disk = row
            ts = to_datetime(ts_raw)
            if cpu is not None:
                self.cpu_load_history.append((ts, float(cpu)))
            if gpu is not None:
                self.gpu_load_history.append((ts, float(gpu)))
            if ram is not None:
                self.ram_usage_history.append((ts, float(ram)))
            if disk is not None:
                self.disk_usage_history.append((ts, float(disk)))
            if cpu_temp is not None:
                self.cpu_temp_history.append((ts, float(cpu_temp)))
            if gpu_temp is not None:
                self.gpu_temp_history.append((ts, float(gpu_temp)))

    def clear_history(self):
        self.cpu_load_history.clear()
        self.gpu_load_history.clear()
        self.ram_usage_history.clear()
        self.disk_usage_history.clear()
        self.cpu_temp_history.clear()
        self.gpu_temp_history.clear()

def make_service():
    return DashboardService(DummyMonitoringService())



# 
def test_status_from_score_boundaries():
    service = make_service()

    assert service.status_from_score(85) == "Excellent"
    assert service.status_from_score(70) == "Good"
    assert service.status_from_score(55) == "Fair"
    assert service.status_from_score(40) == "Poor"
    assert service.status_from_score(39) == "Critical"


def test_compute_health_score_empty_stats_is_unavailable():
    service = make_service()
    score, status = service.compute_health_score({})

    assert score == 0
    assert status == "Collecting data"


def test_compute_health_score_high_load_is_poor_or_worse():
    service = make_service()
    stats = {"cpu": 95, "ram": 95, "disk": 95, "cpu_temp": 95, "gpu_temp": None}

    score, status = service.compute_health_score(stats)

    assert score <= 25
    assert status in {"Critical", "Poor"}


def test_count_alerts_counts_each_dimension_once():
    service = make_service()
    stats = {"cpu": 90, "ram": 91, "disk": 92, "cpu_temp": 70, "gpu_temp": 90}

    assert service.count_alerts(stats) == 4


def test_format_disk_direction_labels():
    service = make_service()

    assert service.format_disk(70.0, 2.3) == "70.0% (up 2.3%)"
    assert service.format_disk(70.0, -1.2) == "70.0% (down 1.2%)"
    assert service.format_disk(70.0, 0.0) == "70.0% (flat 0.0%)"


def test_avg_returns_none_for_empty_and_mean_for_values():
    assert avg([]) is None
    assert avg([10, 20, 30]) == 20


def test_safe_max_ignores_none_and_returns_none_when_empty():
    assert safe_max(10, None) == 10
    assert safe_max(None, 20) == 20
    assert safe_max(None, None) is None

def test_to_datetime_parses_timestamp_and_common_string_format():
    ts_dt = to_datetime(1700000000)
    str_dt = to_datetime("2026-03-01 12:30:45")

    assert isinstance(ts_dt, datetime)
    assert str_dt == datetime(2026, 3, 1, 12, 30, 45)


def test_create_recommendations_includes_default_when_healthy():
    service = make_service()
    service.latest_stats = {"cpu": 20, "ram": 30, "disk": 40, "cpu_temp": 45, "gpu_temp": 40}

    recommendations = service.create_recommendations(score=95)

    assert recommendations == ["System looks stable. Continue monitoring for spikes."]


def test_create_recommendations_prioritizes_low_health_message():
    service = make_service()
    service.latest_stats = {"cpu": 95, "ram": 90, "disk": 90, "cpu_temp": 91, "gpu_temp": None}
    recommendations = service.create_recommendations(score=50)

    assert recommendations[0].startswith("Health score is low")
    assert any("disk usage is high" in item for item in recommendations)


def test_get_last_scan_display_time_formats_epoch(monkeypatch):
    service = make_service()
    monkeypatch.setattr("app.services.dashboard_service.get_last_scan", lambda: (10, "1760000000"))

    value = service.get_last_scan_display_time()

    assert value == datetime.fromtimestamp(1760000000).strftime("%d/%m/%Y %H:%M")


def test_get_last_scan_display_time_returns_never_without_record(monkeypatch):
    service = make_service()
    monkeypatch.setattr("app.services.dashboard_service.get_last_scan", lambda: None)

    assert service.get_last_scan_display_time() == "Never"


def test_load_history_populates_all_metric_deques(monkeypatch):
    service = make_service()
    rows = [
        (1, "2026-04-14 10:00:00", 20, 60, None, 30, 65, None, 40, 50),
        (2, "2026-04-14 10:01:00", None, None, None, 35, 70, None, 45, 55),
    ]
    monkeypatch.setattr(
        service.monitoring_service,
        "load_recent_history",
        lambda hours=12, reset_latest_stats=False: DummyMonitoringService.load_recent_history(
            service.monitoring_service,
            hours=hours,
            reset_latest_stats=reset_latest_stats,
        ),
    )
    monkeypatch.setattr("app.services.database_service.get_recent_stats", lambda hours=12: rows)

    service.load_history()

    assert len(service.cpu_history) == 1
    assert len(service.gpu_history) == 2
    assert len(service.ram_history) == 2
    assert len(service.disk_history) == 2
    assert len(service.cpu_temp_history) == 1
    assert len(service.gpu_temp_history) == 2


def test_update_live_stats_appends_expected_values():
    service = make_service()
    now = to_datetime("2026-04-14 11:00:00")
    service.monitoring_service.cpu_load_history.append((now, 20.0))
    service.monitoring_service.cpu_temp_history.append((now, 60.0))
    service.monitoring_service.gpu_temp_history.append((now, 70.0))
    service.bind_history_buffers()

    service.update_live_stats(
        {
            "timestamp": "2026-04-14 11:00:00",
            "cpu": 20,
            "gpu": 30,
            "ram": 40,
            "disk": 50,
            "cpu_temp": 60,
            "gpu_temp": 70,
        }
    )

    assert service.latest_stats["cpu"] == 20
    assert service.cpu_history[-1][1] == 20.0
    assert service.cpu_temp_history[-1][1] == 60.0
    assert service.gpu_temp_history[-1][1] == 70.0


def test_max_points_downsize_and_smoothing_behaviour():
    service = make_service()
    now = datetime.now()

    service.time_window_minutes = 20
    assert service.max_points() == 180
    service.time_window_minutes = 90
    assert service.max_points() == 140
    service.time_window_minutes = 200
    assert service.max_points() == 100
    service.time_window_minutes = 500
    assert service.max_points() == 72

    values = [(now, 0.0), (now, 10.0), (now, 20.0), (now, 30.0), (now, 40.0), (now, 50.0)]
    downsized = service.downsize(values, target_count=3)
    assert len(downsized) <= 3

    smoothed = service.smooth_points([(now, 10.0), (now, 20.0), (now, 30.0), (now, 40.0)])
    assert len(smoothed) == 4
    assert smoothed[0][1] == 10.0
    assert smoothed[-1][1] <= 40.0


def test_downsample_series_points_keeps_existing_buckets_stable():
    base = datetime(2026, 4, 14, 0, 0, 0)
    values = [(base + timedelta(seconds=second), float(second)) for second in range(0, 120)]
    extended = values + [(base + timedelta(seconds=120), 120.0)]

    compact = downsample_series_points(values, target_count=10)
    compact_extended = downsample_series_points(extended, target_count=10)

    assert compact == compact_extended[: len(compact)]
    assert max(value for _, value in compact_extended) >= max(value for _, value in compact)


def test_get_series_points_filters_to_window_and_returns_xy():
    service = make_service()
    service.time_window_minutes = 10
    now = datetime.now()
    history = [
        (now, 50.0),
        (now, 55.0),
        (now, 60.0),
        (now, 65.0),
    ]

    xs, ys = service.get_series_points(history)
    assert len(xs) == len(ys)
    assert ys


def test_get_plot_data_includes_all_primary_series():
    service = make_service()
    now = datetime.now()
    service.cpu_history.append((now, 10.0))
    service.gpu_history.append((now, 20.0))
    service.ram_history.append((now, 30.0))
    service.disk_history.append((now, 40.0))

    data = service.get_plot_data()

    assert set(data.keys()) == {"cpu", "gpu", "ram", "disk"}
    assert len(data["cpu"][0]) == 1


def test_get_health_status_applies_stability_smoothing():
    service = make_service()
    service.latest_stats = {"cpu": 80, "ram": 80, "disk": 80, "cpu_temp": 80, "gpu_temp": 80}
    service.stable_health_score = 50

    score, status = service.get_health_status()

    assert score == 52
    assert status in {"Fair", "Poor", "Good"}


def test_get_summary_payload_contains_expected_fields(monkeypatch):
    service = make_service()
    now = datetime.now()
    service.time_window_minutes = 60
    service.latest_stats = {"cpu": 70, "ram": 80, "disk": 60, "cpu_temp": 75, "gpu_temp": 65}
    for val in [50.0, 60.0, 70.0]:
        service.cpu_history.append((now, val))
    for val in [20.0, 30.0]:
        service.gpu_history.append((now, val))
    for val in [40.0, 50.0, 60.0]:
        service.ram_history.append((now, val))
    for val in [70.0, 72.0, 74.0]:
        service.disk_history.append((now, val))
    for val in [68.0, 72.0, 76.0]:
        service.cpu_temp_history.append((now, val))

    monkeypatch.setattr(service, "get_health_status", lambda: (78, "Good"))
    monkeypatch.setattr(service, "get_last_scan_display_time", lambda: "14/04/2026 12:00")

    payload = service.get_summary_payload()

    assert payload["status"] == "Good"
    assert payload["score"] == 78
    assert payload["alerts"] >= 0
    assert "Average CPU" in payload["trend_text"]
    assert len(payload["breakdown"]) == 4
    assert isinstance(payload["recommendations"], list)


def test_component_status_methods_cover_key_branches():
    service = make_service()

    assert "No data" in service.component_status_cpu({"cpu": None, "cpu_temp": None})
    assert "Heavy usage" in service.component_status_cpu({"cpu": 91, "cpu_temp": 50})
    assert "Thermal alert" in service.component_status_cpu({"cpu": 30, "cpu_temp": 95})

    assert "No data" in service.component_status_gpu({"gpu": None, "gpu_temp": None})
    assert "Critical usage" in service.component_status_gpu({"gpu": 96, "gpu_temp": 50})
    assert "Thermal alert" in service.component_status_gpu({"gpu": 30, "gpu_temp": 95})

    assert "No telemetry" in service.component_status_ram({"ram": None})
    assert "Critically high" in service.component_status_ram({"ram": 95})

    assert "No telemetry" in service.component_status_disk({"disk": None})
    assert "Critically full" in service.component_status_disk({"disk": 95})


def test_format_and_trend_helpers_edge_cases():
    service = make_service()

    assert service.format_avg([]) == "Unavailable"
    assert service.format_peak([], "%") == "Unavailable"
    assert service.format_disk(None, None) == "Unavailable"
    assert "collecting baseline" in service.create_trend_summary([10], [20], [30], "80C", None)
    assert "increased" in service.create_trend_summary([10], [20], [30, 32], "80C", 2.0)
    assert "decreased" in service.create_trend_summary([10], [20], [30, 28], "80C", -2.0)
