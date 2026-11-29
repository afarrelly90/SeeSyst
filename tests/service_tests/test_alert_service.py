from datetime import datetime, timedelta

import app.services.alert_service as alert_mod
from app.services.alert_service import AlertService


def test_alert_fires_after_threshold():
    service = AlertService()
    service.rules = [
        {
            "key": "cpu_temp",
            "label": "CPU Temperature",
            "threshold": 90.0,
            "sustain_seconds": 60,
            "cooldown_seconds": 600,
            "unit": "temp",
        }
    ]
    service.state = {"cpu_temp": {"active_since": datetime.now() - timedelta(seconds=61), "last_notified": None}}
    events = service.alert_check({"cpu_temp": 93.0})

    assert len(events) == 1
    assert events[0]["key"] == "cpu_temp"
    assert events[0]["value"] == 93.0


def test_alert_respects_cooldown():
    service = AlertService()
    service.rules = [
        {
        "key": "ram",
        "label": "RAM Usage",
        "threshold": 90.0,
        "sustain_seconds": 0,
        "cooldown_seconds": 600,
        "unit": "percent",
        }
    ]

    service.state = {"ram": {"active_since": None, "last_notified": None}}
    first = service.alert_check({"ram": 95.0})
    second = service.alert_check({"ram": 95.0})
    assert len(first) == 1
    assert second == []

# alert should fire again if metric recovers below threshold and then goes over it again, even within cooldown period
def test_alert_fires_after_recovery(): 
    service = AlertService()
    service.rules = [
        {"key": "ram",
        "label": "RAM Usage",
        "threshold": 90.0,
        "sustain_seconds": 0,
        "cooldown_seconds": 600,
        "unit": "percent",
        }

    ]
    service.state = {"ram": {"active_since": None, "last_notified": None}}
    first = service.alert_check({"ram": 96.0})
    service.alert_check({"ram": 40.0})
    second = service.alert_check({"ram": 96.0})

    assert len(first) == 1
    assert len(second) == 1


def test_process_stats_adds_severity_and_saves_events(monkeypatch):
    service = AlertService()
    service.alert_check = lambda _stats: [{"value": 96.0, "threshold": 90.0, "key": "cpu_temp", "label": "CPU", "active_seconds": 120, "unit": "temp"}]
    saved = []
    monkeypatch.setattr(alert_mod, "save_alert_history", lambda event: saved.append(dict(event)))
    monkeypatch.setattr(alert_mod, "alert_history_enabled", lambda: True)

    events = service.process_stats({"cpu_temp": 96.0})

    assert events[0]["severity"] == "critical"
    assert saved and saved[0]["severity"] == "critical"


def test_process_stats_skips_persist_when_alert_history_disabled(monkeypatch):
    service = AlertService()
    service.alert_check = lambda _stats: [{"value": 96.0, "threshold": 90.0, "key": "cpu_temp", "label": "CPU", "active_seconds": 120, "unit": "temp"}]
    saved = []
    monkeypatch.setattr(alert_mod, "save_alert_history", lambda event: saved.append(dict(event)))
    monkeypatch.setattr(alert_mod, "alert_history_enabled", lambda: False)

    events = service.process_stats({"cpu_temp": 96.0})

    assert events[0]["severity"] == "critical"
    assert saved == []


def test_create_notification_message_formats_duration_and_values():
    service = AlertService()

    title, msg = service.create_notification_message(
        {
            "label": "CPU Temperature",
            "value": 91.2,
            "threshold": 90.0,
            "active_seconds": 30,
            "unit": "temp",
        },
        lambda value: f"{value:.1f}C",
    )

    assert title == "SeeSyst Alert"
    assert "about 1 min" in msg
    assert "threshold" in msg


def test_alert_severity_defaults_and_threshold_gap():
    service = AlertService()

    assert service.alert_severity({"value": None, "threshold": 90}) == "warning"
    assert service.alert_severity({"value": 94.9, "threshold": 90.0}) == "warning"
    assert service.alert_severity({"value": 95.0, "threshold": 90.0}) == "critical"


def test_reset_and_timing_helpers():
    service = AlertService()
    status = {"active_since": datetime.now(), "last_notified": datetime.now()}

    service.reset_rule_state(status)
    assert status == {"active_since": None, "last_notified": None}

    assert service.is_sustained(timedelta(seconds=10), sustain_seconds=5) is True
    now = datetime.now()
    assert service.in_cooldown(now, {"last_notified": None}, cooldown_seconds=20) is False
    assert service.in_cooldown(now, {"last_notified": now - timedelta(seconds=5)}, cooldown_seconds=20) is True
