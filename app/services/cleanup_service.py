# app/services/cleanup_service.py
# Finds and removes files that Windows and apps no longer need.
#
# Safety rules, applied on both scan and clean:
# - Only files inside the known cleanup folders are touched.
# - Links and junctions are never followed or deleted, so a link inside Temp can't
#   point the cleaner at real files elsewhere.
# - Files changed in the last hour are left alone because an app is probably still using them.
# - A file that changed after the scan is skipped instead of deleted.
# - The running SeeSyst bundle (extracted into Temp by the one-file build) is never listed.
import ntpath
import os
import shutil
import stat
import string
import struct
import sys
import time
from datetime import datetime

RECENT_SECONDS = 3600  # files changed in the last hour are probably still in use
REPARSE_POINT = getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400)
READ_ONLY = getattr(stat, "FILE_ATTRIBUTE_READONLY", 0x1)
FILETIME_EPOCH_OFFSET = 116444736000000000  # 100 ns ticks between 1601-01-01 and 1970-01-01

CATEGORY_HELP = {
    "Temp": "Temporary files that apps and Windows leave behind.",
    "Recycle Bin": "Items you already deleted. Removing them here is permanent.",
    "App Caches": "Browser and graphics shader caches. Games may stutter briefly the first time while shaders rebuild.",
    "Logs": "Crash dumps, error reports and old log files.",
}

_bundle_cache = {"key": None, "roots": ()}


def _norm(path):
    return os.path.normcase(os.path.normpath(path))


def _bundle_roots():
    root = getattr(sys, "_MEIPASS", None)
    if not root:
        return ()
    if _bundle_cache["key"] != root:
        roots = {_norm(os.path.abspath(root))}
        try:
            roots.add(_norm(os.path.realpath(root)))
        except (OSError, ValueError):
            pass
        _bundle_cache["key"] = root
        _bundle_cache["roots"] = tuple(roots)
    return _bundle_cache["roots"]


def _is_within(path, root):
    """True when the normalised path is root or inside it."""
    return path == root or path.startswith(root.rstrip("\\/") + os.sep)


def is_running_bundle_file(path, resolve=True):
    """resolve=False skips the per-file realpath; the scanner already walks resolved roots."""
    roots = _bundle_roots()
    if not roots:
        return False
    try:
        candidates = {_norm(os.path.abspath(path))}
        if resolve and not any(_is_within(candidate, root) for candidate in candidates for root in roots):
            candidates.add(_norm(os.path.realpath(path)))
        return any(_is_within(candidate, root) for candidate in candidates for root in roots)
    except (OSError, ValueError):
        return False


def system_drive():
    if os.name == "nt":
        return os.environ.get("SystemDrive", "C:").rstrip("\\/") + "\\"
    return "/"


def get_disk_usage(path=None):
    usage = shutil.disk_usage(path or system_drive())
    return {"total": usage.total, "used": usage.used, "free": usage.free}


def get_cleanup_targets(include_temp, include_recycle, include_app_caches, include_logs):
    targets = []
    seen_paths = set()

    def add_target(label, path):
        if not path:
            return
        norm = _norm(path)
        if norm in seen_paths:
            return
        seen_paths.add(norm)
        targets.append((label, path))

    if os.name != "nt":  # windows only
        return targets

    local_app_data = os.environ.get("LOCALAPPDATA", "")
    windows_dir = os.environ.get("WINDIR", "C:\\Windows")

    def local(*parts):
        return os.path.join(local_app_data, *parts) if local_app_data else ""

    if include_temp:
        for path in (os.environ.get("TEMP", ""), os.environ.get("TMP", ""), local("Temp"),
                     os.path.join(windows_dir, "Temp")):
            add_target("Temp", path)

    if include_app_caches:
        for parts in (("Microsoft", "Windows", "INetCache"), ("D3DSCache",), ("NVIDIA", "DXCache"),
                      ("NVIDIA", "GLCache"), ("AMD", "DxCache"), ("AMD", "DxcCache"), ("AMD", "GLCache"),
                      ("Intel", "ShaderCache")):
            add_target("App Caches", local(*parts))

    if include_logs:
        for parts in (("CrashDumps",), ("Microsoft", "Windows", "WER"), ("Logs",)):
            add_target("Logs", local(*parts))

    if include_recycle:
        for drive in string.ascii_uppercase:
            drive_root = f"{drive}:\\"
            if os.path.exists(drive_root):
                add_target("Recycle Bin", os.path.join(drive_root, "$Recycle.Bin"))
    return targets


