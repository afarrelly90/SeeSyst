"""One-off, read-only inventory. Never collect serials, user/host names or IDs."""
import math
import sys
from itertools import islice
from types import SimpleNamespace

import psutil


def text(value, limit=120):
    value = " ".join(str(value or "").split())
    if value.lower() in ("none", "unknown", "to be filled by o.e.m.", "default string"):
        return ""
    return "".join(char for char in value if char.isprintable())[:limit]


def positive(value):
    try:
        value = float(value)
        return int(value) if math.isfinite(value) and value > 0 else None
    except (TypeError, ValueError, OverflowError):
        return None


def collect(query=None):
    """Called in a worker; destroy WMI wrappers before uninitializing COM."""
    if query is not None:
        return _read_inventory(query)
    if sys.platform != "win32":
        return _read_inventory(lambda _statement: [])
    import pythoncom
    from win32com.client import GetObject
    pythoncom.CoInitialize()
    client = None
    try:
        client = GetObject(r"winmgmts:root\cimv2")
        def query_rows(statement):
            fields = statement.split(" FROM ")[0].removeprefix("SELECT ").split(",")
            # Convert COM objects to primitives inside this scope, so neither
            # row wrappers nor the service escape their initialized thread.
            return [SimpleNamespace(**{field: row.Properties_(field).Value for field in fields})
                    for row in islice(client.ExecQuery(statement), 32)]
        return _read_inventory(query_rows)
    except Exception:
        result = _read_inventory(lambda _statement: [])
        result["unavailable"].append("Windows hardware inventory")
        return result
    finally:
        client = None
        pythoncom.CoUninitialize()


def _read_inventory(query):
    result = {"cpu": "", "gpu": "", "motherboard": "", "system_model": "",
              "device_type": "Unknown", "ram_gb": round(psutil.virtual_memory().total / 1024**3, 1),
              "ram_type": "Unknown", "memory_slots": None, "modules": [], "storage": [],
              "source": "Windows-reported inventory; compatibility not certified", "unavailable": []}
    def rows(name, fields):
        try:
            return list(islice(query(f"SELECT {','.join(fields)} FROM {name}"), 32))
        except Exception:
            result["unavailable"].append(name)
            return []
    cpus = rows("Win32_Processor", ("Name", "NumberOfCores", "NumberOfLogicalProcessors"))
    if cpus:
        result.update(cpu=text(cpus[0].Name), cores=positive(cpus[0].NumberOfCores),
                      logical_cpus=positive(cpus[0].NumberOfLogicalProcessors))
    boards = rows("Win32_BaseBoard", ("Manufacturer", "Product"))
    if boards:
        result["motherboard"] = text(f"{boards[0].Manufacturer} {boards[0].Product}")
    systems = rows("Win32_ComputerSystem", ("Manufacturer", "Model", "PCSystemType"))
    if systems:
        system = systems[0]
        result["system_model"] = text(f"{system.Manufacturer} {system.Model}")
        result["device_type"] = {1: "Desktop", 2: "Laptop"}.get(positive(system.PCSystemType), "Unknown")
    enclosures = rows("Win32_SystemEnclosure", ("ChassisTypes",))
    if any(set(getattr(row, "ChassisTypes", ()) or ()) & {8, 9, 10, 14, 30, 31, 32} for row in enclosures):
        result["device_type"] = "Laptop"
    gpus = rows("Win32_VideoController", ("Name",))
    result["gpu"] = "; ".join(filter(None, (text(row.Name) for row in gpus[:4])))
    for module in rows("Win32_PhysicalMemory", ("Capacity", "SMBIOSMemoryType", "ConfiguredClockSpeed", "FormFactor")):
        kind = {24: "DDR3", 26: "DDR4", 34: "DDR5", 30: "LPDDR4", 35: "LPDDR5"}.get(positive(module.SMBIOSMemoryType), "Unknown")
        capacity = positive(module.Capacity)
        result["modules"].append({"gb": round(capacity / 1024**3, 1) if capacity else None,
                                  "type": kind, "reported_clock_mhz": positive(module.ConfiguredClockSpeed),
                                  "form": {8: "DIMM", 12: "SODIMM"}.get(positive(module.FormFactor), "Unknown")})
    types = sorted({row["type"] for row in result["modules"] if row["type"] != "Unknown"})
    result["ram_type"] = "/".join(types) or "Unknown"
    arrays = rows("Win32_PhysicalMemoryArray", ("MemoryDevices",))
    slots = [positive(row.MemoryDevices) for row in arrays]
    result["memory_slots"] = sum(item for item in slots if item) if any(slots) else None
    for drive in rows("Win32_DiskDrive", ("Model", "InterfaceType", "Size"))[:8]:
        size = positive(drive.Size)
        result["storage"].append({"model": text(drive.Model), "reported_interface": text(drive.InterfaceType),
                                  "gb": round(size / 10**9) if size else None})
    return result
