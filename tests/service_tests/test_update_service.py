import hashlib
import io
import json
import os
import socket
import ssl
import struct
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path
from types import SimpleNamespace
from uuid import uuid4

import psutil
import pytest

from app.services import update_service as updates


def executable(machine=0x8664):
    data = bytearray(80)
    data[:2] = b"MZ"
    struct.pack_into("<I", data, 60, 64)
    data[64:68] = b"PE\0\0"
    struct.pack_into("<H", data, 68, machine)
    return bytes(data)


def release_data(version="1.1.0", payload=None):
    payload = payload or executable()
    tag, name = "v" + version, "SeeSyst-windows-x64.exe"
    return {"tag_name": tag, "body": "Release notes", "draft": False, "prerelease": False,
            "assets": [{"name": name, "state": "uploaded", "size": len(payload),
                        "digest": "sha256:" + hashlib.sha256(payload).hexdigest(),
                        "browser_download_url": updates._release_asset_url(tag, name)}]}


@pytest.mark.parametrize("tag,newer", [("1.10.0", True), ("1.9.0", False), ("1.8.9", False), ("2.0.0rc1", False)])
def test_version_comparison_is_numeric_and_excludes_preview_tags(tag, newer):
    assert bool(updates.parse_release(release_data(tag), "1.9.0")) is newer


@pytest.mark.parametrize("installed,offered", [("1.0.0", True), ("1.0.1", False), ("1.0.2", False)])
def test_github_check_offers_the_privacy_release_only_to_older_builds(monkeypatch, installed, offered):
    metadata = json.dumps(release_data("1.0.1")).encode("utf-8")
    requested = []
    def response(url):
        requested.append(url)
        return io.BytesIO(metadata)
    monkeypatch.setattr(updates, "open_url", response)
    release = updates.check_latest(current_version=installed, architecture="x64")
    assert requested == [updates.LATEST_URL]
    assert bool(release) is offered
    if release:
        assert release.version == "1.0.1"


def failing_opener(monkeypatch, failure):
    def fail(_request, timeout):
        raise failure
    monkeypatch.setattr(updates.urllib.request, "build_opener", lambda *_args: SimpleNamespace(open=fail))
    monkeypatch.setattr(updates.urllib.request, "getproxies", lambda: {})


def test_windows_native_tls_keeps_certificate_and_hostname_verification():
    context = updates.https_context()
    assert context.verify_mode == ssl.CERT_REQUIRED
    assert context.check_hostname
    if sys.platform == "win32":
        assert type(context).__module__.startswith("truststore")


def test_update_check_and_download_hosts_use_the_verified_context_without_global_ssl_patching(monkeypatch):
    original_context = ssl.SSLContext
    calls = []
    def build(*handlers):
        https = next(handler for handler in handlers if isinstance(handler, urllib.request.HTTPSHandler))
        assert https._context.verify_mode == ssl.CERT_REQUIRED
        assert https._context.check_hostname
        assert any(isinstance(handler, updates.GitHubRedirects) for handler in handlers)
        return SimpleNamespace(open=lambda request, timeout: calls.append(request.full_url) or io.BytesIO(b"ok"))
    monkeypatch.setattr(updates.urllib.request, "build_opener", build)
    for url in (updates.LATEST_URL, updates._release_asset_url("v1.0.5", "SeeSyst-windows-x64.exe"),
                "https://release-assets.githubusercontent.com/test"):
        with updates.open_url(url) as response:
            assert response.read() == b"ok"
    assert len(calls) == 3
    assert ssl.SSLContext is original_context


def test_certificate_failure_is_not_retried_with_verification_disabled(monkeypatch):
    calls = []
    def failed(request, timeout):
        calls.append(request.full_url)
        raise urllib.error.URLError(ssl.SSLCertVerificationError(1, "private certificate detail"))
    monkeypatch.setattr(updates.urllib.request, "build_opener", lambda *_: SimpleNamespace(open=failed))
    with pytest.raises(RuntimeError, match="certificate") as error:
        updates.check_latest()
    assert calls == [updates.LATEST_URL]
    assert "private certificate detail" not in str(error.value)


