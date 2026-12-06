# app/services/system_service.py
# service to get system statistics using LibreHardwareMonitor and psutil
# credit to https://github.com/LibreHardwareMonitor/LibreHardwareMonitor for system info
import os
import math
import time
import psutil

monitoring_backend_available = False

# Native handles are initialized by the monitoring worker, never during import.
gpu_nvml_available = False
pynvml = None
Computer = HardwareType = SensorType = computer = None
_backend_initialized = False


LIB_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "lib"))
LHM_VERSION = "0.9.6"
# Sensor lists are re-read from .NET only occasionally; values are read every sample.
SENSOR_LAYOUT_REFRESH = 100
_assembly_resolver = None
_sensor_layout = None
_layout_age = 0
_layout_signature_cache = None


class HardwareInfo:
    """Python-side copy of a LibreHardwareMonitor hardware node."""
    __slots__ = ("HardwareType", "Name")

    def __init__(self, hardware_type, name):
        self.HardwareType = hardware_type
        self.Name = name


class SensorReading:
    """Python-side copy of one sensor so helpers never cross into .NET."""
    __slots__ = ("SensorType", "Name", "Value")

    def __init__(self, sensor_type, name, value):
        self.SensorType = sensor_type
        self.Name = name
        self.Value = value


def _install_assembly_resolver(clr_module):
    """Load LibreHardwareMonitor's dependencies from app/lib by simple name.

    Python hosts .NET Framework without an app.config, so there are no binding
    redirects. Resolving by name avoids version-mismatch load failures between
    the NuGet dependency set (System.Memory, BlackSharp.Core, HidSharp...).
    """
    global _assembly_resolver
    if _assembly_resolver is not None:
        return
    clr_module.AddReference("System")
    from System import AppDomain, ResolveEventHandler
    from System.Reflection import Assembly, AssemblyName

    def resolve(_sender, args):
        try:
            path = os.path.join(LIB_DIR, AssemblyName(args.Name).Name + ".dll")
            return Assembly.LoadFrom(path) if os.path.exists(path) else None
        except Exception:
            return None

    _assembly_resolver = ResolveEventHandler(resolve)
    AppDomain.CurrentDomain.AssemblyResolve += _assembly_resolver


def initialize_hardware():
    global _backend_initialized, computer, Computer, HardwareType, SensorType
    global monitoring_backend_available, gpu_nvml_available, pynvml
    if _backend_initialized or computer is not None:
        return
    _backend_initialized = True
    try:
        import pynvml as nvml
        nvml.nvmlInit()
        pynvml = nvml
        gpu_nvml_available = True
    except Exception:
        gpu_nvml_available = False
    try:
        # Remove driver leftovers from SeeSyst <= 1.0.7 (WinRing0) before opening
        # the new backend. Never fatal.
        from app.services import sensor_access
        sensor_access.cleanup_legacy_winring0()
    except Exception:
        pass
    try:
        import clr
        _install_assembly_resolver(clr)
        clr.AddReference(os.path.join(LIB_DIR, "LibreHardwareMonitorLib.dll"))
        from LibreHardwareMonitor.Hardware import Computer as LhmComputer, HardwareType as LhmHardwareType, SensorType as LhmSensorType
        Computer, HardwareType, SensorType = LhmComputer, LhmHardwareType, LhmSensorType
        computer = Computer()
        computer.IsCpuEnabled = True
        computer.IsGpuEnabled = True
        computer.IsMotherboardEnabled = True
        # Memory and storage come from psutil. Skipping LHM's DIMM/SMBus and
        # SMART polling avoids the most expensive per-sample hardware reads.
        computer.IsMemoryEnabled = False
        computer.IsStorageEnabled = False
        computer.Open()
        monitoring_backend_available = True
    except Exception:
        monitoring_backend_available = False