def _is_link(entry_or_stat):
    """Symlinks and junctions (reparse points) are never followed or removed."""
    st = entry_or_stat
    if hasattr(entry_or_stat, "is_symlink"):
        if entry_or_stat.is_symlink():
            return True
        is_junction = getattr(entry_or_stat, "is_junction", None)
        if is_junction is not None and is_junction():
            return True
        st = entry_or_stat.stat(follow_symlinks=False)
    if stat.S_ISLNK(st.st_mode):
        return True
    return bool(getattr(st, "st_file_attributes", 0) & REPARSE_POINT)


def _walk_files(root, cancel_check=None):
    """Yield (DirEntry, stat) for every regular file under root without following links."""
    stack = [root]
    while stack:
        if cancel_check and cancel_check():
            return
        folder = stack.pop()
        try:
            iterator = os.scandir(folder)
        except OSError:
            continue
        with iterator:
            for entry in iterator:
                try:
                    if _is_link(entry):
                        continue
                    if entry.is_dir(follow_symlinks=False):
                        if not is_running_bundle_file(entry.path, resolve=False):
                            stack.append(entry.path)
                        continue
                    if entry.is_file(follow_symlinks=False):
                        yield entry, entry.stat(follow_symlinks=False)
                except OSError:
                    continue


def _tree_size(path, cancel_check=None):
    total = 0
    for _entry, st in _walk_files(path, cancel_check):
        total += st.st_size
    return total


def safe_datetime(timestamp):
    try:
        return datetime.fromtimestamp(timestamp)
    except (OSError, OverflowError, ValueError):
        return datetime.fromtimestamp(0) if timestamp >= 0 else datetime(1970, 1, 1)


def read_recycle_info(path):
    """Return (original_path, deleted_epoch) from a Recycle Bin $I file, or (None, None)."""
    try:
        with open(path, "rb") as handle:
            data = handle.read(2048)
    except OSError:
        return None, None
    if len(data) < 24:
        return None, None
    version, _size, filetime = struct.unpack_from("<qqq", data, 0)
    deleted = (filetime - FILETIME_EPOCH_OFFSET) / 10_000_000 if filetime > FILETIME_EPOCH_OFFSET else None
    try:
        if version == 1:
            raw = data[24:24 + 520]
        elif version == 2 and len(data) >= 28:
            length = struct.unpack_from("<i", data, 24)[0]
            raw = data[28:28 + max(0, length) * 2]
        else:
            return None, deleted
        name = raw.decode("utf-16-le", errors="ignore").split("\x00", 1)[0]
    except (struct.error, ValueError):
        return None, deleted
    return (name or None), deleted


def _scan_recycle_bin(root, cancel_check, seen, add):
    """One row per deleted item, named after the original file, sized by its contents."""
    try:
        users = [entry for entry in os.scandir(root) if entry.is_dir(follow_symlinks=False) and not _is_link(entry)]
    except OSError:
        return
    for user in users:
        try:
            entries = {entry.name: entry for entry in os.scandir(user.path)}
        except OSError:
            continue  # another account's bin
        for name, entry in entries.items():
            if cancel_check and cancel_check():
                return
            if not name.upper().startswith("$R"):
                continue
            try:
                if _is_link(entry):
                    continue
                st = entry.stat(follow_symlinks=False)
                is_dir = entry.is_dir(follow_symlinks=False)
                size = _tree_size(entry.path, cancel_check) if is_dir else st.st_size
            except OSError:
                continue
            info = entries.get("$I" + name[2:])
            original, deleted = read_recycle_info(info.path) if info is not None else (None, None)
            extra = [info.path] if info is not None else []
            display = ntpath.basename(original.rstrip("\\/")) if original else name
            add({
                "name": display + ("\\" if is_dir else ""),
                "path": entry.path,
                "size": size,
                "mtime": deleted or st.st_mtime,
                "check_mtime": st.st_mtime,
                "category": "Recycle Bin",
                "is_dir": is_dir,
                "extra_paths": extra,
                "original": original or "",
            }, seen)


def scan_cleanup_targets(targets, cancel_check=None, progress_callback=None, min_age_seconds=RECENT_SECONDS):
    results = []
    seen = set()
    state = {"bytes": 0}
    newest_allowed = time.time() - max(0, min_age_seconds or 0)

    def add(item, seen_paths):
        key = _norm(item["path"])
        if key in seen_paths:
            return
        seen_paths.add(key)
        item["modified"] = safe_datetime(item["mtime"])
        results.append(item)
        state["bytes"] += item["size"]
        if progress_callback is not None:
            progress_callback(len(results), state["bytes"])

    for category, root_path in targets:
        if cancel_check and cancel_check():
            break
        if not root_path or not os.path.isdir(root_path):
            continue
        try:
            root_path = os.path.realpath(root_path)  # long names, so bundle checks match
        except (OSError, ValueError):
            pass
        if category == "Recycle Bin":
            _scan_recycle_bin(root_path, cancel_check, seen, add)
            continue
        for entry, st in _walk_files(root_path, cancel_check):
            if st.st_mtime > newest_allowed:
                continue
            if is_running_bundle_file(entry.path, resolve=False):
                continue
            add({
                "name": entry.name,
                "path": entry.path,
                "size": st.st_size,
                "mtime": st.st_mtime,
                "check_mtime": st.st_mtime,
                "category": category,
                "is_dir": False,
                "extra_paths": [],
            }, seen)
    return results