@pytest.mark.parametrize("reason,expected", [
    (ssl.SSLCertVerificationError(1, "private-secret"), "certificate"),
    (ssl.SSLError(1, "private-secret"), "secure connection"),
    (socket.gaierror(11001, "private-secret"), "resolve GitHub"),
    (TimeoutError("private-secret"), "timed out"),
    (PermissionError(10013, "private-secret"), "Windows blocked"),
    (ConnectionRefusedError(10061, "private-secret"), "refused"),
    (ConnectionResetError("private-secret"), "interrupted"),
    (OSError("private-secret"), "Could not reach GitHub"),
    ("private-secret", "Could not reach GitHub"),
])
def test_connection_errors_explain_the_failure_without_claiming_up_to_date(monkeypatch, reason, expected):
    failing_opener(monkeypatch, updates.urllib.error.URLError(reason))
    with pytest.raises(RuntimeError) as failure:
        updates.check_latest()
    message = str(failure.value)
    assert expected in message
    assert "availability could not be checked" in message
    assert "private-secret" not in message


def test_proxy_failures_do_not_expose_credentials_or_bypass_the_proxy(monkeypatch):
    failing_opener(monkeypatch, updates.urllib.error.URLError(ConnectionRefusedError()))
    monkeypatch.setattr(updates.urllib.request, "getproxies", lambda: {"https": "http://user:private-secret@proxy.invalid:8080"})
    monkeypatch.setattr(updates.urllib.request, "proxy_bypass", lambda _host: False)
    with pytest.raises(RuntimeError, match="configured proxy") as failure:
        updates.check_latest()
    assert "private-secret" not in str(failure.value)
    assert "proxy.invalid" not in str(failure.value)


@pytest.mark.parametrize("code,headers,expected", [
    (429, {}, "rate limit"),
    (403, {"X-RateLimit-Remaining": "0"}, "rate limit"),
    (403, {}, "HTTP 403"),
    (407, {}, "proxy requires authentication"),
])
def test_rate_limits_and_http_failures_are_not_reported_as_up_to_date(monkeypatch, code, headers, expected):
    body = io.BytesIO(b"private-secret")
    failing_opener(monkeypatch, updates.urllib.error.HTTPError(updates.LATEST_URL, code, "private-secret", headers, body))
    with pytest.raises(RuntimeError, match=expected) as failure:
        updates.check_latest()
    assert body.closed
    assert "private-secret" not in str(failure.value)


def test_absent_latest_release_is_normal_but_missing_download_asset_is_an_error(monkeypatch):
    body = io.BytesIO()
    failing_opener(monkeypatch, updates.urllib.error.HTTPError(updates.LATEST_URL, 404, "Not Found", {}, body))
    assert updates.check_latest() is None
    assert body.closed
    failing_opener(monkeypatch, updates.urllib.error.HTTPError("https://github.com/missing.exe", 404, "Not Found", {}, io.BytesIO()))
    with pytest.raises(RuntimeError, match="HTTP 404"):
        updates.open_url("https://github.com/missing.exe")


def test_timeout_while_reading_release_metadata_is_reported_as_a_failed_check(monkeypatch):
    class SlowResponse(io.BytesIO):
        def read(self, _size):
            raise TimeoutError("private-secret")
    response = SlowResponse()
    monkeypatch.setattr(updates, "open_url", lambda _url: response)
    with pytest.raises(RuntimeError, match="timed out"):
        updates.check_latest()
    assert response.closed


def test_interrupted_network_download_removes_the_partial_executable(tmp_path, monkeypatch):
    class InterruptedDownload(io.BytesIO):
        def read(self, size):
            if self.tell():
                raise TimeoutError("private-secret")
            return super().read(size)
    monkeypatch.setattr(updates, "open_url", lambda _url: InterruptedDownload(executable()))
    with pytest.raises(RuntimeError, match="update download could not be completed"):
        updates.download_release(updates.parse_release(release_data(), "1.0.0"), tmp_path, "x64")
    assert not (tmp_path / "update.exe").exists()


