import json
import re
from datetime import datetime, timedelta
from html import escape

from PySide6.QtCore import QMarginsF
from PySide6.QtGui import QTextDocument
from PySide6.QtPrintSupport import QPrinter

from app.services.database_service import get_daily_averages, get_recent_stats, save_analysis_report_history
from app.services.settings_service import report_export_history_enabled
from app.services import ai_provider_service as ai
from app.services.utilities import avg, to_datetime
from app.services.telemetry_store import read_analysis_buckets, read_legacy_daily_points
from app.services.telemetry_statistics import METRICS, SAMPLE_SECONDS, merge_summaries, percentile
from app.services.process_resources import read_history as read_process_history

class AnalysisService:
    analysis_keys = ("cpu_usage", "gpu_usage", "ram_usage", "disk_usage", "cpu_temp", "gpu_temp")
    metric_labels = {"cpu_usage": "CPU load", "gpu_usage": "GPU load", "ram_usage": "Memory used",
                     "disk_usage": "Storage used", "cpu_temp": "CPU temperature", "gpu_temp": "GPU temperature"}

    CPU_TEMP_HIGH_C = METRICS["cpu_temp"][2]
    GPU_TEMP_HIGH_C = METRICS["gpu_temp"][2]
    RAM_USAGE_HIGH_PERCENT = 85
    DISK_GROWTH_HIGH_PERCENT = 2.5

    CPU_TEMP_HIGH_MESSAGE = "Average CPU temperature is high across selected range."
    GPU_TEMP_HIGH_MESSAGE = "Average GPU temperature is high across selected range."
    RAM_USAGE_HIGH_MESSAGE = "Average RAM usage remains high across selected range."
    DISK_GROWTH_HIGH_MESSAGE = "Disk usage is trending upward over time."

    def __init__(self, monitoring_service):
        self.monitoring_service = monitoring_service

    def temp_text(self, value):
        if value is None:
            return "Unavailable"
        return f"{value:.1f}{self.monitoring_service.get_temp_unit_label(degree_symbol=True)}"

    def to_celsius(self, value):
        if value is None:
            return None
        unit = self.monitoring_service.get_temperature_unit()
        if unit == "F":
            return (float(value) - 32.0) * 5.0 / 9.0
        return float(value)

    def range_key(self, range_text):
        text = range_text.strip().lower()
        if "hour" in text:
            return "24h" if "24" in text else "1h"
        if "7" in text:
            return "7d"
        if "30" in text:
            return "30d"
        if "6" in text and "month" in text:
            return "6m"
        if "year" in text or "12" in text:
            return "1y"
        return "7d"

    def metric_key(self, metric_text):
        text = metric_text.strip().lower()
        if "thermal" in text:
            return "thermals"
        if "usage" in text:
            return "usage"
        if "storage" in text:
            return "storage"
        return "all"

    def range_bounds(self, range_key, now=None):
        now = now or datetime.now()
        hour = now.replace(minute=0, second=0, microsecond=0)
        if range_key in ("1h", "24h"):
            start = hour - timedelta(hours=23 if range_key == "24h" else 0)
        else:
            days = {"7d": 7, "30d": 30, "6m": 183, "1y": 365}.get(range_key, 7)
            start = now.replace(hour=0, minute=0, second=0, microsecond=0) - timedelta(days=days - 1)
        return start, hour + timedelta(hours=1)

    def load_series(self, range_text, metric_text):
        range_key = self.range_key(range_text)
        points = self.range_points(range_key)
        display_points, x_axis_title = self.plot_points(points, range_key)
        summaries = [point["_summary"] for point in points if "_summary" in point]
        result = {"points": display_points, "keys": self.metric_list(self.metric_key(metric_text)),
                  "x_axis_title": x_axis_title, "range_key": range_key, "min_points": 1}
        now = datetime.now()
        start, end = self.range_bounds(range_key, now)
        statistics = merge_summaries(summaries)
        span = max(1, (now - start).total_seconds())
        observed = min(span, statistics["sample_count"] * SAMPLE_SECONDS)
        result.update(statistics=statistics, observed_seconds=observed,
                      coverage=observed / span, generated_at=now,
                      period_start=start, period_end=end,
                      data_revision=f"{statistics.get('last_ts', 0)}:{statistics['sample_count']}")
        result["enough_data"] = statistics["sample_count"] >= 100 and any(
            statistics["metrics"].get(key, {}).get("count", 0) >= 100 for key in result["keys"])
        result["legacy_days"] = sum(bool(point.get("legacy_average_only")) for point in points)
        result["weekly_comparison"] = self.load_weekly_comparison(now)
        result["process_resources"] = read_process_history(start, end)
        resources = result["process_resources"]
        result["data_revision"] += f":apps:{resources.get('last_ts', 0)}:{resources.get('samples', 0)}"
        weekly = result["weekly_comparison"]
        result["data_revision"] += f":week:{int(weekly['period_end'].timestamp())}:{weekly['statistics'].get('last_ts', 0)}:{weekly['statistics']['sample_count']}:{weekly['previous_statistics'].get('last_ts', 0)}:{weekly['previous_statistics']['sample_count']}"
        return result

    def load_weekly_comparison(self, now):
        # Compare two non-overlapping seven-day windows of complete hourly
        # buckets. Never compare a partial current hour with a complete one.
        end = now.replace(minute=0, second=0, microsecond=0)
        start, previous_start = end - timedelta(days=7), end - timedelta(days=14)
        buckets = read_analysis_buckets(previous_start, end)
        recent = merge_summaries(row["summary"] for row in buckets if start <= row["ts"] < end)
        previous = merge_summaries(row["summary"] for row in buckets if previous_start <= row["ts"] < start)
        span = max(1, end.timestamp() - start.timestamp())
        previous_span = max(1, start.timestamp() - previous_start.timestamp())
        observed = min(span, recent["sample_count"] * SAMPLE_SECONDS)
        previous_observed = min(previous_span, previous["sample_count"] * SAMPLE_SECONDS)
        return dict(period_start=start, period_end=end, previous_start=previous_start,
                    statistics=recent, previous_statistics=previous,
                    observed_seconds=observed, previous_observed_seconds=previous_observed,
                    coverage=observed / span, previous_coverage=previous_observed / previous_span)

    def format_metric(self, key, value):
        if value is None:
            return "No readings"
        if key.endswith("_temp"):
            return self.temp_text(self.monitoring_service.convert_temperature(value))
        return f"{value:.1f}%"

    def overview_metrics(self, series):
        metrics = series.get("statistics", {}).get("metrics", {})
        result = []
        for key in self.analysis_keys:
            item = metrics.get(key, {})
            count = item.get("count", 0)
            fraction = item.get("high_count", 0) / count if count else 0
            status, severity = "No readings", "info"
            if count:
                if count < 100:
                    status = "Building a picture"
                elif fraction >= .05:
                    status = "Often busy" if key in ("cpu_usage", "gpu_usage") else "Often high"
                    severity = "info" if key in ("cpu_usage", "gpu_usage") else "warning"
                elif item.get("high_count"):
                    status = "Brief high readings"
                else:
                    status = "Below the alert level"
            result.append(dict(key=key, label=self.metric_labels[key],
                               value=self.format_metric(key, item["sum"] / count if count else None),
                               detail=f"Peak {self.format_metric(key, item['max'])}" if count else "Sensor unavailable or no history",
                               status=status, severity=severity))
        return result

    def weekly_rows(self, series):
        weekly = series.get("weekly_comparison", {})
        current = weekly.get("statistics", {}).get("metrics", {})
        previous = weekly.get("previous_statistics", {}).get("metrics", {})
        rows = []
        for key in self.analysis_keys:
            recent, baseline = current.get(key, {}), previous.get(key, {})
            count, baseline_count = recent.get("count", 0), baseline.get("count", 0)
            average = recent["sum"] / count if count else None
            old_average = baseline["sum"] / baseline_count if baseline_count else None
            delta = None
            if not count:
                change = "No recent readings"
            elif not baseline_count:
                change = "No earlier readings"
            elif min(count, baseline_count) < 100:
                change = "More readings needed"
            else:
                delta = average - old_average
                shown_delta = delta * 9 / 5 if key.endswith("_temp") and self.monitoring_service.get_temperature_unit() == "F" else delta
                unit = self.monitoring_service.get_temp_unit_label() if key.endswith("_temp") else "points"
                if abs(delta) < 1:
                    direction = "about the same"
                elif key.endswith("_temp"):
                    direction = "warmer" if delta > 0 else "cooler"
                elif key in ("cpu_usage", "gpu_usage"):
                    direction = "busier" if delta > 0 else "less busy"
                else:
                    direction = "more used" if delta > 0 else "less used"
                change = f"{shown_delta:+.1f} {unit} · {direction}"
            rows.append(dict(key=key, label=self.metric_labels[key], current=average, previous=old_average, delta=delta,
                             current_count=count, previous_count=baseline_count,
                             current_text=self.format_metric(key, average), previous_text=self.format_metric(key, old_average),
                             change_text=change))
        return rows

    def weekly_summary(self, series):
        weekly = series.get("weekly_comparison", {})
        if not weekly:
            return "Collecting weekly history. Two weeks of monitoring will give a fuller comparison."
        current, previous = weekly.get("observed_seconds", 0) / 3600, weekly.get("previous_observed_seconds", 0) / 3600
        end, start, previous_start = weekly["period_end"], weekly["period_start"], weekly["previous_start"]
        quality = "Limited monitoring — compare cautiously." if min(weekly.get("coverage", 0), weekly.get("previous_coverage", 0)) < .1 else "Workloads and monitoring times may differ."
        return (f"{start:%d %b}–{end:%d %b %H:%M}: {current:.1f} hours monitored · "
                f"{previous_start:%d %b}–{start:%d %b %H:%M}: {previous:.1f} hours monitored. {quality}")

    def min_points(self, range_key):
        required = {
            "7d": 3,    
            "30d": 7,  # at least one week for 30 day view
            "6m": 4,  # approximately one month of weekly buckets
            "1y": 3,
        }
        return required.get(range_key, 2)

    def findings(self, series):
        """Explain measured signals without claiming unobserved causes."""
        statistics = series.get("statistics", {})
        metrics = statistics.get("metrics", {})
        focus = set(series.get("keys", self.analysis_keys))
        findings = []
        confidence = "Good observed coverage" if series.get("coverage", 0) >= 0.25 else "Limited coverage"

        def add(title, evidence, action, severity="warning", quality=None):
            findings.append(dict(title=title, evidence=evidence, action=action, severity=severity,
                                 confidence=quality or confidence))

        if not statistics.get("sample_count"):
            add("Collecting data", "Only historical daily averages are available; sample counts and peaks were not recorded." if series.get("legacy_days") else "No observations are available for this period.",
                "Enable monitoring and return after several minutes.", "info", "Insufficient data")
            return findings
        missing = [key.replace("_", " ") for key in focus if not metrics.get(key, {}).get("count")]
        if missing:
            add("Unavailable sensors", ", ".join(sorted(missing)),
                "These measurements are excluded; check hardware sensor support.", "info", "Unavailable")
        if series.get("coverage", 0) < 0.1:
            add("Partial observation", f"Approximately {series.get('observed_seconds', 0) / 3600:.1f} hours observed; "
                f"{series.get('coverage', 0):.1%} of the selected period.",
                "Keep monitoring during representative workloads. Offline time is unknown.", "info", "Limited coverage")

        for key in ("cpu_temp", "gpu_temp", "ram_usage", "disk_usage", "cpu_usage", "gpu_usage"):
            item = metrics.get(key, {})
            if key not in focus or not item.get("count"):
                continue
            count, high = item["count"], item["high_count"]
            if not high:
                continue
            warning, critical = METRICS[key][2:]
            fraction = high / count
            temp = key.endswith("_temp")
            threshold_text = self.temp_text(self.monitoring_service.convert_temperature(warning)) if temp else f"{warning}%"
            peak_text = self.temp_text(self.monitoring_service.convert_temperature(item["max"])) if temp else f"{item['max']:.1f}%"
            title, action = {
                "cpu_temp": ("CPU temperature excursions", "If this happens often, check airflow and fan speeds. Hot readings alone do not confirm a performance slowdown."),
                "gpu_temp": ("GPU temperature excursions", "Check GPU cooling during demanding tasks. Temperature alone does not confirm a performance slowdown."),
                "ram_usage": ("Memory pressure signal", "If the computer feels slow, check memory-heavy apps and available memory in Task Manager. Close unused apps before adding more work."),
                "disk_usage": ("Storage capacity pressure", "Review large files or use Cleanup to choose what to remove. This measures space used, not disk speed."),
                "cpu_usage": ("CPU frequently busy", "Check Task Manager during slowdowns to see which apps use the CPU. High usage can be expected during demanding tasks."),
                "gpu_usage": ("GPU frequently busy", "Compare with what you were doing. Games and other demanding graphics tasks can use most of the GPU without indicating a fault."),
            }[key]
            severity = "warning" if fraction >= 0.05 else "info"
            if key not in ("cpu_usage", "gpu_usage") and fraction >= 0.1 and item["max"] >= critical:
                severity = "critical"
            add(title, f"{fraction:.1%} of valid readings at or above {threshold_text}; "
                f"approximately {high * SAMPLE_SECONDS / 60:.1f} sampled minutes; observed peak {peak_text}.", action, severity)

        if "gpu_usage" in focus:
            vram = metrics.get("gpu_memory_usage", {})
            if vram.get("count") and vram["high_count"] / vram["count"] >= 0.05:
                add("VRAM pressure signal", f"VRAM reached {vram['max']:.1f}% utilisation.",
                    "Review texture settings or GPU-heavy applications for the affected workload.")
        if "ram_usage" in focus:
            available = metrics.get("ram_available_bytes", {})
            if available.get("count"):
                add("Available memory", f"Lowest observed available memory: {available['min'] / 1024**3:.2f} GiB.",
                    "Compare low availability with memory usage during slowdowns.", "info")

        disk = metrics.get("disk_usage", {})
        if "disk_usage" in focus and disk.get("count", 0) >= 2:
            change = disk["last"] - disk["first"]
            days = max(1 / 24, (disk["last_ts"] - disk["first_ts"]) / 86400)
            if change >= 2.5:
                add("Storage growth", f"Used capacity increased {change:.1f} percentage points over {days:.1f} observed calendar days.",
                    "Review storage growth and cleanup history. A capacity forecast needs a longer consistent trend.")
            free = metrics.get("disk_free_bytes", {})
            if free.get("count"):
                add("Free storage", f"Last observed free space: {free['last'] / 1024**3:.1f} GiB.",
                    "Use the cleanup page to inspect reclaimable files.", "info")

        if not any(f["severity"] in ("warning", "critical") for f in findings):
            if any(metrics.get(key, {}).get("count", 0) >= 100 for key in focus):
                add("No sustained concern established", "No frequent threshold exceedance was found in the available readings.",
                    "Continue monitoring; unavailable sensors and unobserved time cannot be assessed.", "info")
            else:
                add("More readings needed", "There are too few readings for the selected measurements to establish a pattern.",
                    "Keep monitoring during typical use and check back after several minutes.", "info", "Insufficient data")
        priority = {"critical": 0, "warning": 1, "info": 2}
        app_links = {"CPU temperature excursions": ("cpu", "hot_samples", "hot CPU"),
                     "CPU frequently busy": ("cpu", "busy_samples", "high CPU"),
                     "Memory pressure signal": ("memory", "busy_samples", "high memory")}
        apps = series.get("process_resources", {}).get("by_metric", {})
        for finding in findings:
            if finding["title"] not in app_links:
                continue
            metric, field, label = app_links[finding["title"]]
            matching = [row for row in apps.get(metric, []) if row.get(field, 0)]
            if matching:
                app = max(matching, key=lambda row: row[field])
                finding["evidence"] += (f" {app['name']} appeared among the top five {metric} consumers near {label} readings "
                                        f"in {app[field]} app snapshots. This is a time association, not a confirmed cause.")
        return sorted(findings, key=lambda f: priority[f["severity"]])

    def measurement_rows(self, series):
        rows = []
        metrics = series.get("statistics", {}).get("metrics", {})
        for key in series.get("keys", self.analysis_keys):
            item = metrics.get(key, {})
            if not item.get("count"):
                rows.append((self.metric_labels[key], "Unavailable", "—", "—", "0"))
                continue
            def formatted(value):
                if value is None:
                    return "—"
                return self.temp_text(self.monitoring_service.convert_temperature(value)) if key.endswith("_temp") else f"{value:.1f}%"
            p95 = percentile(item)
            rows.append((self.metric_labels[key], formatted(item["sum"] / item["count"]),
                         "≈ " + formatted(p95) if p95 is not None else "Unavailable",
                         formatted(item["max"]), f"{item['count']:,}"))
        return rows

    def summary_labels(self, series):
        stats = self.series_info(series)

        cpu_temp_text = "--" if stats["cpu_temp_avg"] is None else self.temp_text(stats["cpu_temp_avg"])
        gpu_temp_text = "--" if stats["gpu_temp_avg"] is None else self.temp_text(stats["gpu_temp_avg"])
        ram_text = "--" if stats["ram_avg"] is None else f"{stats['ram_avg']:.1f}%"
        if stats["disk_change"] is None:
            disk_text = "collecting baseline"
        elif stats["disk_change"] > 0.3:
            disk_text = f"up {stats['disk_change']:.1f}%"
        elif stats["disk_change"] < -0.3:
            disk_text = f"down {abs(stats['disk_change']):.1f}%"
        else:
            disk_text = "stable"

        return {
            "cpu": f"Average CPU Temperature: {cpu_temp_text} | Average GPU Temperature: {gpu_temp_text}",
            "ram": f"Average RAM Usage: {ram_text}",
            "disk": f"Disk usage change: {disk_text.replace('%', ' percentage points')}",
        }

    def analysis_rules(self, series):
        if "statistics" in series:
            return [f"{finding['title']}: {finding['evidence']}" for finding in self.findings(series)]
        stats = self.series_info(series)
        rules = []

        if stats["cpu_temp_avg"] is not None and stats["cpu_temp_avg"] >= self.monitoring_service.convert_temperature(self.CPU_TEMP_HIGH_C):
            rules.append(self.CPU_TEMP_HIGH_MESSAGE)
        if stats["gpu_temp_avg"] is not None and stats["gpu_temp_avg"] >= self.monitoring_service.convert_temperature(self.GPU_TEMP_HIGH_C):
            rules.append(self.GPU_TEMP_HIGH_MESSAGE)
        if stats["ram_avg"] is not None and stats["ram_avg"] >= self.RAM_USAGE_HIGH_PERCENT:
            rules.append(self.RAM_USAGE_HIGH_MESSAGE)
        if stats["disk_change"] is not None and stats["disk_change"] >= self.DISK_GROWTH_HIGH_PERCENT:
            rules.append(self.DISK_GROWTH_HIGH_MESSAGE)
        if not rules:
            rules.append("No persistent bottleneck signals detected for this range.")

        return rules

    def recommendation_rows(self, series):
        if "statistics" in series:
            return [(f["title"], f["severity"].title(), f["evidence"], f["confidence"], f["action"])
                    for f in self.findings(series)]
        stats = self.series_info(series)
        points = series.get("points", [])

        rows = []

        # check for thermal anomalies (high temp but low usage)
        if points:
            cpu_high_temp_low_usage_count = 0
            cpu_warm_temp_low_usage_count = 0
            gpu_high_temp_low_usage_count = 0
            gpu_warm_temp_low_usage_count = 0
            cpu_temp_advisory_threshold = self.monitoring_service.convert_temperature(60)
            cpu_temp_threshold = self.monitoring_service.convert_temperature(70)
            gpu_temp_advisory_threshold = self.monitoring_service.convert_temperature(55)
            gpu_temp_threshold = self.monitoring_service.convert_temperature(65)

            for point in points:
                cpu_usage = point.get("cpu_usage")
                cpu_temp = point.get("cpu_temp")
                gpu_usage = point.get("gpu_usage")
                gpu_temp = point.get("gpu_temp")

                if (cpu_usage is not None and cpu_temp is not None and
                    cpu_usage < 20 and cpu_temp >= cpu_temp_advisory_threshold):
                    cpu_warm_temp_low_usage_count += 1

                if (cpu_usage is not None and cpu_temp is not None and
                    cpu_usage < 30 and cpu_temp > cpu_temp_threshold):
                    cpu_high_temp_low_usage_count += 1

                if (gpu_usage is not None and gpu_temp is not None and
                    gpu_usage < 20 and gpu_temp >= gpu_temp_advisory_threshold):
                    gpu_warm_temp_low_usage_count += 1

                if (gpu_usage is not None and gpu_temp is not None and
                    gpu_usage < 20 and gpu_temp > gpu_temp_threshold):
                    gpu_high_temp_low_usage_count += 1

            total_points = len(points)
            cpu_advisory_percent = (cpu_warm_temp_low_usage_count / total_points) * 100 if total_points > 0 else 0
            cpu_anomaly_percent = (cpu_high_temp_low_usage_count / total_points) * 100 if total_points > 0 else 0
            gpu_advisory_percent = (gpu_warm_temp_low_usage_count / total_points) * 100 if total_points > 0 else 0
            gpu_anomaly_percent = (gpu_high_temp_low_usage_count / total_points) * 100 if total_points > 0 else 0

            if cpu_advisory_percent >= 25 and cpu_anomaly_percent < 25:
                rows.append(
                    (
                        "CPU Thermal Advisory",
                        "Warmer than expected",
                        f"Light load, elevated temperature in {cpu_advisory_percent:.0f}% of readings",
                        "Possible cooling inefficiency",
                        "Monitor airflow and fan behavior, investigate if it persists.",
                    )
                )

            if gpu_advisory_percent >= 25 and gpu_anomaly_percent < 25:
                rows.append(
                    (
                        "GPU Thermal Advisory",
                        "Warmer than expected",
                        f"Light load, elevated temperature in {gpu_advisory_percent:.0f}% of readings",
                        "Possible cooling inefficiency",
                        "Monitor case airflow and GPU fan behavior, investigate if it persists.",
                    )
                )

            if cpu_anomaly_percent >= 25:
                rows.append(
                    (
                        "CPU Thermal Anomaly",
                        "Unusual pattern",
                        f"Low usage, high temperature in {cpu_anomaly_percent:.0f}% of readings",
                        "Possible thermal or sensor issue",
                        "Verify cooling system function; check for sensor calibration issues.",
                    )
                )

            if gpu_anomaly_percent >= 25:
                rows.append(
                    (
                        "GPU Thermal Anomaly",
                        "Unusual pattern",
                        f"Low usage, high temperature in {gpu_anomaly_percent:.0f}% of readings",
                        "Possible thermal or sensor issue",
                        "Verify cooling system function; check for sensor calibration issues.",
                    )
                )

        if stats["cpu_temp_avg"] is not None and stats["cpu_temp_avg"] >= self.monitoring_service.convert_temperature(self.CPU_TEMP_HIGH_C):
            rows.append(
                (
                    "CPU Temperature",
                    "High average",
                    f"Avg {self.temp_text(stats['cpu_temp_avg'])}",
                    "Thermal throttling risk",
                    "Check airflow, fan curves, and dust buildup.",
                )
            )

        if stats["gpu_temp_avg"] is not None and stats["gpu_temp_avg"] >= self.monitoring_service.convert_temperature(self.GPU_TEMP_HIGH_C):
            rows.append(
                (
                    "GPU Temperature",
                    "High average",
                    f"Avg {self.temp_text(stats['gpu_temp_avg'])}",
                    "Thermal throttling risk",
                    "Check case airflow and GPU fan profile.",
                )
            )

        if stats["ram_avg"] is not None and stats["ram_avg"] >= self.RAM_USAGE_HIGH_PERCENT:
            rows.append(
                (
                    "RAM Usage",
                    "Sustained high usage",
                    f"Avg {stats['ram_avg']:.1f}%",
                    "Reduced responsiveness",
                    "Close heavy background apps or add memory.",
                )
            )

        if stats["disk_change"] is not None and stats["disk_change"] >= self.DISK_GROWTH_HIGH_PERCENT:
            rows.append(
                (
                    "Disk",
                    "Capacity rising",
                    f"+{stats['disk_change']:.1f}% in range",
                    "Low free space risk",
                    "Run cleanup and monitor large temporary files.",
                )
            )

        if not rows:
            rows.append(
                (
                    "System",
                    "Stable",
                    "No persistent negative trend",
                    "Low",
                    "Continue routine monitoring.",
                )
            )

        return rows

    def range_points(self, range_key):
        start, end = self.range_bounds(range_key)
        points = []
        for bucket in read_analysis_buckets(start, end, bucket_seconds=60 if range_key == "1h" else 900 if range_key == "24h" else 3600):
            summary = bucket["summary"]
            point = {"ts": bucket["ts"], "_summary": summary}
            for key in self.analysis_keys:
                item = summary.get("metrics", {}).get(key, {})
                value = item["sum"] / item["count"] if item.get("count") else None
                point[key] = self.monitoring_service.convert_temperature(value) if key.endswith("_temp") else value
            points.append(point)
        if range_key not in ("1h", "24h"):
            represented = {point["ts"].date() for point in points}
            for legacy in read_legacy_daily_points(start, end):
                if legacy["ts"].date() not in represented:
                    for key in ("cpu_temp", "gpu_temp"):
                        legacy[key] = self.monitoring_service.convert_temperature(legacy[key]) if legacy[key] is not None else None
                    points.append(legacy)
        return sorted(points, key=lambda point: point["ts"])

    def plot_points(self, points, range_key):
        range_config = {
            "1h": ("minute", "%H:%M", "Time"),
            "24h": ("quarter_hour", "%d %b %H:%M", "Time"),
            "7d": ("day", "%a", "Day"),
            "30d": ("day", "%d %b", "Date"),
            "6m": ("month", "%b %Y", "Month"),
            "1y": ("month", "%b %Y", "Month"),
        }
        period, label_format, axis_title = range_config.get(range_key, ("day", "%a", "Day"))
        aggregated = self.aggregate(points, period, label_format)
        if range_key == "6m":
            aggregated = aggregated[-12:]
        if range_key == "1y":
            aggregated = aggregated[-24:]
        return aggregated, axis_title

    def aggregate(self, points, period, label_format):
        daily = {}
        for row in points:
            ts = row.get("ts")
            if ts is None:
                continue
            period_key, bucket_ts = self.period_slot(ts, period)
            bucket = daily.setdefault(
                period_key,
                {
                    "ts": bucket_ts,
                    "cpu_usage": [],
                    "gpu_usage": [],
                    "ram_usage": [],
                    "disk_usage": [],
                    "cpu_temp": [],
                    "gpu_temp": [],
                    "_summaries": [],
                },
            )
            if "_summary" in row:
                bucket["_summaries"].append(row["_summary"])
            for key in self.analysis_keys:
                value = row.get(key)
                if value is not None:
                    bucket[key].append(float(value))

        result = []
        for period_key in sorted(daily.keys()):
            bucket = daily[period_key]
            result.append(
                {
                    "ts": bucket["ts"],
                    "period_key": period_key,
                    "x_label": bucket["ts"].strftime(label_format),
                    "cpu_usage": avg(bucket["cpu_usage"]),
                    "gpu_usage": avg(bucket["gpu_usage"]),
                    "ram_usage": avg(bucket["ram_usage"]),
                    "disk_usage": avg(bucket["disk_usage"]),
                    "cpu_temp": avg(bucket["cpu_temp"]),
                    "gpu_temp": avg(bucket["gpu_temp"]),
                }
            )
            if bucket["_summaries"]:
                merged = merge_summaries(bucket["_summaries"])
                for key in self.analysis_keys:
                    item = merged["metrics"].get(key, {})
                    value = item["sum"] / item["count"] if item.get("count") else None
                    result[-1][key] = self.monitoring_service.convert_temperature(value) if key.endswith("_temp") else value
        return result

    def period_slot(self, ts, period):
        if period in ("minute", "quarter_hour"):
            step = 15 if period == "quarter_hour" else 1
            slot = ts.replace(minute=ts.minute // step * step, second=0, microsecond=0)
            return slot, slot
        if period == "hour":
            hour = ts.replace(minute=0, second=0, microsecond=0)
            return hour, hour
        if period == "month":
            return (ts.year, ts.month), datetime(ts.year, ts.month, 1)
        if period == "week":
            week_start = (ts - timedelta(days=ts.weekday())).date()
            return week_start, datetime(week_start.year, week_start.month, week_start.day)
        day = ts.date()
        return day, datetime(day.year, day.month, day.day)

    def axis_ticks(self, points, max_labels=12):
        if not points:
            return []
        if len(points) <= max_labels:
            indexes = list(range(len(points)))
        else:
            step = max(1, len(points) // (max_labels - 1))
            indexes = list(range(0, len(points), step))
            if indexes[-1] != len(points) - 1: # ensure last point is included
                indexes.append(len(points) - 1)
        return [(idx, points[idx]["x_label"]) for idx in indexes]

    def vals(self, series, key):
        points = series.get("points", [])
        return [float(row[key]) for row in points if row.get(key) is not None]

    def metric_list(self, metric_key):
        metric_map = {
            "thermals": ["cpu_temp", "gpu_temp"],
            "usage": ["cpu_usage", "gpu_usage", "ram_usage"],
            "storage": ["disk_usage"],
            "all": ["cpu_temp", "gpu_temp", "cpu_usage", "gpu_usage", "ram_usage", "disk_usage"],
        }
        return metric_map.get(metric_key, metric_map["all"])

    def series_info(self, series):
        if "statistics" in series:
            metrics = series["statistics"].get("metrics", {})
            def value(key, field):
                item = metrics.get(key, {})
                result = (item["sum"] / item["count"] if item.get("count") else None) if field == "avg" else item.get(field)
                return self.monitoring_service.convert_temperature(result) if key.endswith("_temp") else result
            disk = metrics.get("disk_usage", {})
            return {"cpu_temp_avg": value("cpu_temp", "avg"), "gpu_temp_avg": value("gpu_temp", "avg"),
                    "cpu_temp_peak": value("cpu_temp", "max"), "cpu_temp_min": value("cpu_temp", "min"),
                    "gpu_temp_peak": value("gpu_temp", "max"), "gpu_temp_min": value("gpu_temp", "min"),
                    "cpu_usage_peak": value("cpu_usage", "max"), "gpu_usage_peak": value("gpu_usage", "max"),
                    "ram_avg": value("ram_usage", "avg"), "ram_peak": value("ram_usage", "max"),
                    "disk_peak": value("disk_usage", "max"), "disk_min": value("disk_usage", "min"),
                    "disk_change": disk["last"] - disk["first"] if disk.get("count", 0) >= 2 else None}
        cpu_temp_vals = self.vals(series, "cpu_temp")
        gpu_temp_vals = self.vals(series, "gpu_temp")
        cpu_usage_vals = self.vals(series, "cpu_usage")
        gpu_usage_vals = self.vals(series, "gpu_usage")
        ram_vals = self.vals(series, "ram_usage")
        disk_vals = self.vals(series, "disk_usage")

        disk_change = None
        if len(disk_vals) >= 2:
            disk_change = disk_vals[-1] - disk_vals[0]

        # get peaks and mins
        stats = {
            "cpu_temp_avg": avg(cpu_temp_vals),
            "gpu_temp_avg": avg(gpu_temp_vals),
            "cpu_temp_peak": max(cpu_temp_vals) if cpu_temp_vals else None,
            "cpu_temp_min": min(cpu_temp_vals) if cpu_temp_vals else None,
            "gpu_temp_peak": max(gpu_temp_vals) if gpu_temp_vals else None,
            "gpu_temp_min": min(gpu_temp_vals) if gpu_temp_vals else None,
            "cpu_usage_peak": max(cpu_usage_vals) if cpu_usage_vals else None,
            "gpu_usage_peak": max(gpu_usage_vals) if gpu_usage_vals else None,
            "ram_avg": avg(ram_vals),
            "ram_peak": max(ram_vals) if ram_vals else None,
            "disk_peak": max(disk_vals) if disk_vals else None,
            "disk_min": min(disk_vals) if disk_vals else None,
            "disk_change": disk_change,
        }
        return stats

    def ai_payload(self, series, range_text, metric_text):
        stats = self.series_info(series)
        points = series.get("points", [])
        points_celsius = []
        for row in points:
            points_celsius.append(
                {
                    **row,
                    "cpu_temp": self.to_celsius(row.get("cpu_temp")),
                    "gpu_temp": self.to_celsius(row.get("gpu_temp")),
                }
            )

        latest = points_celsius[-1] if points_celsius else {}
        first = points_celsius[0] if points_celsius else {}
        if "statistics" in series:
            latest = {key: item.get("last") for key, item in series["statistics"]["metrics"].items()}
            first = {key: item.get("first") for key, item in series["statistics"]["metrics"].items()}

        deltas = {}
        for key in ("cpu_usage", "gpu_usage", "ram_usage", "disk_usage", "cpu_temp", "gpu_temp"):
            latest_value = latest.get(key)
            first_value = first.get(key)
            if latest_value is not None and first_value is not None:
                deltas[key] = latest_value - first_value

        recommendations = []
        for area, signal, evidence, impact, recommendation in self.recommendation_rows(series):
            recommendations.append(
                {
                    "area": area,
                    "signal": signal,
                    "evidence": evidence,
                    "impact": impact,
                    "recommendation": recommendation,
                }
            )

        return {
            "generated_at": datetime.now().isoformat(timespec="seconds"),
            "selected_range": range_text,
            "metric_focus": metric_text,
            "range_key": series.get("range_key", self.range_key(range_text)),
            "range_days": {
                "1h": 1 / 24,
                "24h": 1,
                "7d": 7,
                "30d": 30,
                "6m": 183,
                "1y": 365,
            }.get(series.get("range_key", self.range_key(range_text)), 7),
            "temperature_unit": "C",
            "sample_count": series.get("statistics", {}).get("sample_count", len(points)),
            "coverage_fraction": series.get("coverage"),
            "observed_hours_estimate": series.get("observed_seconds", 0) / 3600,
            "data_revision": series.get("data_revision"),
            "observation_note": "Durations are sampling estimates; gaps are unobserved. No process or confirmed throttling data is available.",
            "latest_snapshot": {
                "cpu_usage": latest.get("cpu_usage"),
                "gpu_usage": latest.get("gpu_usage"),
                "ram_usage": latest.get("ram_usage"),
                "disk_usage": latest.get("disk_usage"),
                "cpu_temp": latest.get("cpu_temp"),
                "gpu_temp": latest.get("gpu_temp"),
            },
            "first_snapshot": {
                "cpu_usage": first.get("cpu_usage"),
                "gpu_usage": first.get("gpu_usage"),
                "ram_usage": first.get("ram_usage"),
                "disk_usage": first.get("disk_usage"),
                "cpu_temp": first.get("cpu_temp"),
                "gpu_temp": first.get("gpu_temp"),
            },
            "trend_deltas": deltas,
            "averages": {
                "cpu_temp": self.to_celsius(stats.get("cpu_temp_avg")),
                "ram_usage": stats.get("ram_avg"),
                "disk_change": stats.get("disk_change"),
            },
            "peaks": {
                "cpu_temp": self.to_celsius(stats.get("cpu_temp_peak")),
                "cpu_temp_min": self.to_celsius(stats.get("cpu_temp_min")),
                "gpu_temp": self.to_celsius(stats.get("gpu_temp_peak")),
                "gpu_temp_min": self.to_celsius(stats.get("gpu_temp_min")),
                "cpu_usage": stats.get("cpu_usage_peak"),
                "gpu_usage": stats.get("gpu_usage_peak"),
                "ram_usage": stats.get("ram_peak"),
                "disk_usage": stats.get("disk_peak"),
                "disk_min": stats.get("disk_min"),
            },
            "trend_alerts": self.analysis_rules(series),
            "recommendation_rows": recommendations,
            "weekly_comparison": self.weekly_payload(series),
            "process_resources": series.get("process_resources", {}),
        }

    def weekly_payload(self, series):
        weekly = series.get("weekly_comparison", {})
        if not weekly:
            return {}
        return {"period_start": weekly["period_start"].isoformat(), "period_end": weekly["period_end"].isoformat(),
                "previous_start": weekly["previous_start"].isoformat(),
                "coverage": weekly["coverage"], "previous_coverage": weekly["previous_coverage"],
                "note": "Observed averages for two consecutive seven-day windows. Deltas use Celsius or percentage points; missing/insufficient observations have no delta. Workloads may differ.",
                "metrics": [{key: row[key] for key in ("key", "current", "previous", "delta", "current_count", "previous_count")}
                            for row in self.weekly_rows(series)]}

    def ai_export_text(self, ai_text):
        if isinstance(ai_text, str):
            return ai_text
        return "Unable to format AI data"

    def build_report_html(
        self,
        generated_at,
        range_text,
        metric_text,
        trend_alerts,
        recommendations,
        ai_text,
        summary_cpu,
        summary_ram,
        summary_disk,
        measurements=None,
        weekly_comparison=None,
        process_resources=None,
    ):
        trend_items = "".join(f"<li>{escape(item)}</li>" for item in trend_alerts)
        recommendation_rows = "".join(
            f"<tr><td>{escape(row[0])}</td><td>{escape(row[1])}</td><td>{escape(row[2])}</td><td>{escape(row[3])}</td><td>{escape(row[4])}</td></tr>"
            for row in recommendations
        )

        measurements_html = ""
        if measurements:
            values = "".join("<tr>" + "".join(f"<td>{escape(str(value))}</td>" for value in row) + "</tr>" for row in measurements)
            measurements_html = ("<section><h2>Observed measurements</h2><p>Percentiles use 1 degree Celsius or one-percentage-point histogram bins. "
                                 "Time estimates use nominal 3-second samples. Unobserved time and unknown historical peaks are excluded.</p>"
                                 "<table><tr><th>Metric</th><th>Average</th><th>Approx. 95th percentile</th><th>Peak</th><th>Valid readings</th></tr>" + values + "</table></section>")

        ai_section = ""
        if ai_text:
            ai_section = (
                "<section><h2>AI Analysis</h2>"
                f"<div class='ai-block'>{escape(ai_text).replace(chr(10), '<br>')}</div>"
                "</section>"
            )

        weekly_html = ""
        if weekly_comparison:
            values = "".join("<tr>" + "".join(f"<td>{escape(str(value))}</td>" for value in row) + "</tr>" for row in weekly_comparison["rows"])
            weekly_html = ("<section><h2>What changed since last week?</h2><p>Observed averages for the last seven completed days compared with the seven days before. "
                           "Usage changes are percentage points; temperature changes are degrees. Workloads and monitoring times may differ.</p>"
                           f"<p>{escape(weekly_comparison['summary'])}</p><table><tr><th>Reading</th><th>Last 7 days</th><th>Week before</th><th>Change</th></tr>" + values + "</table></section>")
        resources_html = ""
        if process_resources and process_resources.get("samples"):
            from app.services.process_resources import format_value
            resource_rows = []
            for metric, rows in process_resources.get("by_metric", {}).items():
                for row in rows:
                    resource_rows.append("<tr>" + "".join(f"<td>{escape(str(value))}</td>" for value in
                        (metric.upper(), row["name"], format_value(metric, row["average"]), format_value(metric, row["peak"]), row["samples"], row["busy_samples"])) + "</tr>")
            resources_html = ("<section><h2>Apps observed in this period</h2><p>Top-five app appearances sampled about every 15 seconds. "
                "Averages and peaks cover only times an app was listed, not the whole period. A match near high system usage does not prove a cause. "
                "Memory working sets may share pages; process I/O can include non-disk activity. App history is retained for up to 30 days.</p>"
                "<table><tr><th>Resource</th><th>App</th><th>Average while listed</th><th>Peak</th><th>Appearances</th><th>Near high system readings</th></tr>" + "".join(resource_rows) + "</table></section>")
        return f"""
        <html>
        <head>
            <meta charset='utf-8'>
            <style>
                body {{ font-family: Segoe UI, Arial, sans-serif; color: #1d2430; font-size: 11pt; line-height: 1.45; }}
                h1 {{ font-size: 22pt; margin-bottom: 6px; color: #12243a; }}
                h2 {{ font-size: 13pt; margin: 22px 0 8px; color: #163557; border-bottom: 1px solid #dbe6f2; padding-bottom: 4px; }}
                .meta {{ color: #4f5f73; margin: 2px 0; }}
                .chip {{ display: inline-block; background: #edf3fa; color: #21446a; padding: 3px 8px; margin-right: 8px; border-radius: 12px; font-size: 10pt; }}
                .summary-card {{ background: #f7f9fc; border: 1px solid #d8e2ef; border-radius: 8px; padding: 10px 12px; margin: 8px 0; }}
                ul {{ margin-top: 6px; padding-left: 20px; }}
                li {{ margin-bottom: 6px; }}
                table {{ width: 100%; border-collapse: collapse; margin-top: 8px; }}
                th, td {{ border: 1px solid #d8e2ef; padding: 7px 8px; vertical-align: top; }}
                th {{ background: #eef4fb; color: #18395d; text-align: left; }}
                .ai-block {{ background: #fcfdff; border: 1px solid #d8e2ef; border-radius: 8px; padding: 12px; white-space: normal; }}
            </style>
        </head>
        <body>
            <h1>SeeSyst Analysis Report</h1>
            <p class='meta'>Generated: {escape(generated_at.strftime('%Y-%m-%d %H:%M:%S'))}</p>
            <p><span class='chip'>Range: {escape(range_text)}</span> <span class='chip'>Focus: {escape(metric_text)}</span></p>

            <section>
                <h2>Summary</h2>
                <div class='summary-card'>{escape(summary_cpu)}</div>
                <div class='summary-card'>{escape(summary_ram)}</div>
                <div class='summary-card'>{escape(summary_disk)}</div>
            </section>

            <section>
                <h2>Trend Alerts</h2>
                <ul>{trend_items}</ul>
            </section>

            <section>
                <h2>Recommendations</h2>
                <table>
                    <thead>
                        <tr>
                            <th>Component</th>
                            <th>Signal</th>
                            <th>Evidence</th>
                            <th>Impact</th>
                            <th>Action</th>
                        </tr>
                    </thead>
                    <tbody>{recommendation_rows}</tbody>
                </table>
            </section>

            {measurements_html}
            {weekly_html}
            {resources_html}
            {ai_section}
        </body>
        </html>
        """

    def write_pdf_report(self, path, html):
        document = QTextDocument()
        document.setHtml(html)

        printer = QPrinter(QPrinter.PrinterMode.HighResolution)
        printer.setOutputFormat(QPrinter.OutputFormat.PdfFormat)
        printer.setOutputFileName(path)
        try:
            printer.setPageMargins(12, 12, 12, 12, QPrinter.Unit.Millimeter)
        except TypeError:
            printer.setPageMargins(QMarginsF(12, 12, 12, 12))
        document.print_(printer)

    def export_pdf_report(
        self,
        path,
        generated_at,
        range_text,
        metric_text,
        trend_alerts,
        recommendations,
        ai_text,
        summary_cpu,
        summary_ram,
        summary_disk,
        ai_included,
        measurements=None,
        weekly_comparison=None,
        process_resources=None,
    ):
        html = self.build_report_html(
            generated_at=generated_at,
            range_text=range_text,
            metric_text=metric_text,
            trend_alerts=trend_alerts,
            recommendations=recommendations,
            ai_text=ai_text,
            summary_cpu=summary_cpu,
            summary_ram=summary_ram,
            summary_disk=summary_disk,
            measurements=measurements,
            weekly_comparison=weekly_comparison,
            process_resources=process_resources,
        )
        self.write_pdf_report(path, html)

        if report_export_history_enabled():
            save_analysis_report_history(
                range_text=range_text,
                metric_text=metric_text,
                file_path=path,
                ai_included=ai_included,
                timestamp=generated_at,
            )

    def run_ai(self, telemetry_payload, config=None, api_key=None, timeout=30):
        config = config if config is not None else ai.load_config()
        key = api_key if api_key is not None else ai.get_api_key(config)
        return ai.analyse(config, key, telemetry_payload, timeout)

    def split_sections(self, analysis_text):
        sections = {
            "summary": "",
            "issues": [],
            "recommendations": [],
        }

        lines = analysis_text.splitlines()
        current_section = None
        seen_summary_header = False
        preface_lines = []

        def split_inline_header(text):
            normalized = text.upper().strip("*# -")
            for section_name, aliases in {
                "summary": ("SUMMARY", "EXECUTIVE SUMMARY", "HEALTH SUMMARY", "OVERVIEW"),
                "issues": ("ISSUES",),
                "recommendations": ("RECOMMENDATIONS",),
            }.items():
                for alias in aliases: # split inline content by the aliases of the headers
                    if normalized.startswith(alias):
                        suffix = normalized[len(alias):].lstrip(" :.-")
                        if suffix == "":
                            return section_name, ""
                        idx = text.upper().find(alias)
                        if idx >= 0:
                            original_tail = text[idx + len(alias):].lstrip(" :.-")
                            return section_name, original_tail.strip()
                        return section_name, ""
            return None, ""

        for line in lines:
            line_stripped = line.strip()
            if not line_stripped:
                continue

            section_name, inline_content = split_inline_header(line_stripped)

            if section_name == "summary":
                current_section = "summary"
                seen_summary_header = True
                if inline_content:
                    cleaned = inline_content.lstrip("*#-• ").rstrip("*_` ").strip()
                    if cleaned:
                        sections["summary"] += cleaned + " "
                continue
            elif section_name == "issues":
                if not seen_summary_header and preface_lines and not sections["summary"]:
                    sections["summary"] = " ".join(preface_lines).strip()
                current_section = "issues"
                if inline_content:
                    cleaned = inline_content.lstrip("-*•").strip()
                    if cleaned:
                        sections["issues"].append(cleaned)
                continue
            elif section_name == "recommendations":
                if not seen_summary_header and preface_lines and not sections["summary"]:
                    sections["summary"] = " ".join(preface_lines).strip()
                current_section = "recommendations"
                if inline_content:
                    cleaned = inline_content.lstrip("-*•").strip()
                    if cleaned:
                        sections["recommendations"].append(cleaned)
                continue

            if current_section == "summary":
                cleaned = line_stripped.lstrip("*#-• ").rstrip("*_` ").strip()
                if cleaned:
                    sections["summary"] += cleaned + " "
            elif current_section == "issues":
                cleaned = line_stripped.lstrip("-*•").strip()
                if cleaned:
                    sections["issues"].append(cleaned)
            elif current_section == "recommendations":
                cleaned = line_stripped.lstrip("-*•").strip()
                if cleaned:
                    sections["recommendations"].append(cleaned)
            else:
                preface_lines.append(line_stripped)

        if not sections["summary"] and preface_lines:
            sections["summary"] = " ".join(preface_lines).strip()

        sections["summary"] = sections["summary"].lstrip("*#-• ").rstrip("*_` ").strip()
        summary_normalized = sections["summary"].lower().strip(" .:-")
        summary_placeholders = {
            "no summary returned",
            "summary not available",
            "summary unavailable",
            "no summary",
            "n/a",
            "na",
            "none",
        }
        if summary_normalized in summary_placeholders:
            sections["summary"] = ""

        return sections

    def convert_temps_in_text(self, text):
        # get the user's preferred temperature unit for conversion
        user_unit = self.monitoring_service.get_temperature_unit()  # Returns 'C' or 'F'

        def replace_temp(match):
            value_str = match.group(1)
            unit = match.group(2)
            try:
                value = float(value_str)
            except ValueError:
                return match.group(0)
            if unit == user_unit:
                return match.group(0)

            # convert between celsius and fahrenheit as needed
            if unit == 'C' and user_unit == 'F':
                converted = (value * 9/5) + 32
            elif unit == 'F' and user_unit == 'C':
                converted = (value - 32) * 5/9
            else:
                return match.group(0)

            return f"{converted:.0f}°{user_unit}"

        pattern = r'(\d+(?:\.\d+)?)\s*°([CF])'
        result = re.sub(pattern, replace_temp, text, flags=re.IGNORECASE)
        return result

    def format_ai_analysis(self, analysis_text):
        if isinstance(analysis_text, str):
            sections = self.split_sections(analysis_text)
        else:
            return "Invalid analysis data format."

        analysis_text = self.convert_temps_in_text(analysis_text)
        sections = self.split_sections(analysis_text)

        summary = sections.get("summary", "")
        issues = sections.get("issues", [])
        recommendations = sections.get("recommendations", [])

        lines = []
        if summary:
            lines.extend(["SUMMARY", summary, ""])

        lines.append("ISSUES")
        if issues:
            lines.extend([f"- {item}" for item in issues])
        else:
            lines.append("- No issues found.")
        lines.append("")

        lines.append("RECOMMENDATIONS")
        if recommendations:
            lines.extend([f"- {item}" for item in recommendations])
        else:
            lines.append("- No recommendations found.")

        return "\n".join(lines).strip()

