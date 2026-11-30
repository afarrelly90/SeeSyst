"""Verified public GitHub release downloads and an explicitly requested handoff."""
import hashlib
import json
import os
import re
import socket
import ssl
import struct
import subprocess
import sys
import urllib.error
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import quote, urlsplit
from uuid import uuid4

from packaging.version import Version, InvalidVersion
from app.version import __version__

REPOSITORY = "afarrelly90/SeeSyst"
RELEASES_URL = f"https://github.com/{REPOSITORY}/releases"
LATEST_URL = f"https://api.github.com/repos/{REPOSITORY}/releases/latest"
MAX_DOWNLOAD = 1024 * 1024 * 1024
HEX_SHA256 = re.compile(r"^[0-9a-fA-F]{64}$")
STAGE_ID = re.compile(r"^[0-9a-f]{32}$")


@dataclass(frozen=True)
class Release:
    version: str
    tag: str
    notes: str
    asset_name: str
    asset_url: str
    size: int
    sha256: str = ""
    checksum_url: str = ""


class UpdateCancelled(Exception):
    pass


def _allowed_url(url):
    parsed = urlsplit(url)
    return (parsed.scheme == "https" and not parsed.username and not parsed.password
            and parsed.port in (None, 443) and
            parsed.hostname in ("github.com", "api.github.com", "release-assets.githubusercontent.com", "objects.githubusercontent.com"))