@pytest.mark.parametrize("field", ["draft", "prerelease"])
def test_unpublished_or_prerelease_builds_are_never_offered(field):
    data = release_data()
    data[field] = True
    assert updates.parse_release(data, "1.0.0") is None


def test_missing_build_and_cross_repository_assets_are_rejected():
    data = release_data()
    with pytest.raises(ValueError, match="arm64"):
        updates.parse_release(data, "1.0.0", "arm64")
    data["assets"][0]["browser_download_url"] = "https://github.com/another/repository/evil.exe"
    with pytest.raises(ValueError, match="repository"):
        updates.parse_release(data, "1.0.0")


def test_releases_without_a_trusted_checksum_are_not_installable():
    data = release_data()
    data["assets"][0].pop("digest")
    with pytest.raises(ValueError, match="checksum"):
        updates.parse_release(data, "1.0.0")


def test_verified_stream_download_matches_actual_executable_architecture(tmp_path, monkeypatch):
    payload = executable()
    release = updates.parse_release(release_data(payload=payload), "1.0.0")
    monkeypatch.setattr(updates, "open_url", lambda _url: io.BytesIO(payload))
    path, digest = updates.download_release(release, tmp_path, "x64")
    assert path.read_bytes() == payload
    assert digest == hashlib.sha256(payload).hexdigest()
    assert updates.pe_architecture(path) == "x64"


@pytest.mark.parametrize("problem", ["corruption", "truncation", "oversize", "architecture"])
def test_failed_downloads_leave_no_installable_file(tmp_path, monkeypatch, problem):
    payload = executable()
    data = release_data(payload=payload)
    downloaded = {"corruption": payload[:-1] + b"!", "truncation": payload[:-5], "oversize": payload + b"extra",
                  "architecture": executable(0xAA64)}[problem]
    if problem == "architecture":
        data = release_data(payload=downloaded)
    release = updates.parse_release(data, "1.0.0")
    monkeypatch.setattr(updates, "open_url", lambda _url: io.BytesIO(downloaded))
    with pytest.raises(ValueError):
        updates.download_release(release, tmp_path, "x64")
    assert not (tmp_path / "update.exe").exists()


def test_cancellation_does_not_change_the_installed_program(tmp_path, monkeypatch):
    payload = executable()
    monkeypatch.setattr(updates, "open_url", lambda _url: io.BytesIO(payload))
    with pytest.raises(updates.UpdateCancelled):
        updates.download_release(updates.parse_release(release_data(), "1.0.0"), tmp_path, "x64", cancelled=lambda: True)
    assert not (tmp_path / "update.exe").exists()


def test_checksum_file_fallback_is_bound_to_the_same_release_asset(tmp_path, monkeypatch):
    payload = executable()
    data = release_data()
    data["assets"][0].pop("digest")
    name = data["assets"][0]["name"]
    checksum_url = updates._release_asset_url(data["tag_name"], name + ".sha256")
    data["assets"].append({"name": name + ".sha256", "browser_download_url": checksum_url})
    checksum = f"{hashlib.sha256(payload).hexdigest()}  {name}\n".encode()
    monkeypatch.setattr(updates, "open_url", lambda url: io.BytesIO(checksum if url == checksum_url else payload))
    release = updates.parse_release(data, "1.0.0")
    assert updates.download_release(release, tmp_path, "x64")[0].exists()


def test_existing_files_are_not_removed_when_a_download_cannot_open_its_output(tmp_path, monkeypatch):
    existing = tmp_path / "update.exe"
    existing.write_bytes(b"existing content")
    monkeypatch.setattr(updates, "open_url", lambda _url: io.BytesIO(executable()))
    with pytest.raises(FileExistsError):
        updates.download_release(updates.parse_release(release_data(), "1.0.0"), tmp_path, "x64")
    assert existing.read_bytes() == b"existing content"


def test_source_checkouts_cannot_replace_python_or_launch_an_installer(tmp_path):
    with pytest.raises(RuntimeError, match="packaged"):
        updates.stage_update(updates.parse_release(release_data(), "1.0.0"))
    with pytest.raises(RuntimeError, match="packaged"):
        updates.launch_installer(tmp_path)


