"""1.0.8 measurements: one sensor pass, busiest core, power, headroom and GPU limits."""
import types

from app.services import system_service


class DummySensor:
    def __init__(self, sensor_type, name, value):
        self.SensorType, self.Name, self.Value = sensor_type, name, value


class DummyHw:
    def __init__(self, hw_type, name="HW"):
        self.HardwareType, self.Name = hw_type, name


def patch_types(monkeypatch):
    hw_type = types.SimpleNamespace(Cpu="cpu", GpuNvidia="gpu_n", GpuAmd="gpu_a", GpuIntel="gpu_i", Motherboard="mb")
    sensor_type = types.SimpleNamespace(Temperature="temp", Fan="fan", Clock="clock", Load="load", Power="power")
    monkeypatch.setattr(system_service, "HardwareType", hw_type, raising=False)
    monkeypatch.setattr(system_service, "SensorType", sensor_type, raising=False)
    return hw_type, sensor_type


class CountingSensor:
    """Counts .NET-style attribute reads to prove values are copied once."""
    def __init__(self, sensor_type, name, value, reads):
        self.SensorType, self.Name, self._value, self._reads = sensor_type, name, value, reads

    @property
    def Value(self):
        self._reads.append(self.Name)
        return self._value


class FakeHardware:
    def __init__(self, hw_type, name, sensors, sub=()):
        self.HardwareType, self.Name, self.Sensors, self.SubHardware = hw_type, name, sensors, list(sub)
        self.updates = 0

    def Update(self):
        self.updates += 1


def test_get_sensors_reads_each_value_once_and_caches_layout(monkeypatch):
    hw_type, sensor_type = patch_types(monkeypatch)
    reads = []
    fan_chip = FakeHardware("superio", "Nuvoton", [CountingSensor(sensor_type.Fan, "Fan #1", 900, reads)])
    cpu = FakeHardware(hw_type.Cpu, "Ryzen", [CountingSensor(sensor_type.Temperature, "Tctl/Tdie", 60.0, reads)])
    board = FakeHardware(hw_type.Motherboard, "Board", [], sub=[fan_chip])
    computer = types.SimpleNamespace(Hardware=[cpu, board])
    monkeypatch.setattr(system_service, "computer", computer)
    monkeypatch.setattr(system_service, "_sensor_layout", None)
    monkeypatch.setattr(system_service, "initialize_hardware", lambda: None)

    first = system_service.get_sensors()
    second = system_service.get_sensors()

    assert [s.Value for _hw, s in first] == [60.0, 900]
    assert reads == ["Tctl/Tdie", "Fan #1", "Tctl/Tdie", "Fan #1"]  # one read per sensor per sample
    assert first[1][0].HardwareType == "superio"
    assert cpu.updates == 2 and fan_chip.updates == 2
    assert system_service._sensor_layout is not None and len(second) == 2


def test_group_sensors_splits_cpu_gpu_and_fans(monkeypatch):
    hw_type, sensor_type = patch_types(monkeypatch)
    cpu, gpu, board = DummyHw(hw_type.Cpu), DummyHw(hw_type.GpuNvidia), DummyHw(hw_type.Motherboard)
    sensors = [(cpu, DummySensor(sensor_type.Load, "CPU Total", 10)),
               (gpu, DummySensor(sensor_type.Fan, "GPU Fan", 1000)),
               (board, DummySensor(sensor_type.Fan, "CPU Fan", 800))]
    cpu_list, gpu_list, fans = system_service.group_sensors(sensors)
    assert len(cpu_list) == 1 and len(gpu_list) == 1 and len(fans) == 2


def test_cpu_temperature_ignores_distance_to_tjmax(monkeypatch):
    hw_type, sensor_type = patch_types(monkeypatch)
    cpu = DummyHw(hw_type.Cpu)
    sensors = [(cpu, DummySensor(sensor_type.Temperature, "Core #1 Distance to TjMax", 30.0)),
               (cpu, DummySensor(sensor_type.Temperature, "Core #1", 70.0)),
               (cpu, DummySensor(sensor_type.Temperature, "Core #2", 74.0))]
    assert system_service.get_cpu_temp(sensors) == 72.0
    assert system_service.get_cpu_tjmax_distance(sensors) == 30.0