def close_hardware():
    global computer, _backend_initialized, monitoring_backend_available, gpu_nvml_available, _sensor_layout
    if computer is not None:
        computer.Close()
        computer = None
    if gpu_nvml_available and pynvml is not None:
        pynvml.nvmlShutdown()
    monitoring_backend_available = gpu_nvml_available = False
    _backend_initialized = False
    _sensor_layout = None
    _name_cache.clear()


def sensor_access_status():
    """How much hardware detail is available, and what would unlock more."""
    from app.services import sensor_access
    return sensor_access.status(monitoring_backend_available)


# helpers
def update_hardware():
    if computer is None:
        return
    for hw in computer.Hardware:
        hw.Update()
        for sub in hw.SubHardware:
            sub.Update()


def _read_layout():
    layout = []
    for hw in computer.Hardware:
        info = HardwareInfo(hw.HardwareType, hw.Name)
        for s in hw.Sensors:
            layout.append((info, s, s.SensorType, s.Name))
        for sub in hw.SubHardware:
            # Sub-hardware (e.g. Super I/O fans) is reported under its own type.
            sub_info = HardwareInfo(sub.HardwareType, sub.Name)
            for s in sub.Sensors:
                layout.append((sub_info, s, s.SensorType, s.Name))
    return layout


def _layout_signature():
    """Sensor counts per hardware node. LibreHardwareMonitor activates many
    sensors (CPU temperatures, fans that start spinning, GPU D3D loads) only
    after an Update() returns a value, so the list grows after startup."""
    counts = []
    for hw in computer.Hardware:
        counts.append(len(hw.Sensors))
        for sub in hw.SubHardware:
            counts.append(len(sub.Sensors))
    return tuple(counts)


def get_sensors():
    """One pass over .NET: refresh hardware, then copy each sensor value once."""
    global _sensor_layout, _layout_age, _layout_signature_cache
    initialize_hardware()
    if computer is None:
        return []
    update_hardware()
    signature = _layout_signature()
    if _sensor_layout is None or _layout_age >= SENSOR_LAYOUT_REFRESH or signature != _layout_signature_cache:
        _sensor_layout = _read_layout()
        _layout_signature_cache = signature
        _layout_age = 0
    _layout_age += 1
    return [(info, SensorReading(sensor_type, name, s.Value)) for info, s, sensor_type, name in _sensor_layout]


def group_sensors(sensors):
    """Split the sensor list once so each metric helper scans only what it needs."""
    cpu, gpu, fans = [], [], []
    gpu_types = (HardwareType.GpuNvidia, HardwareType.GpuAmd, getattr(HardwareType, "GpuIntel", None))
    for item in sensors:
        hw, s = item
        if hw.HardwareType == HardwareType.Cpu:
            cpu.append(item)
        elif hw.HardwareType in gpu_types:
            gpu.append(item)
        if s.SensorType == SensorType.Fan:
            fans.append(item)
    return cpu, gpu, fans

def is_valid_value(value, allow_zero=True):
    if value is None or not isinstance(value, (int, float)):
        return False
    if isinstance(value, float) and not math.isfinite(value):
        return False
    if not allow_zero and value <= 0:
        return False
    return True


def get_mem_stats():
    virtual = psutil.virtual_memory()
    swap = psutil.swap_memory()

    return {
        "ram_total_bytes": int(virtual.total),
        "ram_used_bytes": int(virtual.used),
        "ram_available_bytes": int(virtual.available),
        "ram_percent": float(virtual.percent),
        "ram_virtual_total_bytes": int(swap.total),
        "ram_virtual_used_bytes": int(swap.used),
        "ram_virtual_available_bytes": int(swap.free),
        "ram_virtual_percent": float(swap.percent),
    }


def get_disk_stats(disk_path):
    usage = psutil.disk_usage(disk_path)
    return {
        "disk_total_bytes": int(usage.total),
        "disk_used_bytes": int(usage.used),
        "disk_free_bytes": int(usage.free),
        "disk_percent": float(usage.percent),
    }