def scan_cleanup_targets_sorted(targets, cancel_check=None, progress_callback=None, min_age_seconds=RECENT_SECONDS):
    results = scan_cleanup_targets(targets, cancel_check=cancel_check, progress_callback=progress_callback,
                                   min_age_seconds=min_age_seconds)
    results.sort(key=lambda item: item["size"], reverse=True)
    return results


def _root_forms(allowed_roots):
    if allowed_roots is None:
        return None
    forms = set()
    for root in allowed_roots:
        if not root:
            continue
        forms.add(_norm(os.path.abspath(root)))
        try:
            forms.add(_norm(os.path.realpath(root)))
        except (OSError, ValueError):
            pass
    return forms


def _inside_allowed(path, root_forms):
    """root_forms=None means no restriction. A root folder itself is never deleted."""
    if root_forms is None:
        return True
    norm = _norm(os.path.abspath(path))
    return any(norm != root and _is_within(norm, root) for root in root_forms)


def _remove_file(path):
    try:
        os.remove(path)
    except PermissionError:
        # Read-only files refuse a plain delete; clear the flag and try once more.
        st = os.lstat(path)
        if os.name == "nt" and not getattr(st, "st_file_attributes", 0) & READ_ONLY:
            raise
        os.chmod(path, stat.S_IWRITE | stat.S_IREAD)
        os.remove(path)


def _remove_tree(path):
    """Delete a folder without following links. Returns (bytes removed, fully removed)."""
    removed = 0
    for entry, st in list(_walk_files(path)):
        try:
            _remove_file(entry.path)
            removed += st.st_size
        except OSError:
            pass
    for base, folders, _files in os.walk(path, topdown=False):
        for folder in folders:
            try:
                os.rmdir(os.path.join(base, folder))
            except OSError:
                pass
    try:
        os.rmdir(path)
    except OSError:
        return removed, False
    return removed, True


def clean_cleanup_entries(entries, progress_callback=None, cancel_check=None, allowed_roots=None):
    removed = 0
    size_deleted = 0
    rows_to_delete = []
    failed_entries = []

    ordered_entries = sorted(entries, key=lambda item: int(item.get("row", -1)), reverse=True)
    total = len(ordered_entries)
    root_forms = _root_forms(allowed_roots)

    def fail(entry, error):
        failed_entries.append({"row": entry.get("row"), "path": entry.get("path", ""),
                               "size": int(entry.get("size", 0) or 0), "error": error})

    for index, entry in enumerate(ordered_entries):
        if cancel_check and cancel_check():
            break
        if progress_callback is not None:
            progress_callback(index + 1, total)

        path = entry.get("path", "")
        if not path:
            continue
        if is_running_bundle_file(path):
            fail(entry, "The running application uses this file")
            continue
        if not _inside_allowed(path, root_forms):
            fail(entry, "Outside the cleanup folders")
            continue
        try:
            st = os.lstat(path)
        except OSError:
            fail(entry, "File was not available for deletion")
            continue
        if _is_link(st):
            fail(entry, "Links are never removed")
            continue
        scanned_mtime = entry.get("check_mtime")
        if scanned_mtime is not None and st.st_mtime > float(scanned_mtime) + 2:
            fail(entry, "Changed since the scan")
            continue
        try:
            if stat.S_ISDIR(st.st_mode):
                if not entry.get("is_dir"):
                    fail(entry, "File was not available for deletion")
                    continue
                freed, complete = _remove_tree(path)
                if not complete:
                    size_deleted += freed
                    fail(entry, "Some files in this folder could not be deleted")
                    continue
            elif stat.S_ISREG(st.st_mode):
                _remove_file(path)
                freed = st.st_size
            else:
                fail(entry, "File was not available for deletion")
                continue
        except (OSError, TypeError, ValueError):
            fail(entry, "File could not be deleted")
            continue
        for extra in entry.get("extra_paths") or []:
            try:
                if _inside_allowed(extra, root_forms):
                    _remove_file(extra)
            except OSError:
                pass
        removed += 1
        size_deleted += freed
        try:
            rows_to_delete.append(int(entry.get("row")))
        except (TypeError, ValueError):
            pass

    return removed, size_deleted, rows_to_delete, failed_entries
