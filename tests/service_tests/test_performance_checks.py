from datetime import datetime, timedelta
from types import SimpleNamespace

from app.services import performance_checks as pc


def statuses(results):
    return {row["key"]: row["status"] for row in results}


def test_all_checks_flag_free_fixes():
    readers = {
        "modules": lambda: [{"type": "DDR4", "rated_mhz": 3200, "configured_mhz": 2133}],
        "device_type": lambda: "Desktop",
        "display": lambda: {"current_hz": 60, "max_hz": 144},
        "pcie": lambda: {"width": 8, "max_width": 16},
        "power_plan": lambda: pc.POWER_SAVER,
        "on_battery": lambda: False,
        "game_mode": lambda: False,
        "drivers": lambda: [{"name": "GPU", "date": datetime.now() - timedelta(days=800)}],
        "drives": lambda: [{"mount": "C:", "total": 500 * 1024**3, "free": 10 * 1024**3}],
    }
    results = pc.run_checks(readers)
    assert set(statuses(results).values()) == {"check"}
    assert all(row["action"] for row in results)
    assert "144 Hz" in next(r for r in results if r["key"] == "refresh_rate")["action"]


def test_healthy_system_and_unreadable_data():
    healthy = pc.run_checks({
        "modules": lambda: [{"type": "DDR5", "rated_mhz": 6000, "configured_mhz": 6000}] * 2,
        "device_type": lambda: "Desktop", "display": lambda: {"current_hz": 165, "max_hz": 165},
        "pcie": lambda: {"width": 16, "max_width": 16}, "power_plan": lambda: "381b4222-f694-41f0-9685-ff5bb260df2e",
        "on_battery": lambda: False, "game_mode": lambda: True,
        "drivers": lambda: [{"name": "GPU", "date": datetime.now() - timedelta(days=30)}],
        "drives": lambda: [{"mount": "C:", "total": 1000 * 1024**3, "free": 500 * 1024**3}],
    })
    assert set(statuses(healthy).values()) == {"ok"}
    boom = lambda: (_ for _ in ()).throw(OSError())
    unknown = pc.run_checks({name: boom for name in ("modules", "device_type", "display", "pcie", "power_plan",
                                                    "on_battery", "game_mode", "drivers", "drives")})
    assert set(statuses(unknown).values()) == {"unknown"}


def test_jedec_default_only_flagged_on_desktops_and_power_saver_on_battery_is_fine():
    modules = [{"type": "DDR5", "rated_mhz": 4800, "configured_mhz": 4800}] * 2
    assert pc.check_ram_speed(modules, "Desktop")["status"] == "check"
    assert pc.check_ram_speed(modules, "Laptop")["status"] == "ok"
    assert pc.check_power_plan(pc.POWER_SAVER, on_battery=True)["status"] == "ok"
    assert pc.check_ram_channels([{}], "Laptop")["action"].startswith("If the laptop")


def test_wmi_readers_parse_rows():
    def query(statement):
        if "Win32_PhysicalMemory" in statement:
            return [SimpleNamespace(Speed=3600, ConfiguredClockSpeed=3600, SMBIOSMemoryType=26)]
        if "Win32_ComputerSystem" in statement:
            return [SimpleNamespace(PCSystemType=2)]
        return [SimpleNamespace(Name="NVIDIA GeForce", DriverDate="20250101000000.000000-000"),
                SimpleNamespace(Name="Microsoft Basic Display Adapter", DriverDate="")]
    assert pc.read_memory_modules(query) == [{"type": "DDR4", "rated_mhz": 3600, "configured_mhz": 3600}]
    assert pc.read_device_type(query) == "Laptop"
    assert pc.read_gpu_drivers(query) == [{"name": "NVIDIA GeForce", "date": datetime(2025, 1, 1)}]
    assert pc.read_drives()