def get_disk_io(io_stats, previous_snapshot, now_ts):
    if io_stats is None:
        return {
            "disk_read_bps": None,
            "disk_write_bps": None,
            "disk_active_time": None,
        }, previous_snapshot

    current = {
        "read_bytes": int(getattr(io_stats, "read_bytes", 0) or 0),
        "write_bytes": int(getattr(io_stats, "write_bytes", 0) or 0),
        "busy_time": int(getattr(io_stats, "busy_time", 0) or 0),
        "time": now_ts,
    }

    if previous_snapshot is None:
        return {
            "disk_read_bps": None,
            "disk_write_bps": None,
            "disk_active_time": None,
        }, current

    elapsed = max(current["time"] - previous_snapshot["time"], 0.001)
    read_delta = max(current["read_bytes"] - previous_snapshot["read_bytes"], 0)
    write_delta = max(current["write_bytes"] - previous_snapshot["write_bytes"], 0)
    busy_delta = max(current["busy_time"] - previous_snapshot["busy_time"], 0)

    active_time = min((busy_delta / (elapsed * 1000.0)) * 100.0, 100.0) if hasattr(io_stats, "busy_time") else None
    return {
        "disk_read_bps": read_delta / elapsed,
        "disk_write_bps": write_delta / elapsed,
        "disk_active_time": active_time,
    }, current

_name_cache = {}


def _cached_name(kind, finder):
    """Hardware names never change while the backend is open; read them once."""
    if computer is None:
        return None
    key = (id(computer), kind)
    if key not in _name_cache:
        if len(_name_cache) > 8:
            _name_cache.clear()
        _name_cache[key] = finder()
    return _name_cache[key]


# cpu helpers
def get_cpu_name():
    return _cached_name("cpu", _find_cpu_name)


def _find_cpu_name():
    for hw in computer.Hardware:
        if hw.HardwareType == HardwareType.Cpu:
            return hw.Name
    return None

def get_cpu_temp(sensors):
    core_avg = None
    package = None
    tctl_tdie = None
    ccd_temps = []  # For AMD temperatures
    fallback_temps = []

    for hw, s in sensors:
        if hw.HardwareType == HardwareType.Cpu and s.SensorType == SensorType.Temperature:
            name = s.Name.lower()
            value = s.Value

            if not is_valid_value(value, allow_zero=False):
                continue
            # "Distance to TjMax" is headroom, not a temperature.
            if "distance" in name or "tjmax" in name:
                continue

            if "core average" in name:
                core_avg = value
            elif "tctl" in name or "tdie" in name:
                tctl_tdie = value
            elif "package" in name or "tccd" in name:
                package = value
            elif "ccd" in name:
                ccd_temps.append(value)
            elif "core" in name or "ccx" in name:
                fallback_temps.append(value)

    # pick best available temperature source
    if core_avg is not None:
        return core_avg
    if tctl_tdie is not None:
        return tctl_tdie
    if package is not None:
        return package
    # use average of CCD temps (for amd rzyen)
    if ccd_temps:
        return round(sum(ccd_temps) / len(ccd_temps), 1)
    if fallback_temps:
        numeric = [v for v in fallback_temps if isinstance(v, (int, float))]
        if numeric:
            return round(sum(numeric) / len(numeric), 1)
    return None

def get_cpu_fan_rpm(sensors):
    fan_candidates = []

    for hw, s in sensors:
        if s.SensorType == SensorType.Fan and is_valid_value(s.Value, allow_zero=True):
            name = s.Name.lower()
            # multiple matching for common cpu fan names
            if any(x in name for x in ["cpu", "fan #1", "fan #2", "main", "processor"]):
                fan_candidates.append(s.Value)

    #if no obvious match, pick the highest RPM (usually CPU fan)
    if not fan_candidates:
        all_fans = [s.Value for hw, s in sensors if s.SensorType == SensorType.Fan and is_valid_value(s.Value, allow_zero=True)]
        if all_fans:
            return max(all_fans)

    return max(fan_candidates) if fan_candidates else None

