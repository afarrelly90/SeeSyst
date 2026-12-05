"""Hardware-sensor access level, PawnIO detection and WinRing0 leftover cleanup.

SeeSyst <= 1.0.7 bundled LibreHardwareMonitor 0.9.4, which extracts and loads
the WinRing0 kernel driver. Microsoft Defender flags that driver
(VulnerableDriver:WinNT/Winring0). From 1.0.8 SeeSyst bundles
LibreHardwareMonitor 0.9.6, which contains no WinRing0 driver at all and uses
PawnIO (a signed driver installed separately by the user) for the readings that
need low-level access: CPU temperature, clocks and power, and motherboard fans.

Without PawnIO, SeeSyst keeps working: CPU/RAM/disk load come from Windows,
and GPU load, temperature, clocks and fans come from the GPU vendor driver.
"""
import glob
import logging
import os
import subprocess
import sys
import tempfile

logger = logging.getLogger(__name__)

PAWNIO_URL = "https://pawnio.eu/"
PAWNIO_WINGET = "winget install namazso.PawnIO"
PAWNIO_UNINSTALL_KEY = r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\PawnIO"
WINRING0_SERVICES = ("WinRing0_1_2_0", "WinRing0x64", "WinRing0")
LEGACY_DRIVER_NAME = "LibreHardwareMonitorLib.sys"


def _winreg():
    if sys.platform != "win32":
        return None
    import winreg
    return winreg


def pawnio_version():
    """Installed PawnIO version string, '' if installed without a version, None if absent."""
    winreg = _winreg()
    if winreg is None:
        return None
    for view in (winreg.KEY_WOW64_64KEY, winreg.KEY_WOW64_32KEY):
        try:
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, PAWNIO_UNINSTALL_KEY, 0, winreg.KEY_READ | view) as key:
                try:
                    return str(winreg.QueryValueEx(key, "DisplayVersion")[0] or "")
                except OSError:
                    return ""
        except OSError:
            continue
    return None


def status(backend_available, version_reader=pawnio_version):
    """Describe what the monitoring backend can read, for the UI to show.

    level: 'full' (PawnIO present), 'limited' (no PawnIO: no CPU temperature,
    CPU clocks/power or motherboard fans), or 'basic' (sensor library not
    loaded: Windows counters only).
    """
    version = version_reader()
    installed = version is not None
    if not backend_available:
        level = "basic"
        message = ("Hardware sensors are unavailable. CPU, memory and disk load are still recorded; "
                   "temperatures, clocks and fan speeds are not.")
    elif installed:
        level = "full"
        message = "Full hardware sensors are available through PawnIO."
    else:
        level = "limited"
        message = ("CPU temperature, CPU power and motherboard fan readings need the free PawnIO driver. "
                   "GPU readings and CPU, memory and disk load work without it.")
    return {"level": level, "pawnio_installed": installed, "pawnio_version": version or None,
            "message": message, "install_url": PAWNIO_URL if level != "full" else None,
            "install_command": PAWNIO_WINGET if level != "full" else None,
            "winring0": False}


def _service_image_path(winreg, name):
    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, rf"SYSTEM\CurrentControlSet\Services\{name}") as key:
            return str(winreg.QueryValueEx(key, "ImagePath")[0] or "")
    except OSError:
        return None


def _normalise_image_path(path):
    path = path.strip().strip('"')
    lowered = path.lower()
    if lowered.startswith("\\??\\"):
        path = path[4:]
    elif lowered.startswith("\\systemroot\\"):
        path = os.path.join(os.environ.get("SystemRoot", r"C:\Windows"), path[12:])
    return path


def is_seesyst_leftover(image_path):
    """A WinRing0 service registered by an old SeeSyst build.

    Only services whose driver lived in a PyInstaller unpack folder (_MEI...)
    or a SeeSyst folder, and whose driver file no longer exists, qualify; other
    tools that share the WinRing0 service name are never touched.
    """
    if not image_path:
        return False
    path = _normalise_image_path(image_path)
    lowered = path.lower().replace("/", "\\")
    ours = "\\_mei" in lowered or "seesyst" in lowered
    return ours and lowered.endswith(".sys") and not os.path.exists(path)


def _run_sc(*args):
    flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    return subprocess.run(["sc.exe", *args], capture_output=True, text=True, timeout=15,
                          creationflags=flags, check=False)


def stale_driver_files(temp_dir=None, current_bundle=None):
    """Extracted WinRing0 copies left in %TEMP% by crashed SeeSyst <= 1.0.7 runs."""
    temp_dir = temp_dir or tempfile.gettempdir()
    current_bundle = os.path.normcase(os.path.abspath(current_bundle)) if current_bundle else None
    matches = []
    for path in glob.glob(os.path.join(temp_dir, "_MEI*", "app", "lib", LEGACY_DRIVER_NAME)):
        bundle = os.path.normcase(os.path.abspath(os.path.dirname(os.path.dirname(os.path.dirname(path)))))
        if bundle != current_bundle:
            matches.append(path)
    return matches


def cleanup_legacy_winring0(run=_run_sc):
    """Best-effort removal of WinRing0 leftovers created by older SeeSyst builds.

    Returns a summary dict; never raises. Requires the elevation SeeSyst
    already runs with.
    """
    removed = {"services": [], "files": []}
    winreg = _winreg()
    if winreg is None:
        return removed
    for path in stale_driver_files(current_bundle=getattr(sys, "_MEIPASS", None)):
        try:
            os.remove(path)
            removed["files"].append(path)
        except OSError:
            # Still loaded by a running old copy, or already quarantined.
            continue
    for name in WINRING0_SERVICES:
        image = _service_image_path(winreg, name)
        if not is_seesyst_leftover(image):
            continue
        try:
            run("stop", name)
            result = run("delete", name)
            if result.returncode == 0:
                removed["services"].append(name)
        except Exception:
            logger.exception("Could not remove leftover %s service", name)
    if removed["services"] or removed["files"]:
        logger.info("Removed WinRing0 leftovers from an older SeeSyst version: %s", removed)
    return removed
