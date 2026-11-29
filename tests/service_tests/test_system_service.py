import types

from app.services import system_service


class DummySensor:
    def __init__(self, sensor_type, name, value):
        self.SensorType = sensor_type
        self.Name = name
        self.Value = value


class DummyHw:
    def __init__(self, hw_type, name="HW"):
        self.HardwareType = hw_type
        self.Name = name


def patch_types(monkeypatch):
    hw_type = types.SimpleNamespace(Cpu="cpu", GpuNvidia="gpu_n", GpuAmd="gpu_a", Motherboard="mb")
    sensor_type = types.SimpleNamespace(Temperature="temp", Fan="fan", Clock="clock", Load="load")
    monkeypatch.setattr(system_service, "HardwareType", hw_type, raising=False)
    monkeypatch.setattr(system_service, "SensorType", sensor_type, raising=False)
    return hw_type, sensor_type


def test_is_valid_value_handles_none_nan_and_zero_rules():
    assert system_service.is_valid_value(None) is False
    assert system_service.is_valid_value("x") is False
    assert system_service.is_valid_value(float("nan")) is False
    assert system_service.is_valid_value(0, allow_zero=True) is True
    assert system_service.is_valid_value(0, allow_zero=False) is False


def test_get_disk_io_handles_none_and_first_snapshot():
    stats, snapshot = system_service.get_disk_io(None, None, 100.0)
    assert stats["disk_read_bps"] is None
    assert snapshot is None

    io_obj = types.SimpleNamespace(read_bytes=10, write_bytes=20, busy_time=30)
    stats, snapshot = system_service.get_disk_io(io_obj, None, 101.0)
    assert stats["disk_write_bps"] is None
    assert snapshot["read_bytes"] == 10


def test_get_disk_io_computes_rates_and_clamps_negative_deltas():
    prev = {"read_bytes": 1000, "write_bytes": 1000, "busy_time": 1000, "time": 10.0}
    io_obj = types.SimpleNamespace(read_bytes=1500, write_bytes=3000, busy_time=2500)
    stats, snapshot = system_service.get_disk_io(io_obj, prev, 12.0)

    assert round(stats["disk_read_bps"], 1) == 250.0
    assert round(stats["disk_write_bps"], 1) == 1000.0
    assert stats["disk_active_time"] == 75.0
    assert snapshot["time"] == 12.0

    backwards = types.SimpleNamespace(read_bytes=1200, write_bytes=500, busy_time=500)
    stats, _ = system_service.get_disk_io(backwards, prev, 12.0)
    assert stats["disk_read_bps"] == 100.0
    assert stats["disk_write_bps"] == 0.0
    assert stats["disk_active_time"] == 0.0


def test_cpu_temp_prefers_core_average_then_other_fallbacks(monkeypatch):
    hw_type, sensor_type = patch_types(monkeypatch)
    cpu_hw = DummyHw(hw_type.Cpu, "CPU")

    sensors = [
        (cpu_hw, DummySensor(sensor_type.Temperature, "CCD1", 70.0)),
        (cpu_hw, DummySensor(sensor_type.Temperature, "Core Average", 81.2)),
        (cpu_hw, DummySensor(sensor_type.Temperature, "Package", 77.0)),
    ]
    assert system_service.get_cpu_temp(sensors) == 81.2

    sensors = [
        (cpu_hw, DummySensor(sensor_type.Temperature, "CCD1", 70.0)),
        (cpu_hw, DummySensor(sensor_type.Temperature, "CCD2", 74.0)),
    ]
    assert system_service.get_cpu_temp(sensors) == 72.0


def test_cpu_fan_and_clock_helpers_choose_best_values(monkeypatch):
    hw_type, sensor_type = patch_types(monkeypatch)
    cpu_hw = DummyHw(hw_type.Cpu, "CPU")

    sensors = [
        (cpu_hw, DummySensor(sensor_type.Fan, "Case Fan", 900)),
        (cpu_hw, DummySensor(sensor_type.Fan, "CPU Fan #1", 1300)),
        (cpu_hw, DummySensor(sensor_type.Fan, "CPU Fan #2", 1200)),
    ]
    assert system_service.get_cpu_fan_rpm(sensors) == 1300
    assert system_service.get_cpu_fan_max_rpm(sensors) == 1300

    clocks = [
        (cpu_hw, DummySensor(sensor_type.Clock, "Core #1", 4100.0)),
        (cpu_hw, DummySensor(sensor_type.Clock, "Core #2", 3900.0)),
    ]
    assert system_service.get_cpu_clock_speed(clocks) == 4000.0

    clocks_with_max = clocks + [(cpu_hw, DummySensor(sensor_type.Clock, "Max Boost", 4600.0))]
    assert system_service.get_cpu_max_clock(clocks_with_max) == 4600.0


def test_gpu_helpers_cover_load_memory_and_fans(monkeypatch):
    hw_type, sensor_type = patch_types(monkeypatch)
    gpu_hw = DummyHw(hw_type.GpuNvidia, "GPU")

    sensors = [
        (gpu_hw, DummySensor(sensor_type.Load, "D3D 3D", 40.0)),
        (gpu_hw, DummySensor(sensor_type.Load, "Core", 55.0)),
        (gpu_hw, DummySensor(sensor_type.Temperature, "Core", 78.0)),
        (gpu_hw, DummySensor(sensor_type.Fan, "Fan", 1500.0)),
        (gpu_hw, DummySensor(sensor_type.Clock, "Core Clock", 1700.0)),
        (gpu_hw, DummySensor(sensor_type.Clock, "Boost Clock", 2100.0)),
    ]

    load, temp = system_service.get_gpu_stats(sensors)
    assert load == 55.0
    assert temp == 78.0
    assert system_service.get_gpu_fan_lhm(sensors) == 1500.0
    assert system_service.get_gpu_clock_speed(sensors) == 1700.0
    assert system_service.get_gpu_max_clock(sensors) == 2100.0
    assert system_service.get_gpu_fan_max_rpm(sensors) == 1500.0

    memory_sensors = [
        (gpu_hw, DummySensor(sensor_type.Load, "GPU memory used", 4000.0)),
        (gpu_hw, DummySensor(sensor_type.Load, "GPU memory total", 8000.0)),
    ]
    assert system_service.get_gpu_memory_usage(memory_sensors) == 50.0


