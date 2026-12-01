"""Mergeable telemetry statistics, independent of Qt and chart resolution.

Coverage and threshold durations are estimates at the nominal sampling interval.
Offline time is never filled in. Histogram percentiles have one-unit resolution.
"""
import math

SAMPLE_SECONDS = 3
METRICS = {
    "cpu_usage": ("cpu", "%", 90, 98),
    "gpu_usage": ("gpu", "%", 90, 98),
    "ram_usage": ("ram", "%", 85, 90),
    "disk_usage": ("disk", "%", 85, 90),
    "cpu_temp": ("cpu_temp", "C", 85, 90),
    "gpu_temp": ("gpu_temp", "C", 85, 90),
    "cpu_fan": ("fan_rpm", "RPM", None, None),
    "gpu_fan": ("gpu_fan", "RPM", None, None),
    "gpu_fan_percent": ("gpu_fan_percent", "%", None, None),
    "cpu_clock": ("cpu_clock", "MHz", None, None),
    "gpu_clock": ("gpu_clock", "MHz", None, None),
    "gpu_memory_usage": ("gpu_memory_usage", "%", 90, 98),
    "ram_available_bytes": ("ram_available_bytes", "bytes", None, None),
    "ram_virtual_percent": ("ram_virtual_percent", "%", 85, 90),
    "disk_free_bytes": ("disk_free_bytes", "bytes", None, None),
    "disk_read_bps": ("disk_read_bps", "bytes/s", None, None),
    "disk_write_bps": ("disk_write_bps", "bytes/s", None, None),
    "disk_active_time": ("disk_active_time", "%", 90, 98),
}
EXTRA_COLUMNS = tuple(key for key in METRICS if key not in (
    "cpu_usage", "gpu_usage", "ram_usage", "disk_usage", "cpu_temp", "gpu_temp", "cpu_fan", "gpu_fan"
)) + ("ram_total_bytes", "disk_total_bytes", "disk_used_bytes")


def numeric(value):
    return isinstance(value, (int, float)) and math.isfinite(value)


def add_sample(summary, timestamp, values):
    summary["sample_count"] = summary.get("sample_count", 0) + 1
    summary["first_ts"] = min(summary.get("first_ts", timestamp), timestamp)
    summary["last_ts"] = max(summary.get("last_ts", timestamp), timestamp)
    cpu, gpu = values.get("cpu_usage"), values.get("gpu_usage")
    if numeric(cpu) and numeric(gpu) and 0 <= cpu <= 100 and 0 <= gpu <= 100:
        paired = summary.setdefault("paired_load", {"count": 0, "cpu_busy_gpu_lower": 0,
                                                   "gpu_busy_cpu_lower": 0, "both_busy": 0})
        paired["count"] += 1
        paired["cpu_busy_gpu_lower"] += int(cpu >= 90 and gpu < 70)
        paired["gpu_busy_cpu_lower"] += int(gpu >= 95 and cpu < 70)
        paired["both_busy"] += int(cpu >= 90 and gpu >= 95)
    metrics = summary.setdefault("metrics", {})
    for key, (_, unit, warning, _) in METRICS.items():
        value = values.get(key)
        if not numeric(value):
            continue
        item = metrics.setdefault(key, {"count": 0, "sum": 0.0, "min": value, "max": value,
                                        "first": value, "last": value, "first_ts": timestamp,
                                        "last_ts": timestamp, "high_count": 0, "histogram": {}})
        item["count"] += 1
        item["sum"] += value
        item["min"] = min(item["min"], value)
        item["max"] = max(item["max"], value)
        if timestamp < item["first_ts"]:
            item["first"], item["first_ts"] = value, timestamp
        if timestamp >= item["last_ts"]:
            item["last"], item["last_ts"] = value, timestamp
        item["high_count"] += int(warning is not None and value >= warning)
        if unit in ("%", "C"):
            bucket = str(math.ceil(value))
            item["histogram"][bucket] = item["histogram"].get(bucket, 0) + 1
    return summary


def merge_summaries(summaries):
    result = {"sample_count": 0, "metrics": {}}
    for summary in summaries:
        if not summary.get("sample_count"):
            continue
        result["sample_count"] += summary["sample_count"]
        result["first_ts"] = min(result.get("first_ts", summary["first_ts"]), summary["first_ts"])
        result["last_ts"] = max(result.get("last_ts", summary["last_ts"]), summary["last_ts"])
        if "paired_load" in summary:
            paired = result.setdefault("paired_load", {})
            for key, value in summary["paired_load"].items():
                paired[key] = paired.get(key, 0) + value
        for key, item in summary.get("metrics", {}).items():
            if key not in result["metrics"]:
                result["metrics"][key] = {**item, "histogram": dict(item.get("histogram", {}))}
                continue
            dest = result["metrics"][key]
            for field in ("count", "sum", "high_count"):
                dest[field] += item[field]
            dest["min"], dest["max"] = min(dest["min"], item["min"]), max(dest["max"], item["max"])
            if item["first_ts"] < dest["first_ts"]:
                dest["first"], dest["first_ts"] = item["first"], item["first_ts"]
            if item["last_ts"] >= dest["last_ts"]:
                dest["last"], dest["last_ts"] = item["last"], item["last_ts"]
            for bucket, count in item.get("histogram", {}).items():
                dest["histogram"][bucket] = dest["histogram"].get(bucket, 0) + count
    return result


def percentile(item, fraction=0.95):
    histogram = item.get("histogram", {})
    target = math.ceil(item.get("count", 0) * fraction)
    seen = 0
    for bucket, count in sorted(histogram.items(), key=lambda pair: float(pair[0])):
        seen += count
        if seen >= target:
            return float(bucket)
    return None