class GitHubRedirects(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not _allowed_url(newurl):
            raise RuntimeError("GitHub redirected the update outside its approved download hosts.")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def _connection_message(exc, url):
    """Describe the failure without exposing proxy credentials or raw URLs."""
    reason = exc.reason if isinstance(exc, urllib.error.URLError) else exc
    if isinstance(reason, ssl.SSLCertVerificationError):
        detail = "Could not verify GitHub's HTTPS certificate. Check the PC's date/time and trusted certificates, including any VPN or security-software HTTPS inspection."
    elif isinstance(reason, ssl.SSLError):
        detail = "The secure connection to GitHub failed. Check VPN, proxy, or security-software HTTPS settings."
    elif isinstance(reason, socket.gaierror):
        detail = "Could not resolve GitHub's address. Check your internet connection and DNS settings."
    elif isinstance(reason, TimeoutError):
        detail = "The GitHub request timed out. Check your connection and try again."
    elif isinstance(reason, PermissionError):
        detail = "Windows blocked SeeSyst's connection to GitHub. Check this application's firewall or security-software permissions."
    else:
        # urllib honours environment and Windows proxy settings. Report a
        # configured proxy, but never bypass it or print its address/password.
        try:
            parts = urlsplit(url)
            proxied = bool(urllib.request.getproxies().get(parts.scheme)) and not urllib.request.proxy_bypass(parts.hostname)
        except (OSError, ValueError):
            proxied = False
        if proxied:
            detail = "Could not connect to GitHub through the configured proxy. Check the proxy's connection and authentication settings."
        elif isinstance(reason, ConnectionRefusedError):
            detail = "The connection to GitHub was refused. Check this application's firewall, VPN, or proxy settings."
        elif isinstance(reason, (ConnectionResetError, ConnectionAbortedError)):
            detail = "The connection to GitHub was interrupted. Check your connection, VPN, or security software and try again."
        else:
            detail = "Could not reach GitHub. Check your connection, VPN, proxy, or this application's firewall permissions and try again."
    return detail + (" Update availability could not be checked." if url == LATEST_URL else
                     " The update download could not be completed. The installed app was not changed.")


def _read_response(response, size, url):
    try:
        return response.read(size)
    except (urllib.error.URLError, OSError) as exc:
        raise RuntimeError(_connection_message(exc, url)) from None


def https_context():
    """Use native Windows chain building and managed certificate stores.

    Keep this scoped to the updater; do not patch ssl globally or retry with
    verification disabled. urllib still applies the configured proxy rules.
    """
    if sys.platform == "win32":
        import truststore
        return truststore.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    return ssl.create_default_context()


def open_url(url, timeout=20):
    if not _allowed_url(url):
        raise ValueError("Updates must come from the configured GitHub repository over HTTPS.")
    request = urllib.request.Request(url, headers={"User-Agent": f"SeeSyst/{__version__}",
        "Accept": "application/vnd.github+json" if url == LATEST_URL else "application/octet-stream",
        "X-GitHub-Api-Version": "2022-11-28"})
    try:
        return urllib.request.build_opener(
            GitHubRedirects(), urllib.request.HTTPSHandler(context=https_context())
        ).open(request, timeout=timeout)
    except urllib.error.HTTPError as exc:
        if exc.code == 404 and url == LATEST_URL:
            exc.close()
            return None
        code = exc.code
        rate_limited = code == 429 or (code == 403 and (exc.headers or {}).get("X-RateLimit-Remaining") == "0")
        exc.close()
        if rate_limited:
            raise RuntimeError("GitHub's update-check rate limit was reached. Try again later; update availability could not be checked.") from None
        if code == 407:
            raise RuntimeError("The configured proxy requires authentication before SeeSyst can reach GitHub. Update availability could not be checked.") from None
        raise RuntimeError(f"GitHub update request failed (HTTP {code}). Try again later.") from None
    except (urllib.error.URLError, OSError) as exc:
        raise RuntimeError(_connection_message(exc, url)) from None


def pe_architecture(path):
    """Check the actual executable, including x64 apps emulated on ARM Windows."""
    with Path(path).open("rb") as stream:
        header = stream.read(64)
        if len(header) != 64 or header[:2] != b"MZ":
            raise ValueError("The update is not a Windows executable.")
        offset = struct.unpack_from("<I", header, 60)[0]
        if not 64 <= offset <= 1024 * 1024:
            raise ValueError("The update has an invalid executable header.")
        stream.seek(offset)
        signature = stream.read(6)
    if len(signature) != 6 or signature[:4] != b"PE\0\0":
        raise ValueError("The update has an invalid executable signature.")
    architecture = {0x8664: "x64", 0xAA64: "arm64", 0x14C: "x86"}.get(struct.unpack_from("<H", signature, 4)[0])
    if not architecture:
        raise ValueError("This Windows architecture is not supported by the updater.")
    return architecture


def _release_asset_url(tag, name):
    return f"https://github.com/{REPOSITORY}/releases/download/{quote(tag, safe='')}/{quote(name, safe='')}"


def parse_release(data, current_version=__version__, architecture="x64"):
    if not isinstance(data, dict) or data.get("draft") or data.get("prerelease"):
        return None
    tag = data.get("tag_name", "")
    try:
        latest = Version(tag.removeprefix("v"))
        if latest.is_prerelease or latest.is_devrelease or latest <= Version(current_version):
            return None
    except (InvalidVersion, AttributeError):
        raise ValueError("The published release has an invalid version tag.") from None
    name = f"SeeSyst-windows-{architecture}.exe"
    assets = {item.get("name"): item for item in data.get("assets", []) if isinstance(item, dict)}
    asset = assets.get(name)
    if not asset or asset.get("state") != "uploaded":
        raise ValueError(f"Release {tag} has no ready {architecture} Windows build yet.")
    expected_url = _release_asset_url(tag, name)
    if asset.get("browser_download_url") != expected_url:
        raise ValueError("The release download does not belong to the configured repository.")
    size = asset.get("size", 0)
    if not isinstance(size, int) or not 64 <= size <= MAX_DOWNLOAD:
        raise ValueError("The published executable has an invalid size.")
    digest = asset.get("digest") or ""
    sha256 = digest.removeprefix("sha256:") if digest.startswith("sha256:") else ""
    if digest and not HEX_SHA256.fullmatch(sha256):
        raise ValueError("The release has an invalid SHA-256 digest.")
    checksum = assets.get(name + ".sha256", {})
    checksum_url = checksum.get("browser_download_url", "")
    if checksum_url and checksum_url != _release_asset_url(tag, name + ".sha256"):
        raise ValueError("The checksum does not belong to the selected release.")
    if not sha256 and not checksum_url:
        raise ValueError("This release has no SHA-256 checksum and cannot be installed automatically.")
    return Release(str(latest), tag, str(data.get("body") or "")[:20000], name, expected_url, size, sha256.lower(), checksum_url)


def check_latest(current_version=__version__, architecture="x64"):
    response = open_url(LATEST_URL)
    if response is None:
        return None
    with response:
        body = _read_response(response, 2 * 1024 * 1024 + 1, LATEST_URL)
    if len(body) > 2 * 1024 * 1024:
        raise ValueError("GitHub returned oversized release metadata.")
    return parse_release(json.loads(body.decode("utf-8")), current_version, architecture)


def download_release(release, directory, architecture, progress=None, cancelled=None, create_file=None):
    """Stream a bounded file and verify both the release digest and PE architecture."""
    checksum = release.sha256
    if not checksum:
        with open_url(release.checksum_url) as response:
            text = _read_response(response, 1025, release.checksum_url).decode("ascii").strip()
        fields = text.split()
        if len(text) > 1024 or len(fields) != 2 or not HEX_SHA256.fullmatch(fields[0]) or fields[1].lstrip("*") != release.asset_name:
            raise ValueError("The release checksum file is invalid.")
        checksum = fields[0].lower()
    path = Path(directory) / "update.exe"
    create_file = create_file or (lambda destination: destination.open("xb"))
    digest, count = hashlib.sha256(), 0
    output = None
    try:
        with open_url(release.asset_url) as response, create_file(path) as output:
            while True:
                if cancelled and cancelled():
                    raise UpdateCancelled()
                chunk = _read_response(response, 1024 * 1024, release.asset_url)
                if not chunk:
                    break
                count += len(chunk)
                if count > release.size or count > MAX_DOWNLOAD:
                    raise ValueError("The download exceeded its published size.")
                output.write(chunk)
                digest.update(chunk)
                if progress:
                    progress(count, release.size)
        if count != release.size or digest.hexdigest() != checksum:
            raise ValueError("The update failed its size or SHA-256 verification. The installed app was not changed.")
        if pe_architecture(path) != architecture:
            raise ValueError("The update does not match this application's Windows architecture.")
        return path, checksum
    except Exception:
        if output is not None:
            path.unlink(missing_ok=True)
        raise


def _security_attributes():
    import pywintypes
    import win32security
    attributes = pywintypes.SECURITY_ATTRIBUTES()
    attributes.SECURITY_DESCRIPTOR = win32security.ConvertStringSecurityDescriptorToSecurityDescriptor(
        "O:BAG:BAD:P(A;OICI;FA;;;SY)(A;OICI;FA;;;BA)", win32security.SDDL_REVISION_1)
    return attributes


def verify_runtime_components():
    """Read-only packaged-build smoke check; never download or install anything."""
    import pywintypes
    import win32file
    import win32security
    from win32com.shell import shell, shellcon
    _security_attributes()
    common = shell.SHGetFolderPath(0, shellcon.CSIDL_COMMON_APPDATA, 0, 0)
    context = https_context()
    return {"frozen": bool(getattr(sys, "frozen", False)), "pywintypes": bool(pywintypes.SECURITY_ATTRIBUTES),
            "win32file": bool(win32file.CreateFile), "win32security": bool(win32security.GetNamedSecurityInfo),
            "known_folder": bool(common), "windows_trust": type(context).__module__.startswith("truststore"),
            "https_verified": context.check_hostname and context.verify_mode == ssl.CERT_REQUIRED}


def _secure_directory(path):
    import pywintypes
    import win32file
    import win32security
    try:
        win32file.CreateDirectory(str(path), _security_attributes())
    except pywintypes.error as exc:
        if getattr(exc, "winerror", None) != 183:
            raise
    if win32file.GetFileAttributes(str(path)) & 0x400:
        raise ValueError("The update staging directory must not be a reparse point.")
    descriptor = win32security.GetNamedSecurityInfo(str(path), win32security.SE_FILE_OBJECT,
        win32security.OWNER_SECURITY_INFORMATION | win32security.DACL_SECURITY_INFORMATION)
    owner = win32security.ConvertSidToStringSid(descriptor.GetSecurityDescriptorOwner())
    dacl = descriptor.GetSecurityDescriptorDacl()
    if owner != "S-1-5-32-544" or dacl is None:
        raise ValueError("The update staging directory must be administrator-owned.")
    allowed = {"S-1-5-18", "S-1-5-32-544"}
    if not descriptor.GetSecurityDescriptorControl()[0] & win32security.SE_DACL_PROTECTED:
        raise ValueError("The update staging directory must have protected permissions.")
    for index in range(dacl.GetAceCount()):
        ace = dacl.GetAce(index)
        if ace[0][0] != win32security.ACCESS_ALLOWED_ACE_TYPE or win32security.ConvertSidToStringSid(ace[2]) not in allowed:
            raise ValueError("The update staging directory has unexpected permissions.")


def _secure_file(path):
    import msvcrt
    import win32file
    handle = win32file.CreateFile(str(path), win32file.GENERIC_WRITE, 0, _security_attributes(),
                                  win32file.CREATE_NEW, win32file.FILE_ATTRIBUTE_NORMAL, None)
    descriptor = msvcrt.open_osfhandle(handle.Detach(), os.O_WRONLY | os.O_BINARY)
    return os.fdopen(descriptor, "wb")


def update_root():
    from win32com.shell import shell, shellcon
    common = Path(shell.SHGetFolderPath(0, shellcon.CSIDL_COMMON_APPDATA, 0, 0))
    root = common / "SeeSystUpdater"
    _secure_directory(root)
    return root


def stage_update(release, progress=None, cancelled=None):
    if os.name != "nt" or not getattr(sys, "frozen", False):
        raise RuntimeError("In-place updates are available in the packaged Windows app. Source checkouts are updated through Git.")
    import ctypes
    if not ctypes.windll.shell32.IsUserAnAdmin():
        raise RuntimeError("Install from the packaged SeeSyst app with its administrator permissions.")
    target = Path(sys.executable).resolve(strict=True)
    architecture = pe_architecture(target)
    directory = update_root() / uuid4().hex
    _secure_directory(directory)
    path, checksum = download_release(release, directory, architecture, progress, cancelled, _secure_file)
    script_source = Path(__file__).resolve().parents[1] / "updater" / "install.ps1"
    with _secure_file(directory / "install.ps1") as output:
        output.write(script_source.read_bytes())
    plan = {"schema": 1, "target": str(target), "parent_pid": os.getpid(), "sha256": checksum, "version": release.version}
    with _secure_file(directory / "plan.json") as output:
        output.write(json.dumps(plan).encode("utf-8"))
    return directory


def launch_installer(directory, restart_hidden=False):
    if os.name != "nt" or not getattr(sys, "frozen", False):
        raise RuntimeError("Installation is available only in the packaged Windows app.")
    import ctypes
    directory = Path(directory)
    if directory.parent != update_root() or not STAGE_ID.fullmatch(directory.name):
        raise ValueError("Invalid update staging directory.")
    _secure_directory(directory)
    if restart_hidden and not (directory / "restart-hidden").exists():
        with _secure_file(directory / "restart-hidden"):
            pass
    system = ctypes.create_unicode_buffer(32768)
    if not ctypes.windll.kernel32.GetSystemDirectoryW(system, len(system)):
        raise OSError("Could not locate Windows PowerShell.")
    powershell = Path(system.value) / "WindowsPowerShell" / "v1.0" / "powershell.exe"
    startup = subprocess.STARTUPINFO()
    startup.dwFlags |= subprocess.STARTF_USESHOWWINDOW
    startup.wShowWindow = subprocess.SW_HIDE
    environment = {key: value for key, value in os.environ.items() if not key.startswith("_PYI_") and key != "_MEIPASS2"}
    environment["PYINSTALLER_RESET_ENVIRONMENT"] = "1"
    return subprocess.Popen([str(powershell), "-NoProfile", "-NonInteractive", "-WindowStyle", "Hidden",
        "-ExecutionPolicy", "Bypass", "-File", str(directory / "install.ps1"), "-PlanPath", str(directory / "plan.json")],
        shell=False, creationflags=subprocess.CREATE_NO_WINDOW, startupinfo=startup, env=environment)


def cancel_install(directory):
    marker = Path(directory) / "cancel"
    if not marker.exists():
        with _secure_file(marker):
            pass