def test_gpu_fan_nvml_paths(monkeypatch):
    monkeypatch.setattr(system_service, "gpu_nvml_available", False)
    assert system_service.get_gpu_fan_nvml() is None

    class GoodNvml:
        @staticmethod
        def nvmlDeviceGetHandleByIndex(_idx):
            return "h"

        @staticmethod
        def nvmlDeviceGetFanSpeed(_handle):
            return 47

    monkeypatch.setattr(system_service, "gpu_nvml_available", True)
    monkeypatch.setattr(system_service, "pynvml", GoodNvml, raising=False)
    assert system_service.get_gpu_fan_nvml() == 47.0


def test_name_helpers_return_none_when_backend_missing(monkeypatch):
    monkeypatch.setattr(system_service, "computer", None)
    assert system_service.get_cpu_name() is None
    assert system_service.get_gpu_name() is None
    assert system_service.get_motherboard_name() is None


def test_get_system_stats_builds_payload_with_fallbacks(monkeypatch):
    monkeypatch.setattr(system_service.os, "name", "nt", raising=False)
    monkeypatch.setenv("SystemDrive", "D:")
    monkeypatch.setattr(system_service, "get_sensors", lambda: [])
    monkeypatch.setattr(system_service, "get_mem_stats", lambda: {
        "ram_total_bytes": 16,
        "ram_used_bytes": 8,
        "ram_available_bytes": 8,
        "ram_percent": 50.04,
        "ram_virtual_total_bytes": 32,
        "ram_virtual_used_bytes": 4,
        "ram_virtual_available_bytes": 28,
        "ram_virtual_percent": 12.56,
    })
    monkeypatch.setattr(system_service, "get_disk_stats", lambda _path: {
        "disk_total_bytes": 100,
        "disk_used_bytes": 70,
        "disk_free_bytes": 30,
        "disk_percent": 70.06,
    })
    monkeypatch.setattr(system_service.psutil, "disk_io_counters", lambda: types.SimpleNamespace())
    monkeypatch.setattr(system_service, "get_disk_io", lambda *_args: ({
        "disk_read_bps": 101.11,
        "disk_write_bps": 202.22,
        "disk_active_time": 33.33,
    }, {"snap": 1}))
    monkeypatch.setattr(system_service, "get_cpu_name", lambda: "CPU")
    monkeypatch.setattr(system_service, "get_motherboard_name", lambda: "Board")
    monkeypatch.setattr(system_service, "get_cpu_temp", lambda _s: 66.66)
    monkeypatch.setattr(system_service, "get_cpu_fan_rpm", lambda _s: 1200.55)
    monkeypatch.setattr(system_service, "get_cpu_clock_speed", lambda _s: None)
    monkeypatch.setattr(system_service, "get_cpu_max_clock", lambda _s: None)
    monkeypatch.setattr(system_service, "get_cpu_fan_max_rpm", lambda _s: 2100.33)
    monkeypatch.setattr(system_service.psutil, "cpu_freq", lambda: types.SimpleNamespace(current=3200.99, max=4800.49))
    monkeypatch.setattr(system_service, "get_gpu_name", lambda: "GPU")
    monkeypatch.setattr(system_service, "get_gpu_stats", lambda _s: (44.44, 77.77))
    monkeypatch.setattr(system_service, "get_gpu_memory_usage", lambda _s: 35.55)
    monkeypatch.setattr(system_service, "get_gpu_clock_speed", lambda _s: 1500.01)
    monkeypatch.setattr(system_service, "get_gpu_max_clock", lambda _s: 2000.99)
    monkeypatch.setattr(system_service, "get_gpu_fan_max_rpm", lambda _s: 2500.0)
    monkeypatch.setattr(system_service, "get_gpu_fan_lhm", lambda _s: None)
    monkeypatch.setattr(system_service, "get_gpu_fan_nvml", lambda: 40.04)
    monkeypatch.setattr(system_service.psutil, "cpu_percent", lambda interval=0: 22.28)
    monkeypatch.setattr(system_service.time, "time", lambda: 123.0)

    stats = system_service.get_system_stats(previousdisk_io_snapshot={"x": 1})

    assert stats["disk_path"] == "D:\\"
    assert stats["cpu"] == 22.3
    assert stats["cpu_clock"] == 3201.0
    assert stats["cpu_max_clock"] == 4800.5
    assert stats["gpu_fan"] is None
    assert stats["gpu_fan_percent"] == 40.0
    assert stats["ram_virtual_percent"] == 12.6
    assert stats["disk_active_time"] == 33.3
    assert stats["disk_io_snapshot"] == {"snap": 1}


def test_debug_list_sensors_for_unavailable_backend(capsys, monkeypatch):
    monkeypatch.setattr(system_service, "monitoring_backend_available", False)

    system_service.debug_list_sensors()

    output = capsys.readouterr().out
    assert "backend unavailable" in output
