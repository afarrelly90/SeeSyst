"""Regression guard: the bundled sensor library must never ship WinRing0 again."""
from pathlib import Path

LIB = Path(__file__).resolve().parents[2] / "app" / "lib"


def test_no_bundled_library_embeds_the_winring0_driver():
    for dll in LIB.glob("*.dll"):
        data = dll.read_bytes()
        assert b"WinRing0x64.gz" not in data and b"WinRing0.gz" not in data, dll.name


def test_bundled_librehardwaremonitor_uses_pawnio_and_dependencies_ship():
    assert b"PawnIo" in (LIB / "LibreHardwareMonitorLib.dll").read_bytes()
    for name in ("DiskInfoToolkit", "HidSharp", "RAMSPDToolkit-NDD", "BlackSharp.Core", "System.Memory",
                 "System.Buffers", "System.Runtime.CompilerServices.Unsafe", "System.Numerics.Vectors",
                 "System.Threading.AccessControl", "System.Security.AccessControl", "System.Security.Principal.Windows"):
        assert (LIB / f"{name}.dll").exists(), name


def test_spec_bundles_every_library():
    spec = (LIB.parents[1] / "SeeSyst.spec").read_text(encoding="utf-8")
    assert "glob.glob('app/lib/*.dll')" in spec
