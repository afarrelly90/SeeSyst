from types import SimpleNamespace

from app.services import hardware_inventory as inventory


def test_inventory_uses_allowlisted_fields_without_serials_user_names_or_computer_names():
    captured = []
    records = {
        "Win32_Processor": [SimpleNamespace(Name="Test CPU", NumberOfCores=8, NumberOfLogicalProcessors=16)],
        "Win32_BaseBoard": [SimpleNamespace(Manufacturer="BoardMaker", Product="B650 test")],
        "Win32_ComputerSystem": [SimpleNamespace(Manufacturer="Maker", Model="Test", PCSystemType=1)],
        "Win32_SystemEnclosure": [SimpleNamespace(ChassisTypes=[10])],
        "Win32_VideoController": [SimpleNamespace(Name="Test GPU")],
        "Win32_PhysicalMemory": [SimpleNamespace(Capacity=16 * 1024**3, SMBIOSMemoryType=34, ConfiguredClockSpeed=3000, FormFactor=12)],
        "Win32_PhysicalMemoryArray": [SimpleNamespace(MemoryDevices=2)],
        "Win32_DiskDrive": [SimpleNamespace(Model="Test SSD", InterfaceType="SCSI", Size=1000 * 10**9)],
    }
    def query(statement):
        captured.append(statement)
        return records[statement.split(" FROM ")[1]]
    result = inventory.collect(query)
    assert result["cpu"] == "Test CPU"
    assert result["device_type"] == "Laptop"
    assert result["ram_type"] == "DDR5"
    assert result["memory_slots"] == 2
    assert result["modules"][0]["form"] == "SODIMM"
    assert result["storage"][0]["reported_interface"] == "SCSI"  # Never reinterpret as NVMe/SATA proof.
    assert not any(term in " ".join(captured) for term in ("Serial", "UUID", "UserName", "IdentifyingNumber"))
    assert all("SELECT *" not in query for query in captured)


def test_missing_inventory_stays_unknown_and_text_is_bounded():
    result = inventory.collect(lambda _statement: (_ for _ in ()).throw(RuntimeError("WMI denied")))
    assert result["device_type"] == "Unknown"
    assert result["cpu"] == ""
    assert result["unavailable"]
    assert inventory.text("To be filled by O.E.M.") == ""
    assert len(inventory.text("x" * 1000)) == 120
    assert inventory.positive(float("inf")) is None
