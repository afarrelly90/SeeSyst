import json
from datetime import date

from app.services import bottleneck_service as adviser
from app.services import upgrade_catalog as catalog
from app.services.telemetry_statistics import add_sample, merge_summaries


def readings(cpu=95, gpu=25, ram=88, count=120):
    summary = {}
    for index in range(count):
        add_sample(summary, 1000 + index * 3, {"cpu_usage": cpu, "gpu_usage": gpu,
                                              "ram_usage": ram, "gpu_temp": 90})
    return {"statistics": summary, "range_key": "7d", "coverage": .2,
            "observed_seconds": count * 3, "data_revision": "test-1", "enough_data": count >= 100}


def test_pressure_is_not_a_bottleneck_percentage_or_a_hardware_fault():
    result = adviser.pressure(readings())
    assert result["rows"][0]["signal"]
    assert "CPU >=90% with GPU <70% in 100.0%" in result["paired"]
    assert "not proven FPS limits" in result["paired"]
    assert "cooling" in result["headline"]
    assert "before replacing" in result["cooling"]
    assert "single-thread" in result["limitation"]
    assert adviser.pressure(readings(count=1))["rows"][0]["status"] == "More readings needed"


def test_old_history_and_missing_sensors_do_not_invent_concurrent_samples_or_upgrade_needs():
    series = readings(cpu=10, gpu=10, ram=20)
    series["statistics"].pop("paired_load")
    result = adviser.pressure(series)
    assert "older averages cannot establish concurrent" in result["paired"]
    empty = adviser.pressure({})
    assert "No upgrade need established" in empty["headline"]
    assert all(not row["signal"] for row in empty["rows"])


def test_paired_load_excludes_unavailable_gpu_and_merges_only_observed_pairs():
    old = add_sample({}, 1, {"cpu_usage": 95})
    recent = add_sample({}, 4, {"cpu_usage": 95, "gpu_usage": 20})
    add_sample(recent, 7, {"cpu_usage": 20, "gpu_usage": 99})
    add_sample(recent, 10, {"cpu_usage": 95, "gpu_usage": 99})
    add_sample(recent, 13, {"cpu_usage": float("nan"), "gpu_usage": 20})
    merged = merge_summaries([old, recent])
    assert merged["sample_count"] == 5
    assert merged["paired_load"] == {"count": 3, "cpu_busy_gpu_lower": 1,
                                      "gpu_busy_cpu_lower": 1, "both_busy": 1}
    assert recent["paired_load"]["count"] == 3


def test_platform_swap_requires_board_and_memory_and_same_socket_still_needs_bios():
    changed = adviser.compatibility({"device_type": "Desktop", "cpu_socket": "AM4", "ram_type": "DDR4"}, "Ryzen 7 9800X3D")
    assert [(name, state) for name, state, _detail in changed[:2]] == [
        ("Motherboard", "Replacement required"), ("Memory", "Replacement required")]
    same = adviser.compatibility({"device_type": "Desktop", "cpu_socket": "AM5", "ram_type": "DDR5"}, "Ryzen 7 9800X3D")
    assert same[0][1] == "Needs verification"
    assert "BIOS" in same[0][2]


def test_gpu_psu_check_does_not_certify_fit_or_encourage_desktop_parts_in_laptops():
    low = adviser.compatibility({"device_type": "Desktop", "psu_w": 500}, "GeForce RTX 5080")
    assert low[0][1] == "Below reference requirement"
    adequate = adviser.compatibility({"device_type": "Desktop", "psu_w": 1000}, "GeForce RTX 5080")
    assert adequate[0][1] == "Needs verification"
    assert "watts alone do not certify" in adequate[0][2]
    laptop = adviser.compatibility({"device_type": "Laptop"}, "GeForce RTX 5080")
    assert "not" in laptop[0][2].lower()
    assert laptop[-1][1] == "Not a standard desktop-part replacement"


def test_snapshot_is_compact_serializable_and_separates_goals_inventory_and_history():
    series = readings()
    series["process_resources"] = {"observed_seconds": 150, "by_metric": {"cpu": [
        {"name": f"app-{index}.exe", "average": 20, "peak": 50, "samples": 10, "pid": 9999} for index in range(10)]}}
    result = adviser.payload(series, {"cpu": "Test CPU", "gpu": "Test GPU", "device_type": "Desktop"},
                             {"country": "Ireland", "currency": "EUR", "whole_upgrade_budget": 500}, "explore", "GeForce RTX 5070")
    assert len(result["top_apps"]["listed_appearances_only"]["cpu"]) == 3
    assert "pid" not in json.dumps(result)
    assert "may predate a hardware change" in result["history_note"]
    assert "current prices" in result["references"]["scope"]
    assert len(json.dumps(result)) < 12000
    config = adviser.ai.AIConfig("groq", "test-chat")
    assert adviser.identity(result, config) != adviser.identity({**result, "candidate": "Other GPU"}, config)
    assert catalog.context(date(2027, 4, 1))["stale"]