def get_cpu_clock_speed(sensors):
    clock_candidates = []
    for hw, s in sensors:
        if hw.HardwareType == HardwareType.Cpu and s.SensorType == SensorType.Clock:
            name = s.Name.lower()
            value = s.Value
            # skip invalid values
            if not is_valid_value(value, allow_zero=False):
                continue

            if any(x in name for x in ["cpu clock", "core clock", "core #0", "cpu"]):
                return value
            # collect all valid clock speeds as fallback
            clock_candidates.append(value)

    # return average of all positive clocks if no others found
    if clock_candidates:
        return round(sum(clock_candidates) / len(clock_candidates), 1)

    return None

def get_cpu_max_clock(sensors):
    max_clock = None
    for hw, s in sensors:
        if hw.HardwareType == HardwareType.Cpu and s.SensorType == SensorType.Clock:
            name = s.Name.lower()
            # look for max clock specifications
            if "max" in name or "boost" in name:
                if is_valid_value(s.Value, allow_zero=False):
                    return s.Value
            # fallback: track the highest value seen
            if is_valid_value(s.Value, allow_zero=False) and (max_clock is None or s.Value > max_clock):
                max_clock = s.Value
    return max_clock

def get_cpu_fan_max_rpm(sensors):
    max_rpm = None
    for hw, s in sensors:
        if s.SensorType == SensorType.Fan and is_valid_value(s.Value, allow_zero=False):
            name = s.Name.lower()
            # look for max fan speed
            if any(x in name for x in ["cpu", "fan #1", "fan #2", "main", "processor"]):
                if max_rpm is None or s.Value > max_rpm:
                    max_rpm = s.Value
    return max_rpm if max_rpm else 5000  # fallback to 5000 RPM as default max

# gpu helpers
def get_gpu_name():
    return _cached_name("gpu", _find_gpu_name)


def _find_gpu_name():
    for hw in computer.Hardware:
        if hw.HardwareType in (HardwareType.GpuNvidia, HardwareType.GpuAmd):
            return hw.Name
    return None


def get_motherboard_name():
    return _cached_name("motherboard", _find_motherboard_name)


def _find_motherboard_name():
    for hw in computer.Hardware:
        if hw.HardwareType == HardwareType.Motherboard:
            return hw.Name
    return None

def get_gpu_stats(sensors):
    gpu_load = None
    gpu_temp = None
    for hw, s in sensors:
        if hw.HardwareType not in (HardwareType.GpuNvidia, HardwareType.GpuAmd):
            continue
        if s.SensorType == SensorType.Load and "core" in s.Name.lower() and is_valid_value(s.Value, allow_zero=True):
            gpu_load = s.Value
        if s.SensorType == SensorType.Load and "d3d 3d" in s.Name.lower() and is_valid_value(s.Value, allow_zero=True):
            if gpu_load is None:
                gpu_load = s.Value
        if s.SensorType == SensorType.Temperature and is_valid_value(s.Value, allow_zero=False):
            name = s.Name.lower()
            if gpu_temp is None or "core" in name:
                gpu_temp = s.Value
    return gpu_load, gpu_temp

def get_gpu_memory_usage(sensors):
    gpu_memory_used = None
    gpu_memory_total = None

    for hw, s in sensors:
        if hw.HardwareType not in (HardwareType.GpuNvidia, HardwareType.GpuAmd):
            continue
        name = s.Name.lower()

        if "d3d dedicated memory used" in name or "gpu memory used" in name:
            if is_valid_value(s.Value, allow_zero=True):
                gpu_memory_used = s.Value
        elif "d3d dedicated memory total" in name or "gpu memory total" in name:
            if is_valid_value(s.Value, allow_zero=False):
                gpu_memory_total = s.Value

    if gpu_memory_used is not None and gpu_memory_total is not None and gpu_memory_total > 0:
        return round((gpu_memory_used / gpu_memory_total) * 100, 1)
    return None

