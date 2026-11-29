from datetime import datetime, timedelta

from app.services.database_service import get_last_scan
from app.services.utilities import avg, downsample_series_points, epoch_to_datetime, max_plot_points, safe_max


class DashboardService:
    def __init__(self, monitoring_service):
        self.monitoring_service = monitoring_service
        self.latest_stats = {}
        self.time_window_minutes = 10
        self.bind_history_buffers()
        self.stable_health_score = None

    def set_time_window(self, minutes):
        self.time_window_minutes = minutes

    def bind_history_buffers(self):
        self.cpu_history = self.monitoring_service.cpu_load_history
        self.gpu_history = self.monitoring_service.gpu_load_history
        self.ram_history = self.monitoring_service.ram_usage_history
        self.disk_history = self.monitoring_service.disk_usage_history
        self.cpu_temp_history = self.monitoring_service.cpu_temp_history
        self.gpu_temp_history = self.monitoring_service.gpu_temp_history

    def clear_history(self):
        self.monitoring_service.clear_history()
        self.bind_history_buffers()
        self.latest_stats = {}

    def load_history(self):
        self.monitoring_service.load_recent_history(hours=12, reset_latest_stats=False)
        self.bind_history_buffers()

    def update_live_stats(self, stats):
        self.latest_stats = stats

    def get_plot_data(self):
        return {
            "cpu": self.get_series_points(self.cpu_history, apply_downsampling=True),
            "gpu": self.get_series_points(self.gpu_history, apply_downsampling=True),
            "ram": self.get_series_points(self.ram_history, apply_downsampling=True),
            "disk": self.get_series_points(self.disk_history, apply_downsampling=True),
    }

    def get_summary_payload(self):
        cpu_values = [v for _, v in self.filter_window(self.cpu_history)]
        gpu_values = [v for _, v in self.filter_window(self.gpu_history)]
        ram_values = [v for _, v in self.filter_window(self.ram_history)]
        disk_values = [v for _, v in self.filter_window(self.disk_history)]
        cpu_temp_values = [v for _, v in self.filter_window(self.cpu_temp_history)]

        latest_disk = disk_values[-1] if disk_values else None
        # compare earliest and latest disk values in the window to see if theres a significant change
        disk_change = None
        if len(disk_values) >= 2:
            disk_change = disk_values[-1] - disk_values[0] #

        score, status = self.get_health_status()
        alerts = self.count_alerts(self.latest_stats)

        peak_temp_text = self.get_cpu_temp_text(cpu_temp_values)

        trend_text = self.create_trend_summary(
            cpu_values,
            ram_values,
            disk_values,
            peak_temp_text,
            disk_change,
        )

        breakdown = self.create_component_breakdown()

        recommendations = self.create_recommendations(score)
        last_scan_time = self.get_last_scan_display_time()

        return {
            "status": status,
            "score": score,
            "avg_cpu": self.format_avg(cpu_values),
            "avg_gpu": self.format_avg(gpu_values),
            "avg_ram": self.format_avg(ram_values),
            "disk_text": self.format_disk(latest_disk, disk_change),
            "alerts": alerts,
            "trend_text": trend_text,
            "last_scan_time": last_scan_time,
            "peak_temp": peak_temp_text,
            "peak_cpu": self.format_peak(cpu_values, "%"),
            "peak_ram": self.format_peak(ram_values, "%"),
            "breakdown": breakdown,
            "recommendations": recommendations,
        }

    def get_last_scan_display_time(self):
        rec = get_last_scan()
        if not rec:
            return "Never"

        timestamp_value = rec[1]
        parsed = epoch_to_datetime(timestamp_value)
        if parsed is not None:
            return parsed.strftime("%d/%m/%Y %H:%M")

        if isinstance(timestamp_value, str) and timestamp_value.strip():
            return timestamp_value.strip()

        return "Never"

    def get_health_status(self):
        if not self.latest_stats:
            return 0, "Collecting data"
        recent_avg, _ = self.compute_health_score(self.latest_stats)

        if self.stable_health_score is None:
            self.stable_health_score = int(round(recent_avg))
        else:
            target = int(round(recent_avg))

            max_step = 2
            delta = target - self.stable_health_score
            if delta > max_step:
                delta = max_step
            elif delta < -max_step:
                delta = -max_step
            self.stable_health_score += delta

        return self.stable_health_score, self.status_from_score(self.stable_health_score)

    def status_from_score(self, score):
        if score >= 85:
            return "Excellent"
        if score >= 70:
            return "Good"
        if score >= 55:
            return "Fair"
        if score >= 40:
            return "Poor"
        return "Critical"

    def create_recommendations(self, score):
        stats = self.latest_stats
        recommendations = []

        if stats.get("disk") is not None and stats["disk"] >= 85:
            recommendations.append("Run cleanup soon: disk usage is high.")
        if stats.get("ram") is not None and stats["ram"] >= 85:
            recommendations.append("Close heavy apps to reduce memory usage.")
        peak_temp = safe_max(stats.get("cpu_temp"), stats.get("gpu_temp"))
        if peak_temp is not None and peak_temp >= 85:
            recommendations.append("Check cooling: sustained high temperatures detected.")
        if stats.get("cpu") is not None and stats["cpu"] >= 90:
            recommendations.append("CPU load is near upper limit, inspect background tasks.")
        if not recommendations:
            recommendations.append("System looks stable. Continue monitoring for spikes.")
        if score < 60:
            recommendations.insert(0, "Health score is low. Prioritize cleanup and health checks.")

        return recommendations

    def get_series_points(self, data, apply_downsampling=True):
        filtered = self.filter_window(data)
        if not filtered:
            return [], []
        points = filtered
        if apply_downsampling:
            points = self.downsize(filtered, self.max_points())
            points = self.smooth_points(points)
        xs = [ts.timestamp() for ts, _ in points]
        ys = [v for _, v in points]
        return xs, ys

    def filter_window(self, data):
        cutoff = datetime.now() - timedelta(minutes=self.time_window_minutes)
        return [(ts, val) for ts, val in data if ts >= cutoff]

    def max_points(self):
        return max_plot_points(self.time_window_minutes)

    def downsize(self, values, target_count):
        return downsample_series_points(values, target_count)

    def smooth_points(self, points):
        #smoothing for chart rendering only
        if len(points) < 4:
            return points

        if self.time_window_minutes <= 60:
            alpha = 0.45
        elif self.time_window_minutes <= 360:
            alpha = 0.35
        else:
            alpha = 0.25

        smoothed = [points[0]]
        prev = points[0][1]
        for ts, value in points[1:]:
            prev = (alpha * value) + ((1.0 - alpha) * prev)
            smoothed.append((ts, prev))
        return smoothed

    def compute_health_score(self, stats):
        if not stats:
            return 0, "Collecting data"

        score = 100.0
        cpu = stats.get("cpu")
        ram = stats.get("ram")
        disk = stats.get("disk")
        temp = safe_max(stats.get("cpu_temp"), stats.get("gpu_temp"))

        score -= self.penalty(cpu, start=70, span=30, max_penalty=25)
        score -= self.penalty(ram, start=75, span=25, max_penalty=20)
        score -= self.penalty(disk, start=80, span=20, max_penalty=30)
        score -= self.penalty(temp, start=75, span=20, max_penalty=25)

        score = max(0, min(100, int(round(score))))

        if score >= 85:
            status = "Excellent"
        elif score >= 70:
            status = "Good"
        elif score >= 55:
            status = "Fair"
        elif score >= 40:
            status = "Poor"
        else:
            status = "Critical"
        return score, status

    def penalty(self, value, start, span, max_penalty):
        if value is None or value <= start:
            return 0.0
        ratio = min(1.0, (value - start) / max(1.0, span))
        return ratio * max_penalty

    def count_alerts(self, stats):
        if not stats:
            return 0
        alerts = 0
        if stats.get("cpu") is not None and stats["cpu"] >= 90:
            alerts += 1
        if stats.get("ram") is not None and stats["ram"] >= 90:
            alerts += 1
        if stats.get("disk") is not None and stats["disk"] >= 90:
            alerts += 1
        max_temp = safe_max(stats.get("cpu_temp"), stats.get("gpu_temp"))
        if max_temp is not None and max_temp >= 90:
            alerts += 1
        return alerts

    def create_trend_summary(self, cpu, ram, disk, peak_temp_text, disk_change):
        cpu_avg = avg(cpu)
        ram_avg = avg(ram)
        disk_avg = avg(disk)

        if disk_change is None:
            disk_sentence = "Disk trend is collecting baseline data."
        elif disk_change > 0.3:
            disk_sentence = f"Disk usage increased by {disk_change:.1f}% in this window."
        elif disk_change < -0.3:
            disk_sentence = f"Disk usage decreased by {abs(disk_change):.1f}% in this window."
        else:
            disk_sentence = "Disk usage stayed mostly stable in this window."

        return (
            f"Average CPU: {self.readable_percent(cpu_avg)}\n"
            f"Average RAM: {self.readable_percent(ram_avg)}\n"
            f"Average Disk: {self.readable_percent(disk_avg)}\n"
            f"{disk_sentence}"
        )

    def get_cpu_temp_text(self, cpu_values):
        cpu_clean = [v for v in cpu_values if v is not None]
        cpu_peak = max(cpu_clean) if cpu_clean else None
        if cpu_peak is None:
            return "Unavailable"
        return f"{self.readable_temp(cpu_peak)}"

    def create_component_breakdown(self):
        stats = self.latest_stats
        return [
            self.component_status_cpu(stats),
            self.component_status_gpu(stats),
            self.component_status_ram(stats),
            self.component_status_disk(stats),
        ]

    def component_status_cpu(self, stats):
        usage = stats.get("cpu")
        temp = stats.get("cpu_temp")
        cpu_text = "CPU:"
        if usage is None and temp is None:
            return f"{cpu_text} No data available right now."
        if usage is not None and usage >= 90:
            return f"{cpu_text} Heavy usage at {usage:.1f}% - high load alert active."
        if temp is not None and temp >= 90:
            return f"{cpu_text} Thermal alert at {self.readable_temp(temp)} - cooling check recommended."
        if usage is not None and usage >= 75:
            return f"{cpu_text} Elevated usage at {usage:.1f}% but no critical alerts."
        return f"{cpu_text} Stable usage with no critical alerts."

    def component_status_gpu(self, stats):
        usage = stats.get("gpu")
        temp = stats.get("gpu_temp")
        gpu_text = "GPU:"

        if usage is None and temp is None:
            return f"{gpu_text} No data available right now."
        if usage is not None and usage >= 95:
            return f"{gpu_text} Critical usage at {usage:.1f}% - high load alert active."
        if temp is not None and temp >= 90:
            return f"{gpu_text} Thermal alert at {self.readable_temp(temp)} - cooling check recommended."
        if usage is not None and usage >= 80:
            return f"{gpu_text} Elevated usage at {usage:.1f}% with manageable temperatures."
        return f"{gpu_text} Stable usage with no critical alerts."

    def component_status_ram(self, stats):
        ram = stats.get("ram")
        ram_text = "RAM:"
        if ram is None:
            return f"{ram_text} No telemetry available right now."
        if ram >= 90:
            return f"{ram_text} Critically high usage at {ram:.1f}% - memory pressure alert active."
        if ram >= 80:
            return f"{ram_text} High usage at {ram:.1f}% - close heavy apps if responsiveness drops."
        return f"{ram_text} Stable usage with healthy memory headroom."

    def component_status_disk(self, stats):
        disk = stats.get("disk")
        disk_text = "Disk:"
        if disk is None:
            return f"{disk_text} No telemetry available right now."
        if disk >= 90:
            return f"{disk_text} Critically full at {disk:.1f}% - cleanup recommended immediately."
        if disk >= 80:
            return f"{disk_text} High usage at {disk:.1f}% - plan cleanup soon."
        return f"{disk_text} Stable capacity with no storage pressure alerts."

    def format_avg(self, values):
        return self.readable_percent(avg(values))

    def format_peak(self, values, suffix):
        if not values:
            return "Unavailable"
        return f"{max(values):.1f}{suffix}"

    def format_disk(self, latest_disk, delta):
        if latest_disk is None:
            return "Unavailable"
        if delta is None:
            return f"{latest_disk:.1f}%"
        direction = "up" if delta > 0 else "down" if delta < 0 else "flat"
        return f"{latest_disk:.1f}% ({direction} {abs(delta):.1f}%)"

    def readable_percent(self, value):
        if value is None:
            return "Unavailable"
        return f"{value:.1f}%"

    def readable_temp(self, value):
        return self.monitoring_service.format_temperature(value,degree_symbol=False)

