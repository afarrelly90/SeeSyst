"""'Free performance' checks: common settings that cost FPS and cost nothing to fix.

Read-only. Call from a worker thread (WMI and display-mode enumeration can
take a moment). Each check returns a dict:
    {"key", "title", "status": "ok" | "check" | "unknown", "detail", "action"}
'check' means a likely free improvement worth looking at, not a fault.
Readers are injectable so the logic is testable off Windows.
"""
import logging
import math
import sys
from datetime import datetime
from itertools import islice
from types import SimpleNamespace

import psutil

logger = logging.getLogger(__name__)

POWER_SAVER = "a1841308-3541-4fab-bc81-f71556f20b4a"
POWER_PLANS = {
    POWER_SAVER: "Power saver",
    "381b4222-f694-41f0-9685-ff5bb260df2e": "Balanced",
    "8c5e7fda-e8bf-4a96-9a85-a6e23a8c635c": "High performance",
    "e9a42b02-d5df-448d-aa00-03f14749eb61": "Ultimate performance",
}
# JEDEC default speeds that usually mean XMP/EXPO is off on desktop kits.
JEDEC_DEFAULT_MHZ = {"DDR4": (2133, 2400, 2666), "DDR5": (4800,)}
DRIVER_OLD_DAYS = 365
LOW_FREE_FRACTION = 0.10
LOW_FREE_BYTES = 20 * 1024**3


def _result(key, title, status, detail, action=""):
    return {"key": key, "title": title, "status": status, "detail": detail, "action": action}


def _positive(value):
    try:
        value = float(value)
        return int(value) if math.isfinite(value) and value > 0 else None
    except (TypeError, ValueError, OverflowError):
        return None


# ---------------------------------------------------------------- checks

def check_ram_speed(modules, device_type="Unknown"):
    title = "Memory speed (XMP / EXPO)"
    if not modules:
        return _result("ram_speed", title, "unknown", "Memory speed was not reported by Windows.")
    kinds = {m.get("type") for m in modules}
    configured = [m.get("configured_mhz") for m in modules if m.get("configured_mhz")]
    rated = [m.get("rated_mhz") for m in modules if m.get("rated_mhz")]
    if not configured:
        return _result("ram_speed", title, "unknown", "Memory speed was not reported by Windows.")
    running = min(configured)
    if rated and running < max(rated) * 0.9:
        return _result("ram_speed", title, "check",
                       f"Memory runs at {running} MT/s but the modules report {max(rated)} MT/s.",
                       "Enable XMP (Intel) or EXPO/DOCP (AMD) in the BIOS so memory runs at its rated speed.")
    defaults = set()
    for kind in kinds:
        defaults.update(JEDEC_DEFAULT_MHZ.get(kind, ()))
    if device_type == "Desktop" and running in defaults:
        return _result("ram_speed", title, "check",
                       f"Memory runs at {running} MT/s, a standard default speed. Many gaming kits are rated faster.",
                       "Check the speed printed on the memory kit. If it's higher, enable XMP or EXPO in the BIOS.")
    return _result("ram_speed", title, "ok", f"Memory runs at {running} MT/s.")


def check_ram_channels(modules, device_type="Unknown"):
    title = "Dual-channel memory"
    if not modules:
        return _result("ram_channels", title, "unknown", "Memory modules were not reported by Windows.")
    if len(modules) == 1:
        action = ("Add a matching second stick so memory runs in dual channel; it often helps CPU-heavy games."
                  if device_type != "Laptop" else
                  "If the laptop has a free slot, a matching second stick enables dual channel. Check the service manual.")
        return _result("ram_channels", title, "check", "Only one memory module was found, so memory likely runs in single channel.", action)
    return _result("ram_channels", title, "ok", f"{len(modules)} memory modules installed.")


def check_refresh_rate(display):
    title = "Monitor refresh rate"
    if not display or not display.get("current_hz"):
        return _result("refresh_rate", title, "unknown", "The display mode could not be read.")
    current, best = display["current_hz"], display.get("max_hz") or display["current_hz"]
    if best > current + 1:
        return _result("refresh_rate", title, "check",
                       f"Your main display runs at {current} Hz but supports {best} Hz at this resolution.",
                       f"Set it to {best} Hz in Settings > System > Display > Advanced display.")
    return _result("refresh_rate", title, "ok", f"Your main display runs at {current} Hz.")


