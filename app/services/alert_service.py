from datetime import datetime, timedelta

from app.services.database_service import save_alert_history
from app.services.settings_service import alert_history_enabled
from app.services.utilities import format_metric
from app.services.telemetry_statistics import METRICS


class AlertService:
    def __init__(self):
        # rules are conservative so alerts fire only after long periods of  pressure
        self.rules = [
            {
                "key": "cpu_temp",
                "label": "CPU Temperature",
                "threshold": 90.0,
                "sustain_seconds": 60*3,
                "cooldown_seconds": 60*30,
                "unit": "temp",
            },
            {
                "key": "ram",
                "label": "RAM Usage",
                "threshold": 90.0,
                "sustain_seconds": 60*2, # demo purpose, in prod this should be higher like 60*2
                "cooldown_seconds": 60*30,
                "unit": "percent",
            },
            {
                "key": "gpu_temp",
                "label": "GPU Temperature",
                "threshold": 90.0,
                "sustain_seconds": 60*3,
                "cooldown_seconds": 60*30, # 30 minutes
                "unit": "temp",
            },
            {
                "key": "disk",
                "label": "Disk Usage",
                "threshold": 90.0,
                "sustain_seconds": (60*1), # first alert about storage quickly
                "cooldown_seconds": (60*60)*6, # 6 hours, disk alerts can be noisy so longer cooldown
                "unit": "percent",
            },
        ]
        aliases = {"ram": "ram_usage", "disk": "disk_usage"}
        for rule in self.rules:
            rule["threshold"] = METRICS[aliases.get(rule["key"], rule["key"])][2]
        self.state = {
            rule["key"]: {"active_since": None, "last_notified": None}
            for rule in self.rules
        }

    def process_stats(self, stats):
        events = self.alert_check(stats)
        should_persist = alert_history_enabled()
        for event in events:
            event["severity"] = self.alert_severity(event)
            if should_persist:
                save_alert_history(event)
        return events

    def create_notification_message(self, event, temp_formatter):
        duration_minutes = max(1, int(event.get("active_seconds") or 0) // 60)
        value_text = format_metric(
            event.get("value"),
            event.get("unit"),
            temp_formatter=temp_formatter,
        )
        threshold_text = format_metric(
            event.get("threshold"),
            event.get("unit"),
            temp_formatter=temp_formatter,
        )
        label = event.get("label", "Metric")
        message = (
            f"{label} has stayed high for about {duration_minutes} min. "
            f"Current: {value_text} (threshold {threshold_text})."
        )
        return "SeeSyst Alert", message

    def alert_severity(self, event):
        value = event.get("value")
        threshold = event.get("threshold")
        if not isinstance(value, (int, float)) or not isinstance(threshold, (int, float)):
            return "warning"
        return "critical" if (value - threshold) >= 5.0 else "warning"

    def reset_rule_state(self, status):
        status["active_since"] = None
        status["last_notified"] = None

    def is_sustained(self, active_duration, sustain_seconds):
        return active_duration >= timedelta(seconds=sustain_seconds)

    def in_cooldown(self, now, status, cooldown_seconds):
        if status["last_notified"] is None:
            return False
        time_dif = now - status["last_notified"]
        return time_dif < timedelta(seconds=cooldown_seconds)

    def alert_check(self, stats):
        events = []
        now = datetime.now()

        for rule in self.rules:
            key = rule["key"]
            value = stats.get(key)
            status = self.state[key]

            if not isinstance(value, (int, float)):
                self.reset_rule_state(status)
                continue

            if value < rule["threshold"]:
                self.reset_rule_state(status)
                continue

            if status["active_since"] is None:
                status["active_since"] = now

            active_duration = now - status["active_since"]
            if not self.is_sustained(active_duration, rule["sustain_seconds"]):
                continue

            if self.in_cooldown(now, status, rule["cooldown_seconds"]):
                continue

            status["last_notified"] = now
            events.append(
                {
                    "key": key,
                    "label": rule["label"],
                    "value": float(value),
                    "threshold": rule["threshold"],
                    "active_seconds": int(active_duration.total_seconds()),
                    "unit": rule["unit"],
                }
            )

        return events