def test_adviser_uses_configured_provider_with_bounded_tokens_and_no_web_or_price_claims(monkeypatch):
    calls = []
    monkeypatch.setattr(adviser.ai, "complete", lambda *args, **kwargs: calls.append((args, kwargs)) or "SUMMARY: Test advice")
    config = adviser.ai.AIConfig("groq", "openai/gpt-oss-120b")
    assert adviser.analyse({"mode": "needs"}, config, "test-key") == "SUMMARY: Test advice"
    args, kwargs = calls[0]
    assert args[0] == config
    assert args[1] == "test-key"
    assert "No live prices" in args[2]
    assert "bottleneck percentage" in args[2]
    assert kwargs["max_tokens"] == 3072
    assert kwargs["extra"]["reasoning_effort"] == "low"


def _paired_series(cpu, gpu, count=400):
    from app.services.telemetry_statistics import add_sample
    statistics = {}
    for index in range(count):
        add_sample(statistics, 1000 + index * 3, {"cpu_usage": cpu, "gpu_usage": gpu, "ram_usage": 40})
    return {"statistics": statistics}


def test_gaming_verdict_names_the_part_that_sets_the_pace_without_percentages():
    from app.services import bottleneck_service as service
    gpu = service.gaming_verdict(_paired_series(40, 99))
    cpu = service.gaming_verdict(_paired_series(97, 50))
    both = service.gaming_verdict(_paired_series(95, 99))
    assert gpu["state"] == "gpu" and "graphics card" in gpu["headline"]
    assert cpu["state"] == "cpu" and "processor" in cpu["headline"]
    assert both["state"] == "balanced"
    for verdict in (gpu, cpu, both):
        assert "%" not in verdict["headline"] + verdict["detail"] + verdict["next"]
        assert "FPS uplift" not in verdict["next"]


def test_gaming_verdict_asks_for_more_load_when_heavy_readings_are_scarce():
    from app.services import bottleneck_service as service
    idle = service.gaming_verdict(_paired_series(10, 5))
    assert idle["state"] == "unknown"
    assert "Not enough" in idle["headline"]
    assert service.gaming_verdict({})["state"] == "unknown"
    assert "gaming_load_pattern" in service.payload(_paired_series(40, 99), {}, {}, "needs")


def test_gaming_verdict_prefers_game_only_readings_and_the_busiest_core():
    from app.services import bottleneck_service as service
    from app.services.telemetry_statistics import add_sample
    statistics = {}
    for index in range(400):  # Desktop time: idle, would read as "not enough load".
        add_sample(statistics, 1000 + index * 3, {"cpu_usage": 10, "gpu_usage": 5})
    for index in range(400):  # Game time: total CPU looks low but one core is maxed.
        add_sample(statistics, 5000 + index * 3, {"cpu_usage": 40, "gpu_usage": 50, "cpu_core_max": 100, "game_active": 1})
    verdict = service.gaming_verdict({"statistics": statistics})
    assert verdict["source"] == "games"
    assert verdict["state"] == "cpu"
    assert "one processor core" in verdict["detail"]
    assert verdict["game_minutes"] == 20


def test_games_that_max_out_nothing_are_reported_as_headroom():
    from app.services import bottleneck_service as service
    from app.services.telemetry_statistics import add_sample
    statistics = {}
    for index in range(400):
        add_sample(statistics, 1000 + index * 3, {"cpu_usage": 30, "gpu_usage": 60, "cpu_core_max": 70, "game_active": 1})
    verdict = service.gaming_verdict({"statistics": statistics})
    assert verdict["state"] == "headroom"
    assert "FPS cap" in verdict["detail"]


def test_session_summary_is_a_short_phrase():
    from app.services import bottleneck_service as service
    assert service.session_summary({"gpu_busy_share": .8, "cpu_bound_share": .05}) == ("Graphics card set the pace", "good")
    assert service.session_summary({"gpu_busy_share": .1, "cpu_bound_share": .4})[1] == "warning"
    assert "FPS cap" in service.session_summary({"gpu_busy_share": .05, "cpu_bound_share": .01})[0]