def check_pcie(link):
    title = "Graphics card PCIe link"
    if not link or not link.get("max_width"):
        return _result("pcie", title, "unknown", "PCIe link details are only available for NVIDIA cards.")
    width, max_width = link.get("width"), link["max_width"]
    # Link generation drops at idle to save power; width does not, so only width is judged.
    if width and width < max_width:
        return _result("pcie", title, "check",
                       f"The graphics card runs at x{width} instead of x{max_width}.",
                       "Make sure the card is in the top full-length slot and fully seated; check for a BIOS slot-sharing setting.")
    return _result("pcie", title, "ok", f"The graphics card link runs at x{width or max_width}.")


def check_power_plan(plan_guid, on_battery=False):
    title = "Power plan"
    if not plan_guid:
        return _result("power_plan", title, "unknown", "The active power plan could not be read.")
    name = POWER_PLANS.get(plan_guid.lower(), "Custom")
    if plan_guid.lower() == POWER_SAVER and not on_battery:
        return _result("power_plan", title, "check", "Windows is using the Power saver plan, which limits CPU speed.",
                       "Switch to Balanced or High performance in Control Panel > Power Options.")
    return _result("power_plan", title, "ok", f"Active power plan: {name}.")


def check_game_mode(enabled):
    title = "Windows Game Mode"
    if enabled is None:
        return _result("game_mode", title, "unknown", "Game Mode setting could not be read.")
    if not enabled:
        return _result("game_mode", title, "check", "Game Mode is off.",
                       "Turn it on in Settings > Gaming > Game Mode; it reduces background work while you play.")
    return _result("game_mode", title, "ok", "Game Mode is on.")


def check_gpu_driver(drivers, today=None):
    title = "Graphics driver age"
    today = today or datetime.now()
    dated = [d for d in drivers or [] if d.get("date")]
    if not dated:
        return _result("gpu_driver", title, "unknown", "The graphics driver date was not reported.")
    oldest = min(dated, key=lambda d: d["date"])
    age = (today - oldest["date"]).days
    if age > DRIVER_OLD_DAYS:
        return _result("gpu_driver", title, "check",
                       f"The {oldest.get('name') or 'graphics'} driver is about {age // 30} months old.",
                       "Install the latest driver from NVIDIA, AMD or Intel; new drivers often fix game performance.")
    return _result("gpu_driver", title, "ok", f"Graphics driver is {age} days old.")


def check_free_space(drives):
    title = "Free disk space"
    if not drives:
        return _result("free_space", title, "unknown", "Drive space could not be read.")
    low = [d for d in drives if d["total"] and (d["free"] / d["total"] < LOW_FREE_FRACTION or d["free"] < LOW_FREE_BYTES)]
    if low:
        names = ", ".join(f"{d['mount']} ({d['free'] / 1024**3:.0f} GB free)" for d in low)
        return _result("free_space", title, "check", f"Low free space on {names}.",
                       "Keep at least 10% free on game and system drives; use Cleanup or move games to another drive.")
    return _result("free_space", title, "ok", "All fixed drives have at least 10% free.")


# ---------------------------------------------------------------- Windows readers

def _wmi_rows(statement, limit=32):
    import pythoncom
    from win32com.client import GetObject
    pythoncom.CoInitialize()
    client = None
    try:
        client = GetObject(r"winmgmts:root\cimv2")
        fields = statement.split(" FROM ")[0].removeprefix("SELECT ").split(",")
        return [SimpleNamespace(**{field: row.Properties_(field).Value for field in fields})
                for row in islice(client.ExecQuery(statement), limit)]
    finally:
        client = None
        pythoncom.CoUninitialize()


def read_memory_modules(query=_wmi_rows):
    modules = []
    for row in query("SELECT Speed,ConfiguredClockSpeed,SMBIOSMemoryType FROM Win32_PhysicalMemory"):
        kind = {24: "DDR3", 26: "DDR4", 34: "DDR5", 30: "LPDDR4", 35: "LPDDR5"}.get(_positive(row.SMBIOSMemoryType), "Unknown")
        modules.append({"type": kind, "rated_mhz": _positive(row.Speed), "configured_mhz": _positive(row.ConfiguredClockSpeed)})
    return modules