@pytest.mark.parametrize("url", ["http://github.com/release", "https://evil.example/update.exe", "https://user:pass@github.com/path"])
def test_update_redirects_do_not_leave_approved_https_hosts(url):
    with pytest.raises(RuntimeError):
        updates.GitHubRedirects().redirect_request(None, None, 302, "", {}, url)


def test_installer_is_a_hidden_process_and_does_not_use_shell_interpolation(tmp_path, monkeypatch):
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    directory = tmp_path / uuid4().hex
    directory.mkdir()
    monkeypatch.setattr(updates, "update_root", lambda: tmp_path)
    monkeypatch.setattr(updates, "_secure_directory", lambda _path: None)
    captured = {}
    monkeypatch.setattr(updates.subprocess, "Popen", lambda args, **kwargs: captured.update(args=args, **kwargs) or object())
    monkeypatch.setenv("_PYI_TEST", "old-runtime")
    updates.launch_installer(directory)
    assert captured["shell"] is False
    assert captured["creationflags"] & subprocess.CREATE_NO_WINDOW
    assert captured["startupinfo"].wShowWindow == subprocess.SW_HIDE
    assert captured["args"][captured["args"].index("-WindowStyle") + 1] == "Hidden"
    assert captured["args"][-1] == str(directory / "plan.json")
    assert "_PYI_TEST" not in captured["env"]
    assert captured["env"]["PYINSTALLER_RESET_ENVIRONMENT"] == "1"


@pytest.mark.parametrize("without_hash_cmdlet", [False, True])
def test_install_helper_validates_plan_and_hash_without_replacing_any_files(tmp_path, without_hash_cmdlet):
    stage = tmp_path / uuid4().hex
    stage.mkdir()
    payload = executable()
    (stage / "update.exe").write_bytes(payload)
    plan = {"schema": 1, "parent_pid": os.getpid(), "target": psutil.Process().exe(),
            "sha256": hashlib.sha256(payload).hexdigest(), "version": "1.1.0"}
    (stage / "plan.json").write_text(json.dumps(plan), encoding="utf-8")
    script = Path(updates.__file__).resolve().parents[1] / "updater" / "install.ps1"
    arguments = [str(script), "-PlanPath", str(stage / "plan.json"), "-ValidateOnly"]
    if without_hash_cmdlet:
        wrapper = tmp_path / "unavailable-cmdlet.ps1"
        wrapper.write_text('''param([string]$Helper, [string]$Plan)
function Get-FileHash { throw 'Get-FileHash is unavailable in this launcher environment.' }
& $Helper -PlanPath $Plan -ValidateOnly
''', encoding="utf-8")
        arguments = [str(wrapper), "-Helper", str(script), "-Plan", str(stage / "plan.json")]
    command = ["powershell.exe", "-NoProfile", "-NonInteractive", "-WindowStyle", "Hidden", "-ExecutionPolicy", "Bypass",
               "-File", *arguments]
    checked = subprocess.run(command, capture_output=True, timeout=20, creationflags=subprocess.CREATE_NO_WINDOW)
    assert checked.returncode == 0, checked.stderr.decode(errors="replace")
    assert not (stage / "ready").exists()
    assert not (stage / "result.json").exists()
    assert (stage / "update.exe").read_bytes() == payload


