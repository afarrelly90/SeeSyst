# app/services/cleanup_service.py
# service to provide cleanup functions for system maintenance
import os
import shutil
import string
import sys
import time
from datetime import datetime

SCAN_DELAY = 0.002  # delay in seconds between scanning files to allow UI to update
CLEAN_DELAY = 0.01  # delay in seconds between deleting files to allow UI to update


def is_running_bundle_file(path):
    root = getattr(sys, "_MEIPASS", None)
    if not root:
        return False
    try:
        root = os.path.normcase(os.path.realpath(root))
        target = os.path.normcase(os.path.realpath(path))
        return os.path.commonpath([root, target]) == root
    except (OSError, ValueError):
        return False

def get_disk_usage(path="/"):
    usage = shutil.disk_usage(path)
    total = usage.total
    used = usage.used
    free = usage.free
    return {"total": total, "used": used, "free": free}


def get_cleanup_targets(include_temp, include_recycle, include_app_caches, include_logs):
    targets = []
    seen_paths = set()

    def add_target(label, path):
        norm = os.path.normcase(os.path.normpath(path))
        if norm in seen_paths:
            return
        seen_paths.add(norm)
        targets.append((label, path))

    if os.name != "nt": # windows only check
        return targets

    local_app_data = os.environ.get("LOCALAPPDATA", "")
    app_data = os.environ.get("APPDATA", "")
    windows_dir = os.environ.get("WINDIR", "C:\\Windows")
    temp_dir = os.environ.get("TEMP", "")
    tmp_dir = os.environ.get("TMP", "")
    if include_temp:
        for path in (temp_dir, tmp_dir, os.path.join(windows_dir, "Temp")):
            if path:
                add_target("Temp", path)

    if include_app_caches and local_app_data:
        add_target("App Caches", os.path.join(local_app_data, "Temp"))

    if include_logs and local_app_data:
        add_target("Logs", os.path.join(local_app_data, "Logs"))
        if app_data:
            add_target("Logs", os.path.join(app_data, "Microsoft", "Windows", "Recent"))

    if include_recycle:
        for drive in string.ascii_uppercase:
            drive_root = f"{drive}:\\"
            if os.path.exists(drive_root):
                add_target("Recycle Bin", os.path.join(drive_root, "$Recycle.Bin"))
    return targets


def scan_cleanup_targets(targets, cancel_check=None):
    results = []
    for category, root_path in targets:
        if not root_path or not os.path.exists(root_path):
            continue
        for base, directories, files in os.walk(root_path):
            if is_running_bundle_file(base):
                directories[:] = []
                continue
            directories[:] = [name for name in directories if not is_running_bundle_file(os.path.join(base, name))]
            if cancel_check and cancel_check():
                return results
            for name in files:
                if cancel_check and cancel_check():
                    return results
                path = os.path.join(base, name)
                if is_running_bundle_file(path):
                    continue
                try:
                    size = os.path.getsize(path)
                    mtime = datetime.fromtimestamp(os.path.getmtime(path))
                except OSError:
                    continue
                results.append(
                    {
                        "name": name,
                        "path": path,
                        "size": size,
                        "modified": mtime,
                        "category": category,
                    }
                )

    return results


def scan_cleanup_targets_sorted(targets, cancel_check=None):
    results = scan_cleanup_targets(targets, cancel_check=cancel_check)
    results.sort(key=lambda item: item["size"], reverse=True)
    return results


def clean_cleanup_entries(entries, progress_callback=None, cancel_check=None):
    removed = 0
    size_deleted = 0
    rows_to_delete = []
    failed_entries = []

    ordered_entries = sorted(entries, key=lambda item: int(item.get("row", -1)), reverse=True)
    total = len(ordered_entries)

    for index, entry in enumerate(ordered_entries):
        if cancel_check and cancel_check():
            break
        if progress_callback is not None:
            progress_callback(index + 1, total)

        path = entry.get("path", "")
        row = entry.get("row")
        size = int(entry.get("size", 0) or 0)
        if path and is_running_bundle_file(path):
            failed_entries.append({"row": row, "path": path, "size": size, "error": "The running application uses this file"})
            continue

        try:
            if path and os.path.isfile(path):
                os.remove(path)
                removed += 1
                size_deleted += size
                rows_to_delete.append(int(row))
            elif path:
                failed_entries.append(
                    {
                        "row": row,
                        "path": path,
                        "size": size,
                        "error": "File was not available for deletion",
                    }
                )
        except (OSError, TypeError, ValueError):
            failed_entries.append(
                {
                    "row": row,
                    "path": path,
                    "size": size,
                    "error": "File could not be deleted",
                }
            )
            continue

    return removed, size_deleted, rows_to_delete, failed_entries