def read_device_type(query=_wmi_rows):
    rows = query("SELECT PCSystemType FROM Win32_ComputerSystem")
    return {1: "Desktop", 2: "Laptop"}.get(_positive(rows[0].PCSystemType), "Unknown") if rows else "Unknown"


def read_gpu_drivers(query=_wmi_rows):
    drivers = []
    for row in query("SELECT Name,DriverDate FROM Win32_VideoController"):
        raw = str(row.DriverDate or "")
        try:
            date = datetime.strptime(raw[:8], "%Y%m%d")
        except ValueError:
            date = None
        name = str(row.Name or "")
        if "microsoft basic" in name.lower() or "remote" in name.lower():
            continue
        drivers.append({"name": name, "date": date})
    return drivers


def read_display_mode():
    import win32api
    current = win32api.EnumDisplaySettings(None, -1)  # ENUM_CURRENT_SETTINGS
    best, index = current.DisplayFrequency, 0
    while True:
        try:
            mode = win32api.EnumDisplaySettings(None, index)
        except Exception:
            break
        if mode.PelsWidth == current.PelsWidth and mode.PelsHeight == current.PelsHeight:
            best = max(best, mode.DisplayFrequency)
        index += 1
        if index > 2000:
            break
    return {"current_hz": current.DisplayFrequency, "max_hz": best}


def read_pcie_link():
    import pynvml
    pynvml.nvmlInit()
    try:
        handle = pynvml.nvmlDeviceGetHandleByIndex(0)
        return {"width": pynvml.nvmlDeviceGetCurrPcieLinkWidth(handle),
                "max_width": pynvml.nvmlDeviceGetMaxPcieLinkWidth(handle),
                "gen": pynvml.nvmlDeviceGetCurrPcieLinkGeneration(handle),
                "max_gen": pynvml.nvmlDeviceGetMaxPcieLinkGeneration(handle)}
    finally:
        pynvml.nvmlShutdown()


def read_power_plan():
    import ctypes
    import uuid
    scheme = ctypes.POINTER(ctypes.c_byte * 16)()
    if ctypes.windll.powrprof.PowerGetActiveScheme(None, ctypes.byref(scheme)) != 0:
        return None
    try:
        return str(uuid.UUID(bytes_le=bytes(bytearray(scheme.contents))))
    finally:
        ctypes.windll.kernel32.LocalFree(scheme)


def read_game_mode():
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\GameBar") as key:
            return bool(winreg.QueryValueEx(key, "AutoGameModeEnabled")[0])
    except FileNotFoundError:
        return True  # Windows default is on when the value is absent.
    except OSError:
        return None


def read_drives():
    drives = []
    for part in psutil.disk_partitions(all=False):
        if "cdrom" in part.opts or not part.fstype:
            continue
        try:
            usage = psutil.disk_usage(part.mountpoint)
        except (PermissionError, OSError):
            continue
        drives.append({"mount": part.mountpoint.rstrip("\\"), "total": usage.total, "free": usage.free})
    return drives


def _on_battery():
    battery = psutil.sensors_battery() if hasattr(psutil, "sensors_battery") else None
    return bool(battery and not battery.power_plugged)


def _safe(reader, default=None):
    try:
        return reader()
    except Exception:
        logger.debug("Performance check reader failed", exc_info=True)
        return default


def run_checks(readers=None):
    """Run every check; unreadable data yields 'unknown', never an exception."""
    defaults = {"modules": read_memory_modules, "device_type": read_device_type, "display": read_display_mode,
                "pcie": read_pcie_link, "power_plan": read_power_plan, "on_battery": _on_battery,
                "game_mode": read_game_mode, "drivers": read_gpu_drivers, "drives": read_drives}
    if sys.platform != "win32" and readers is None:
        defaults = {"drives": read_drives}
    readers = {**defaults, **(readers or {})}
    data = {name: _safe(reader) for name, reader in readers.items()}
    device = data.get("device_type") or "Unknown"
    return [
        check_ram_speed(data.get("modules"), device),
        check_ram_channels(data.get("modules"), device),
        check_refresh_rate(data.get("display")),
        check_pcie(data.get("pcie")),
        check_power_plan(data.get("power_plan"), bool(data.get("on_battery"))),
        check_game_mode(data.get("game_mode")),
        check_gpu_driver(data.get("drivers")),
        check_free_space(data.get("drives")),
    ]