def get_gpu_fan_lhm(sensors):
    for hw, s in sensors:
        if hw.HardwareType in (HardwareType.GpuNvidia, HardwareType.GpuAmd):
            if s.SensorType == SensorType.Fan and is_valid_value(s.Value, allow_zero=True):
                return s.Value
    return None

def get_gpu_temp_nvml():
    """GPU core temperature from the NVIDIA driver; needs no PawnIO."""
    if not gpu_nvml_available:
        return None
    try:
        handle = pynvml.nvmlDeviceGetHandleByIndex(0)
        return float(pynvml.nvmlDeviceGetTemperature(handle, 0))  # NVML_TEMPERATURE_GPU
    except Exception:
        return None


def get_gpu_fan_nvml():
    if not gpu_nvml_available:
        return None
    try:
        handle = pynvml.nvmlDeviceGetHandleByIndex(0)
        return float(pynvml.nvmlDeviceGetFanSpeed(handle))
    except Exception:
        return None

def get_gpu_clock_speed(sensors):
    for hw, s in sensors:
        if hw.HardwareType in (HardwareType.GpuNvidia, HardwareType.GpuAmd):
            if s.SensorType == SensorType.Clock:
                name = s.Name.lower()
                # look for core clock
                if "core" in name or "shader" in name:
                    if is_valid_value(s.Value, allow_zero=False):
                        return s.Value
    return None

def get_gpu_max_clock(sensors):
    max_clock = None
    for hw, s in sensors:
        if hw.HardwareType in (HardwareType.GpuNvidia, HardwareType.GpuAmd):
            if s.SensorType == SensorType.Clock:
                name = s.Name.lower()
                # look for max clock
                if "max" in name or "boost" in name:
                    if is_valid_value(s.Value, allow_zero=False):
                        return s.Value
                # fallback: track highest value
                if is_valid_value(s.Value, allow_zero=False) and (max_clock is None or s.Value > max_clock):
                    max_clock = s.Value
    return max_clock

def get_gpu_fan_max_rpm(sensors):
    max_rpm = None
    for hw, s in sensors:
        if hw.HardwareType in (HardwareType.GpuNvidia, HardwareType.GpuAmd):
            if s.SensorType == SensorType.Fan and is_valid_value(s.Value, allow_zero=False):
                if max_rpm is None or s.Value > max_rpm:
                    max_rpm = s.Value
    return max_rpm if max_rpm else 5000  # fallback to 5000 RPM as default max


# measurements added in 1.0.8: busiest core, power, thermal headroom, GPU limits
NVML_POWER_LIMIT_REASONS = 0x4 | 0x80        # SW power cap, HW power brake
NVML_THERMAL_LIMIT_REASONS = 0x8 | 0x20 | 0x40  # HW slowdown, SW/HW thermal slowdown


def get_cpu_core_max():
    """Load of the busiest logical CPU; shows single-thread limits total load hides."""
    try:
        loads = psutil.cpu_percent(interval=0, percpu=True)
    except Exception:
        return None
    loads = [value for value in loads or [] if is_valid_value(value)]
    return max(loads) if loads else None


def get_cpu_power(sensors):
    package = None
    for hw, s in sensors:
        if hw.HardwareType != HardwareType.Cpu or s.SensorType != SensorType.Power:
            continue
        if not is_valid_value(s.Value, allow_zero=False):
            continue
        name = s.Name.lower()
        if "package" in name:
            return s.Value
        if package is None and ("cpu" in name or "core" in name):
            package = s.Value
    return package