@pytest.mark.parametrize("startup_fails", [False, True])
def test_hidden_helper_replaces_only_an_isolated_test_executable_and_retains_backup(tmp_path, startup_fails):
    """Exercise the real Windows handoff using two windowless test programs."""
    compiler = tmp_path / "compile-stubs.ps1"
    compiler.write_text('''param([string]$Directory)
$ErrorActionPreference = 'Stop'
$old = @'
using System; using System.IO; using System.Threading;
public class OldStub { public static void Main() {
 string root = AppDomain.CurrentDomain.BaseDirectory;
 File.AppendAllText(Path.Combine(root,"old-runs.marker"),"started\\n");
 for(int i=0; i<600 && !File.Exists(Path.Combine(root,"exit.flag")); i++) Thread.Sleep(50);
} }
'@
$new = @'
using System; using System.IO; using System.Threading;
public class NewStub { public static void Main() {
 File.WriteAllText(Path.Combine(AppDomain.CurrentDomain.BaseDirectory,"updated.marker"),"updated");
 Thread.Sleep(6500);
} }
'@
Add-Type -TypeDefinition $old -OutputAssembly (Join-Path $Directory 'old.exe') -OutputType WindowsApplication
Add-Type -TypeDefinition $new -OutputAssembly (Join-Path $Directory 'new.exe') -OutputType WindowsApplication
''', encoding="utf-8")
    if startup_fails:
        compiler.write_text(compiler.read_text(encoding="utf-8").replace("Thread.Sleep(6500);", "Environment.Exit(3);"), encoding="utf-8")
    compiled = subprocess.run(["powershell.exe", "-NoProfile", "-NonInteractive", "-WindowStyle", "Hidden", "-ExecutionPolicy", "Bypass",
                              "-File", str(compiler), "-Directory", str(tmp_path)], capture_output=True, timeout=30,
                             creationflags=subprocess.CREATE_NO_WINDOW)
    assert compiled.returncode == 0, compiled.stderr.decode(errors="replace")
    target = tmp_path / "target.exe"
    old_bytes, new_bytes = (tmp_path / "old.exe").read_bytes(), (tmp_path / "new.exe").read_bytes()
    target.write_bytes(old_bytes)
    stage = tmp_path / uuid4().hex
    stage.mkdir()
    (stage / "update.exe").write_bytes(new_bytes)
    parent = subprocess.Popen([str(target)], creationflags=subprocess.CREATE_NO_WINDOW)
    helper = None
    try:
        plan = {"schema": 1, "parent_pid": parent.pid, "target": str(target),
                "sha256": hashlib.sha256(new_bytes).hexdigest(), "version": "1.1.0"}
        (stage / "plan.json").write_text(json.dumps(plan), encoding="utf-8")
        script = Path(updates.__file__).resolve().parents[1] / "updater" / "install.ps1"
        helper = subprocess.Popen(["powershell.exe", "-NoProfile", "-NonInteractive", "-WindowStyle", "Hidden", "-ExecutionPolicy", "Bypass",
                                   "-File", str(script), "-PlanPath", str(stage / "plan.json")],
                                  stdout=subprocess.PIPE, stderr=subprocess.PIPE, creationflags=subprocess.CREATE_NO_WINDOW)
        import time
        deadline = time.monotonic() + 10
        while not (stage / "ready").exists() and helper.poll() is None and time.monotonic() < deadline:
            time.sleep(.05)
        assert (stage / "ready").exists(), (stage / "result.json").read_text() if (stage / "result.json").exists() else "Helper did not become ready"
        assert target.read_bytes() == old_bytes  # Nothing replaced while parent is running.
        (tmp_path / "exit.flag").write_text("exit")
        parent.wait(timeout=5)
        _stdout, stderr = helper.communicate(timeout=20)
        result = json.loads((stage / "result.json").read_text(encoding="utf-8-sig"))
        if startup_fails:
            assert helper.returncode == 1, stderr.decode(errors="replace")
            assert result["state"] == "rolled_back"
            assert target.read_bytes() == old_bytes
            deadline = time.monotonic() + 5
            while (tmp_path / "old-runs.marker").read_text().count("started") < 2 and time.monotonic() < deadline:
                time.sleep(.05)
            assert (tmp_path / "old-runs.marker").read_text().count("started") == 2
        else:
            assert helper.returncode == 0, stderr.decode(errors="replace")
            assert result["state"] == "installed"
            assert target.read_bytes() == new_bytes
            assert Path(result["backup"]).read_bytes() == old_bytes
        assert (tmp_path / "updated.marker").read_text() == "updated"
    finally:
        (tmp_path / "exit.flag").write_text("exit")
        parent.wait(timeout=5)
        if helper is not None and helper.poll() is None:
            (stage / "cancel").write_text("cancel")
            helper.communicate(timeout=15)
        # The replacement stub has a bounded lifetime and opens no window.
        import time
        time.sleep(2)