def test_power_helpers_prefer_package_and_fall_back_to_nvml(monkeypatch):
    hw_type, sensor_type = patch_types(monkeypatch)
    cpu, gpu = DummyHw(hw_type.Cpu), DummyHw(hw_type.GpuNvidia)
    assert system_service.get_cpu_power([(cpu, DummySensor(sensor_type.Power, "CPU Cores", 40.0)),
                                         (cpu, DummySensor(sensor_type.Power, "CPU Package", 65.0))]) == 65.0
    assert system_service.get_cpu_power([(cpu, DummySensor(sensor_type.Power, "CPU Cores", 40.0))]) == 40.0
    assert system_service.get_gpu_power([(gpu, DummySensor(sensor_type.Power, "GPU Package", 220.0))]) == 220.0

    class Nvml:
        nvmlDeviceGetHandleByIndex = staticmethod(lambda _i: "h")
        nvmlDeviceGetPowerUsage = staticmethod(lambda _h: 150500)
        nvmlDeviceGetCurrentClocksEventReasons = staticmethod(lambda _h: 0x4 | 0x1)

    monkeypatch.setattr(system_service, "gpu_nvml_available", True)
    monkeypatch.setattr(system_service, "pynvml", Nvml, raising=False)
    assert system_service.get_gpu_power([]) == 150.5
    assert system_service.get_gpu_limits_nvml() == (1, 0)
    Nvml.nvmlDeviceGetCurrentClocksEventReasons = staticmethod(lambda _h: 0x40)
    assert system_service.get_gpu_limits_nvml() == (0, 1)
    monkeypatch.setattr(system_service, "gpu_nvml_available", False)
    assert system_service.get_gpu_limits_nvml() == (None, None)
    assert system_service.get_gpu_power([]) is None


def test_busiest_core_comes_from_per_cpu_load(monkeypatch):
    monkeypatch.setattr(system_service.psutil, "cpu_percent", lambda interval=0, percpu=False: [10.0, 99.0, 5.0] if percpu else 20.0)
    assert system_service.get_cpu_core_max() == 99.0
    monkeypatch.setattr(system_service.psutil, "cpu_percent", lambda **_kw: (_ for _ in ()).throw(RuntimeError()))
    assert system_service.get_cpu_core_max() is None


def test_hardware_names_are_read_once(monkeypatch):
    hw_type, _ = patch_types(monkeypatch)
    reads = []

    class Hw:
        HardwareType = hw_type.Cpu

        @property
        def Name(self):
            reads.append(1)
            return "CPU X"

    monkeypatch.setattr(system_service, "computer", types.SimpleNamespace(Hardware=[Hw()]))
    system_service._name_cache.clear()
    assert system_service.get_cpu_name() == "CPU X"
    assert system_service.get_cpu_name() == "CPU X"
    assert len(reads) == 1
    system_service._name_cache.clear()


def test_sensor_access_status_reports_level(monkeypatch):
    from app.services import sensor_access
    monkeypatch.setattr(sensor_access, "pawnio_version", lambda: None)
    monkeypatch.setattr(system_service, "monitoring_backend_available", True)
    status = system_service.sensor_access_status()
    assert status["level"] == "limited" and status["install_url"] and status["winring0"] is False


def test_pawnio_install_reopens_sensors_on_success(monkeypatch):
    from app.services import monitoring_worker, sensor_access
    calls = []
    monkeypatch.setattr(sensor_access, "install_pawnio", lambda: {"ok": True, "reboot": False, "message": "done"})
    monkeypatch.setattr(system_service, "close_hardware", lambda: calls.append("close"))
    monkeypatch.setattr(system_service, "initialize_hardware", lambda: calls.append("open"))
    monkeypatch.setattr(system_service, "sensor_access_status", lambda: {"level": "full"})
    result = monitoring_worker.install_pawnio_and_reload()
    assert calls == ["close", "open"] and result["status"]["level"] == "full"
    calls.clear()
    monkeypatch.setattr(sensor_access, "install_pawnio", lambda: {"ok": True, "reboot": True, "message": "restart"})
    monitoring_worker.install_pawnio_and_reload()
    assert calls == []


def test_sensor_layout_rebuilds_when_new_sensors_activate(monkeypatch):
    hw_type, sensor_type = patch_types(monkeypatch)
    reads = []
    cpu = FakeHardware(hw_type.Cpu, "CPU", [CountingSensor(sensor_type.Load, "CPU Total", 5.0, reads)])
    monkeypatch.setattr(system_service, "computer", types.SimpleNamespace(Hardware=[cpu]))
    monkeypatch.setattr(system_service, "_sensor_layout", None)
    monkeypatch.setattr(system_service, "initialize_hardware", lambda: None)
    assert len(system_service.get_sensors()) == 1
    cpu.Sensors.append(CountingSensor(sensor_type.Temperature, "Core Average", 55.0, reads))
    assert [s.Name for _hw, s in system_service.get_sensors()] == ["CPU Total", "Core Average"]


def test_gpu_temperature_falls_back_to_nvml(monkeypatch):
    class Nvml:
        nvmlDeviceGetHandleByIndex = staticmethod(lambda _i: "h")
        nvmlDeviceGetTemperature = staticmethod(lambda _h, _sensor: 63)
    monkeypatch.setattr(system_service, "gpu_nvml_available", True)
    monkeypatch.setattr(system_service, "pynvml", Nvml, raising=False)
    assert system_service.get_gpu_temp_nvml() == 63.0
    monkeypatch.setattr(system_service, "gpu_nvml_available", False)
    assert system_service.get_gpu_temp_nvml() is None