def get_cpu_tjmax_distance(sensors):
    """Smallest 'distance to TjMax' (Intel); degrees left before thermal throttling."""
    distances = [s.Value for hw, s in sensors
                 if hw.HardwareType == HardwareType.Cpu and s.SensorType == SensorType.Temperature
                 and "distance" in s.Name.lower() and is_valid_value(s.Value, allow_zero=True)]
    return min(distances) if distances else None


def get_gpu_power(sensors):
    fallback = None
    for hw, s in sensors:
        if hw.HardwareType not in (HardwareType.GpuNvidia, HardwareType.GpuAmd):
            continue
        if s.SensorType != SensorType.Power or not is_valid_value(s.Value, allow_zero=False):
            continue
        name = s.Name.lower()
        if "package" in name or "board" in name or name in ("gpu power", "gpu"):
            return s.Value
        if fallback is None:
            fallback = s.Value
    if fallback is not None:
        return fallback
    if not gpu_nvml_available:
        return None
    try:
        handle = pynvml.nvmlDeviceGetHandleByIndex(0)
        return pynvml.nvmlDeviceGetPowerUsage(handle) / 1000.0
    except Exception:
        return None


def get_gpu_limits_nvml():
    """NVIDIA clock-limit reasons as 0/1 flags: (power_limited, thermal_limited)."""
    if not gpu_nvml_available:
        return None, None
    try:
        handle = pynvml.nvmlDeviceGetHandleByIndex(0)
        reader = (getattr(pynvml, "nvmlDeviceGetCurrentClocksEventReasons", None)
                  or getattr(pynvml, "nvmlDeviceGetCurrentClocksThrottleReasons"))
        reasons = int(reader(handle))
    except Exception:
        return None, None
    return int(bool(reasons & NVML_POWER_LIMIT_REASONS)), int(bool(reasons & NVML_THERMAL_LIMIT_REASONS))


