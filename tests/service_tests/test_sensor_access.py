import os
import types

from app.services import sensor_access


def test_status_levels():
    assert sensor_access.status(True, lambda: "2.2.0")["level"] == "full"
    full = sensor_access.status(True, lambda: "2.2.0")
    assert full["pawnio_version"] == "2.2.0" and full["install_url"] is None
    limited = sensor_access.status(True, lambda: None)
    assert limited["level"] == "limited" and not limited["pawnio_installed"]
    assert "PawnIO" in limited["message"] and limited["install_command"]
    assert sensor_access.status(False, lambda: "")["level"] == "basic"


def test_only_missing_seesyst_drivers_count_as_leftovers(tmp_path):
    assert not sensor_access.is_seesyst_leftover(None)
    assert sensor_access.is_seesyst_leftover(r"\??\C:\Users\a\AppData\Local\Temp\_MEI1234\app\lib\LibreHardwareMonitorLib.sys")
    assert not sensor_access.is_seesyst_leftover(r"C:\Program Files\FanControl\WinRing0x64.sys")
    existing = tmp_path / "_MEI99" / "x.sys"
    existing.parent.mkdir()
    existing.write_bytes(b"")
    assert not sensor_access.is_seesyst_leftover(str(existing))  # still on disk: may be in use


def test_stale_driver_files_skip_the_running_bundle(tmp_path):
    for bundle in ("_MEI1", "_MEI2"):
        path = tmp_path / bundle / "app" / "lib"
        path.mkdir(parents=True)
        (path / sensor_access.LEGACY_DRIVER_NAME).write_bytes(b"old")
    found = sensor_access.stale_driver_files(str(tmp_path), current_bundle=str(tmp_path / "_MEI2"))
    assert [os.path.basename(os.path.dirname(os.path.dirname(os.path.dirname(p)))) for p in found] == ["_MEI1"]


def test_cleanup_removes_only_our_services_and_files(tmp_path, monkeypatch):
    stale = tmp_path / "_MEI7" / "app" / "lib"
    stale.mkdir(parents=True)
    (stale / sensor_access.LEGACY_DRIVER_NAME).write_bytes(b"old")
    images = {"WinRing0_1_2_0": r"\??\C:\Temp\_MEI5\app\lib\LibreHardwareMonitorLib.sys",
              "WinRing0x64": r"C:\Tools\Other\WinRing0x64.sys"}
    monkeypatch.setattr(sensor_access, "_winreg", lambda: object())
    monkeypatch.setattr(sensor_access, "_service_image_path", lambda _reg, name: images.get(name))
    monkeypatch.setattr(sensor_access.tempfile, "gettempdir", lambda: str(tmp_path))
    calls = []
    removed = sensor_access.cleanup_legacy_winring0(run=lambda *args: calls.append(args) or types.SimpleNamespace(returncode=0))
    assert removed["services"] == ["WinRing0_1_2_0"]
    assert calls == [("stop", "WinRing0_1_2_0"), ("delete", "WinRing0_1_2_0")]
    assert len(removed["files"]) == 1 and not (stale / sensor_access.LEGACY_DRIVER_NAME).exists()


def test_cleanup_is_a_no_op_off_windows(monkeypatch):
    monkeypatch.setattr(sensor_access, "_winreg", lambda: None)
    assert sensor_access.cleanup_legacy_winring0() == {"services": [], "files": []}


def test_bundled_pawnio_installer_is_the_official_file():
    assert sensor_access.bundled_installer_ok()
    assert sensor_access.status(True, lambda: None)["can_install"] is True
    assert sensor_access.status(True, lambda: "2.2.0")["can_install"] is False


def test_install_pawnio_runs_the_verified_installer_silently(monkeypatch, tmp_path):
    monkeypatch.setattr(sensor_access, "pawnio_version", lambda: None)
    calls = []
    ok = sensor_access.install_pawnio(run=lambda args: calls.append(args) or types.SimpleNamespace(returncode=0))
    assert ok["ok"] and not ok["reboot"]
    assert calls[0][1:] == ["-install", "-silent"] and calls[0][0].endswith("PawnIO_setup.exe")
    reboot = sensor_access.install_pawnio(run=lambda _args: types.SimpleNamespace(returncode=3010))
    assert reboot["ok"] and reboot["reboot"]
    assert not sensor_access.install_pawnio(run=lambda _args: types.SimpleNamespace(returncode=5))["ok"]
    boom = sensor_access.install_pawnio(run=lambda _args: (_ for _ in ()).throw(OSError("blocked")))
    assert not boom["ok"] and "blocked" in boom["message"]
    fake = tmp_path / "PawnIO_setup.exe"
    fake.write_bytes(b"not the real installer")
    tampered = sensor_access.install_pawnio(path=str(fake), run=lambda _args: calls.append("ran"))
    assert not tampered["ok"] and "ran" not in calls


def test_install_pawnio_skips_when_already_installed(monkeypatch):
    monkeypatch.setattr(sensor_access, "pawnio_version", lambda: "2.2.0")
    assert sensor_access.install_pawnio(run=lambda _args: 1 / 0)["ok"]
