import json
import re
import urllib.error
import urllib.request
from datetime import datetime, timedelta
from html import escape

from PySide6.QtCore import QMarginsF
from PySide6.QtGui import QTextDocument
from PySide6.QtPrintSupport import QPrinter

from app.services.database_service import get_daily_averages, get_recent_stats, save_analysis_report_history
from app.services.settings_service import report_export_history_enabled
from app.services.utilities import avg, to_datetime

AI_COOLDOWN_HOURS = 24 # demo purposes


AI_COOLDOWN_HOURS_BY_RANGE = {
    "7d": AI_COOLDOWN_HOURS,
    "30d": AI_COOLDOWN_HOURS,#*7, changed for demo purposes
    "6m": AI_COOLDOWN_HOURS,#*30, # longer cooldown for 6 month analysis since it looks at medium term trends
    "1y": AI_COOLDOWN_HOURS,#*30, # longer cooldown for 1 year analysis since it looks at long term trends
}


class AnalysisService:
    analysis_keys = ("cpu_usage", "gpu_usage", "ram_usage", "disk_usage", "cpu_temp", "gpu_temp")
    AI_LAMBDA_URL = "https://16hmjw5fbe.execute-api.eu-west-1.amazonaws.com/analysis"

    CPU_TEMP_HIGH_C = 65
    GPU_TEMP_HIGH_C = 65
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

    def load_series(self, range_text, metric_text):
        range_key = self.range_key(range_text)
        metric_key = self.metric_key(metric_text)

        points = self.range_points(range_key)
        display_points, x_axis_title = self.plot_points(points, range_key)

        keys = self.metric_list(metric_key)

        return {
            "points": display_points,
            "keys": keys,
            "x_axis_title": x_axis_title,
            "range_key": range_key,
            "min_points": self.min_points(range_key),
        }

    def min_points(self, range_key):
        required = {
            "7d": 3,    
            "30d": 7,  # at least one week for 30 day view
            "6m": 4,  # approximately one month of weekly buckets
            "1y": 3,
        }
        return required.get(range_key, 2)

    def ai_cooldown_hours(self, range_text):
        range_key = self.range_key(range_text)
        return AI_COOLDOWN_HOURS_BY_RANGE.get(range_key, AI_COOLDOWN_HOURS)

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
            "disk": f"Average Disk Usage: {disk_text}",
        }

    def analysis_rules(self, series):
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
        range_days = {
            "7d": 7,
            "30d": 30,
            "6m": 183,
            "1y": 365,
        }
        days = range_days.get(range_key, 7)
        start_dt = (datetime.now() - timedelta(days=days - 1)).replace(hour=0, minute=0, second=0, microsecond=0)

        merged = {}

        for (date_str,
            avg_cpu_usage,
            avg_cpu_temp,
            avg_gpu_usage,
            avg_gpu_temp,
            _avg_cpu_fan,
            _avg_gpu_fan,
            avg_ram_usage,
            avg_disk_usage,
        ) in get_daily_averages():
            ts = datetime.strptime(date_str, "%Y-%m-%d")
            if ts < start_dt:
                continue
            merged[ts.date()] = {
                "ts": ts,
                "cpu_usage": avg_cpu_usage,
                "gpu_usage": avg_gpu_usage,
                "ram_usage": avg_ram_usage,
                "disk_usage": avg_disk_usage,
                "cpu_temp": self.monitoring_service.convert_temperature(avg_cpu_temp) if avg_cpu_temp is not None else None,
                "gpu_temp": self.monitoring_service.convert_temperature(avg_gpu_temp) if avg_gpu_temp is not None else None,
            }

        raw_points = []
        for row in get_recent_stats(hours=24 * days):
            _, ts_raw, cpu, cpu_temp, _, gpu, gpu_temp, _, ram, disk = row
            ts = to_datetime(ts_raw)
            if ts < start_dt:
                continue
            raw_points.append(
                {
                    "ts": ts,
                    "cpu_usage": cpu,
                    "gpu_usage": gpu,
                    "ram_usage": ram,
                    "disk_usage": disk,
                    "cpu_temp": self.monitoring_service.convert_temperature(cpu_temp) if cpu_temp is not None else None,
                    "gpu_temp": self.monitoring_service.convert_temperature(gpu_temp) if gpu_temp is not None else None,
                }
            )

        for row in self.aggregate(raw_points, "day", "%a"):
            merged[row["period_key"]] = {
                "ts": row["ts"],
                "cpu_usage": row["cpu_usage"],
                "gpu_usage": row["gpu_usage"],
                "ram_usage": row["ram_usage"],
                "disk_usage": row["disk_usage"],
                "cpu_temp": row["cpu_temp"],
                "gpu_temp": row["gpu_temp"],
            }

        return [merged[key] for key in sorted(merged.keys())]

    def plot_points(self, points, range_key):
        range_config = {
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
                },
            )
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
        return result

    def period_slot(self, ts, period):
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
                "7d": 7,
                "30d": 30,
                "6m": 183,
                "1y": 365,
            }.get(series.get("range_key", self.range_key(range_text)), 7),
            "temperature_unit": "C",
            "sample_count": len(points),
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
        }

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
    ):
        trend_items = "".join(f"<li>{escape(item)}</li>" for item in trend_alerts)
        recommendation_rows = "".join(
            f"<tr><td>{escape(row[0])}</td><td>{escape(row[1])}</td><td>{escape(row[2])}</td><td>{escape(row[3])}</td><td>{escape(row[4])}</td></tr>"
            for row in recommendations
        )

        ai_section = ""
        if ai_text:
            ai_section = (
                "<section><h2>AI Analysis</h2>"
                f"<div class='ai-block'>{escape(ai_text).replace(chr(10), '<br>')}</div>"
                "</section>"
            )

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

    def run_ai(self, endpoint_url, telemetry_payload, timeout=60):
        body = json.dumps(telemetry_payload).encode("utf-8")
        req = urllib.request.Request(
            url=endpoint_url,
            data=body,
            headers={
                "Content-Type": "application/json",
                "User-Agent": "SeeSyst/1.0",
                "x-app-client": "seesyst-v1",
            },
            method="POST",
        )

        try:
            with urllib.request.urlopen(req, timeout=timeout) as response:
                raw_body = response.read().decode("utf-8", errors="replace")
        except urllib.error.HTTPError as exc:
            error_body = exc.read().decode("utf-8", errors="replace")
            raise RuntimeError(
                f"AI service returned an error (HTTP {exc.code}). Please try again later."
                f"\nDetails: {error_body[:400]}"
            ) from exc
        except urllib.error.URLError as exc:
            reason = str(exc.reason)
            reason_lower = reason.lower()
            if "timed out" in reason_lower:
                raise RuntimeError(
                    "Could not get an AI response: request timed out. "
                    "Please check your internet connection and try again."
                ) from exc
            raise RuntimeError(
                "Could not get an AI response: possible no internet connection. "
                "Please check your internet connection and try again."
            ) from exc

        analysis_text = self.parse_response(raw_body)
        if not analysis_text:
            raise RuntimeError("AI endpoint response did not include an analysis field.")
        return analysis_text.strip()

    def parse_response(self, raw_body):
        try:
            payload = json.loads(raw_body)
        except json.JSONDecodeError:
            return raw_body.strip()

        if isinstance(payload, dict):
            analysis = payload.get("analysis")
            if isinstance(analysis, str):
                return analysis

            body = payload.get("body")
            if isinstance(body, str):
                try:
                    nested = json.loads(body)
                except json.JSONDecodeError:
                    nested = None
                if isinstance(nested, dict) and isinstance(nested.get("analysis"), str):
                    return nested["analysis"]
            elif isinstance(body, dict) and isinstance(body.get("analysis"), str):
                return body["analysis"]
        return ""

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