# main function
def get_system_stats(previousdisk_io_snapshot=None):
    sensors = get_sensors()
    system_drive = os.environ.get("SystemDrive", "C:")
    disk_path = f"{system_drive}\\" if os.name == "nt" else "/"

    memory_stats = get_mem_stats()
    disk_usage_stats = get_disk_stats(disk_path)
    io_stats = psutil.disk_io_counters()
    disk_activity_stats, disk_io_snapshot = get_disk_io(
        io_stats,
        previousdisk_io_snapshot,
        time.monotonic(),
    )

    cpu_name = get_cpu_name()
    motherboard_name = get_motherboard_name()
    cpu_sensors, gpu_sensors, fan_sensors = group_sensors(sensors) if sensors else ([], [], [])
    cpu_temp = get_cpu_temp(cpu_sensors)
    cpu_fan = get_cpu_fan_rpm(fan_sensors)
    cpu_clock = get_cpu_clock_speed(cpu_sensors)
    cpu_max_clock = get_cpu_max_clock(cpu_sensors)
    cpu_fan_max = get_cpu_fan_max_rpm(fan_sensors)
    cpu_freq = psutil.cpu_freq()
    if cpu_clock is None and cpu_freq and cpu_freq.current:
        cpu_clock = cpu_freq.current
    if cpu_max_clock is None and cpu_freq and cpu_freq.max:
        cpu_max_clock = cpu_freq.max
    cpu_core_max = get_cpu_core_max()
    cpu_power = get_cpu_power(cpu_sensors)
    cpu_tjmax_distance = get_cpu_tjmax_distance(cpu_sensors)

    gpu_name = get_gpu_name()
    gpu_load, gpu_temp = get_gpu_stats(gpu_sensors)
    if gpu_temp is None:
        gpu_temp = get_gpu_temp_nvml()
    gpu_memory_usage = get_gpu_memory_usage(gpu_sensors)
    gpu_clock = get_gpu_clock_speed(gpu_sensors)
    gpu_max_clock = get_gpu_max_clock(gpu_sensors)
    gpu_fan_max = get_gpu_fan_max_rpm(gpu_sensors)
    gpu_power = get_gpu_power(gpu_sensors)
    gpu_power_limited, gpu_thermal_limited = get_gpu_limits_nvml()

    gpu_fan = get_gpu_fan_lhm(gpu_sensors)
    gpu_fan_percent = get_gpu_fan_nvml() if gpu_fan is None else None

    def round_1_decimal(value):
        if not is_valid_value(value, allow_zero=True):
            return None
        return round(value, 1)

    return {
        "cpu_name": cpu_name,
        "motherboard_name": motherboard_name,
        "cpu": round_1_decimal(psutil.cpu_percent(interval=0)),
        "cpu_core_max": round_1_decimal(cpu_core_max),
        "cpu_power": round_1_decimal(cpu_power),
        "cpu_tjmax_distance": round_1_decimal(cpu_tjmax_distance),
        "gpu_power": round_1_decimal(gpu_power),
        "gpu_power_limited": gpu_power_limited,
        "gpu_thermal_limited": gpu_thermal_limited,
        "cpu_temp": round_1_decimal(cpu_temp),
        "cpu_clock": round_1_decimal(cpu_clock),
        "cpu_max_clock": round_1_decimal(cpu_max_clock),
        "cpu_fan_max": round_1_decimal(cpu_fan_max),
        "fan_rpm": round_1_decimal(cpu_fan),
        "gpu_name": gpu_name,
        "gpu": round_1_decimal(gpu_load),
        "gpu_temp": round_1_decimal(gpu_temp),
        "gpu_clock": round_1_decimal(gpu_clock),
        "gpu_max_clock": round_1_decimal(gpu_max_clock),
        "gpu_fan_max": round_1_decimal(gpu_fan_max),
        "gpu_fan": round_1_decimal(gpu_fan),
        "gpu_fan_percent": round_1_decimal(gpu_fan_percent),
        "gpu_memory_usage": round_1_decimal(gpu_memory_usage),
        "ram": round_1_decimal(memory_stats["ram_percent"]),
        "disk": round_1_decimal(disk_usage_stats["disk_percent"]),
        "ram_total_bytes": memory_stats["ram_total_bytes"],
        "ram_used_bytes": memory_stats["ram_used_bytes"],
        "ram_available_bytes": memory_stats["ram_available_bytes"],
        "ram_virtual_total_bytes": memory_stats["ram_virtual_total_bytes"],
        "ram_virtual_used_bytes": memory_stats["ram_virtual_used_bytes"],
        "ram_virtual_available_bytes": memory_stats["ram_virtual_available_bytes"],
        "ram_virtual_percent": round_1_decimal(memory_stats["ram_virtual_percent"]),
        "disk_path": disk_path,
        "disk_total_bytes": disk_usage_stats["disk_total_bytes"],
        "disk_used_bytes": disk_usage_stats["disk_used_bytes"],
        "disk_free_bytes": disk_usage_stats["disk_free_bytes"],
        "disk_read_bps": round_1_decimal(disk_activity_stats["disk_read_bps"]),
        "disk_write_bps": round_1_decimal(disk_activity_stats["disk_write_bps"]),
        "disk_active_time": round_1_decimal(disk_activity_stats["disk_active_time"]),
        "disk_io_snapshot": disk_io_snapshot,
    }

def debug_list_sensors():
    if not monitoring_backend_available:
        print("----------- debug ---------\n")
        print("librehardwaremonitor backend unavailable")
        print("----------- debug ---------\n")
        return
    print("----------- debug ---------\n")
    update_hardware()
    for hw in computer.Hardware:
        print(f"\n[{hw.HardwareType}] {hw.Name}")
        for s in hw.Sensors:
            print(f"  {s.SensorType} - {s.Name} = {s.Value}")
        for sub in hw.SubHardware:
            print(f"  [Sub] {sub.Name}")
            for s in sub.Sensors:
                print(f"    {s.SensorType} - {s.Name} = {s.Value}")
    print("----------- debug ---------\n")
