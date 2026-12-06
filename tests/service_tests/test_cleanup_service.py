import os
import struct
import sys
import time

import pytest

from app.services import cleanup_service

OLD = time.time() - 3 * 86400


def make_file(path, data=b"x", age=OLD):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    os.utime(path, (age, age))
    return path


def test_cleanup_never_lists_or_deletes_the_running_packaged_runtime(tmp_path, monkeypatch):
    root = tmp_path / "temp"
    runtime = make_file(root / "_MEI-active" / "pywintypes313.dll", b"needed by running app")
    make_file(root / "old.tmp", b"old")
    monkeypatch.setattr(sys, "_MEIPASS", str(root / "_MEI-active"), raising=False)
    rows = cleanup_service.scan_cleanup_targets([("Temp", str(root))])
    assert [row["name"] for row in rows] == ["old.tmp"]
    result = cleanup_service.clean_cleanup_entries([{"path": str(runtime), "row": 0, "size": 21}])
    assert result[0] == 0
    assert runtime.exists()
    assert "running application" in result[3][0]["error"]


def test_get_cleanup_targets_windows_includes_selected_groups(monkeypatch):
    monkeypatch.setattr(cleanup_service.os, "name", "nt", raising=False)
    monkeypatch.setenv("LOCALAPPDATA", r"C:\Users\u\AppData\Local")
    monkeypatch.setenv("APPDATA", r"C:\Users\u\AppData\Roaming")
    monkeypatch.setenv("WINDIR", r"C:\Windows")
    monkeypatch.setenv("TEMP", r"C:\TempA")
    monkeypatch.setenv("TMP", r"C:\TempB")
    monkeypatch.setattr(cleanup_service.os.path, "exists", lambda p: p == "C:\\")

    targets = cleanup_service.get_cleanup_targets(True, True, True, True)
    labels = [label for label, _ in targets]
    paths = [path for _, path in targets]
    assert labels.count("Temp") >= 2
    assert "App Caches" in labels and "Logs" in labels and "Recycle Bin" in labels
    # Recent files are a Quick Access list, not logs, and are never offered for deletion.
    assert not any("Recent" in path for path in paths)
    # App caches are real caches, not a second copy of the Temp folder.
    assert all("D3DSCache" in p or "Cache" in p for label, p in targets if label == "App Caches")


def test_get_cleanup_targets_non_windows_returns_empty(monkeypatch):
    monkeypatch.setattr(cleanup_service.os, "name", "posix", raising=False)
    assert cleanup_service.get_cleanup_targets(True, True, True, True) == []


def test_scan_sorts_by_size_and_reports_progress(tmp_path):
    root = tmp_path / "scan"
    make_file(root / "small.bin", b"a" * 10)
    make_file(root / "nested" / "big.bin", b"b" * 100)
    seen = []
    rows = cleanup_service.scan_cleanup_targets_sorted([("Temp", str(root))],
                                                       progress_callback=lambda n, size: seen.append((n, size)))
    assert [row["name"] for row in rows] == ["big.bin", "small.bin"]
    assert seen[-1] == (2, 110)
    assert all(isinstance(row["mtime"], float) for row in rows)


def test_scan_skips_files_changed_in_the_last_hour(tmp_path):
    root = tmp_path / "scan"
    make_file(root / "old.tmp")
    make_file(root / "busy.tmp", age=time.time())
    rows = cleanup_service.scan_cleanup_targets([("Temp", str(root))])
    assert [row["name"] for row in rows] == ["old.tmp"]
    rows = cleanup_service.scan_cleanup_targets([("Temp", str(root))], min_age_seconds=0)
    assert sorted(row["name"] for row in rows) == ["busy.tmp", "old.tmp"]


def test_scan_counts_overlapping_targets_once(tmp_path):
    root = tmp_path / "temp"
    make_file(root / "inner" / "a.tmp", b"a" * 5)
    rows = cleanup_service.scan_cleanup_targets([("Temp", str(root)), ("App Caches", str(root / "inner"))])
    assert len(rows) == 1


@pytest.mark.skipif(not hasattr(os, "symlink"), reason="needs symlinks")
def test_scan_never_follows_links_out_of_the_cleanup_folder(tmp_path):
    outside = tmp_path / "documents"
    make_file(outside / "precious.docx")
    root = tmp_path / "temp"
    make_file(root / "old.tmp")
    try:
        os.symlink(outside, root / "link", target_is_directory=True)
        os.symlink(outside / "precious.docx", root / "file-link.docx")
    except OSError:
        pytest.skip("symlinks not allowed here")
    rows = cleanup_service.scan_cleanup_targets([("Temp", str(root))])
    assert [row["name"] for row in rows] == ["old.tmp"]


def test_scan_cancel_stops_early(tmp_path):
    root = tmp_path / "scan"
    for index in range(5):
        make_file(root / f"{index}.tmp")
    assert cleanup_service.scan_cleanup_targets([("Temp", str(root))], cancel_check=lambda: True) == []


def write_info_v2(path, original, size):
    name = (original + "\x00").encode("utf-16-le")
    filetime = int((OLD * 10_000_000) + cleanup_service.FILETIME_EPOCH_OFFSET)
    path.write_bytes(struct.pack("<qqqi", 2, size, filetime, len(name) // 2) + name)


def test_recycle_bin_items_show_original_name_and_delete_both_halves(tmp_path):
    bin_root = tmp_path / "$Recycle.Bin"
    user = bin_root / "S-1-5-21-1"
    make_file(user / "$RABC123.txt", b"z" * 40)
    write_info_v2(user / "$IABC123.txt", r"C:\Users\u\Desktop\notes.txt", 40)
    folder = user / "$RDEF456"
    make_file(folder / "a.bin", b"a" * 10)
    make_file(folder / "sub" / "b.bin", b"b" * 15)
    write_info_v2(user / "$IDEF456", r"C:\Users\u\Desktop\Old Project", 25)

    rows = cleanup_service.scan_cleanup_targets_sorted([("Recycle Bin", str(bin_root))])
    assert [(row["name"], row["size"]) for row in rows] == [("notes.txt", 40), ("Old Project\\", 25)]
    assert rows[0]["original"].endswith("notes.txt")
    assert abs(rows[0]["mtime"] - OLD) < 2

    entries = [dict(row, row=index) for index, row in enumerate(rows)]
    removed, freed, done_rows, failed = cleanup_service.clean_cleanup_entries(entries, allowed_roots=[str(bin_root)])
    assert (removed, freed, failed) == (2, 65, [])
    assert sorted(done_rows) == [0, 1]
    assert os.listdir(user) == []


def test_clean_deletes_and_reports_progress(tmp_path):
    file_a = make_file(tmp_path / "a.tmp", b"x" * 5)
    file_b = make_file(tmp_path / "b.tmp", b"y" * 7)
    seen = []
    removed, size_deleted, rows, failed = cleanup_service.clean_cleanup_entries(
        [{"path": str(file_a), "row": 1, "size": 5}, {"path": str(file_b), "row": 2, "size": 7}],
        progress_callback=lambda current, total: seen.append((current, total)),
    )
    assert (removed, size_deleted, rows, failed) == (2, 12, [2, 1], [])
    assert seen == [(1, 2), (2, 2)]
    assert not file_a.exists() and not file_b.exists()


def test_clean_reports_freed_space_from_the_file_now_not_the_scan(tmp_path):
    path = make_file(tmp_path / "grew.tmp", b"x" * 50)
    _removed, size_deleted, _rows, _failed = cleanup_service.clean_cleanup_entries(
        [{"path": str(path), "row": 0, "size": 5}])
    assert size_deleted == 50


def test_clean_skips_files_changed_since_the_scan(tmp_path):
    path = make_file(tmp_path / "busy.tmp")
    entry = {"path": str(path), "row": 0, "size": 1, "check_mtime": OLD - 600}
    removed, _size, _rows, failed = cleanup_service.clean_cleanup_entries([entry])
    assert removed == 0 and path.exists()
    assert failed[0]["error"] == "Changed since the scan"


def test_clean_refuses_paths_outside_the_scanned_folders(tmp_path):
    root = tmp_path / "temp"
    root.mkdir()
    outside = make_file(tmp_path / "documents" / "keep.docx")
    removed, _size, _rows, failed = cleanup_service.clean_cleanup_entries(
        [{"path": str(outside), "row": 0, "size": 1}, {"path": str(root), "row": 1, "size": 0}],
        allowed_roots=[str(root)])
    assert removed == 0 and outside.exists() and root.exists()
    assert {entry["error"] for entry in failed} == {"Outside the cleanup folders"}


def test_clean_never_deletes_a_folder_listed_as_a_file(tmp_path):
    folder = tmp_path / "temp" / "dir"
    make_file(folder / "inside.tmp")
    removed, _size, _rows, failed = cleanup_service.clean_cleanup_entries([{"path": str(folder), "row": 0, "size": 1}])
    assert removed == 0 and folder.exists() and failed


def test_clean_skips_missing_files(tmp_path):
    missing = tmp_path / "does_not_exist.tmp"
    removed, size_deleted, rows, failed = cleanup_service.clean_cleanup_entries(
        [{"path": str(missing), "row": 4, "size": 99}])
    assert (removed, size_deleted, rows) == (0, 0, [])
    assert failed[0]["path"] == str(missing)


def test_clean_reports_locked_files(tmp_path, monkeypatch):
    file_a = make_file(tmp_path / "locked.tmp", b"x" * 5)
    file_b = make_file(tmp_path / "open.tmp", b"y" * 7)
    original_remove = cleanup_service.os.remove

    def fake_remove(path):
        if path == str(file_b):
            raise PermissionError("file is in use")
        return original_remove(path)

    monkeypatch.setattr(cleanup_service.os, "remove", fake_remove)
    removed, size_deleted, rows, failed = cleanup_service.clean_cleanup_entries(
        [{"path": str(file_a), "row": 1, "size": 5}, {"path": str(file_b), "row": 2, "size": 7}])
    assert (removed, size_deleted, rows) == (1, 5, [1])
    assert failed[0]["path"] == str(file_b)
    assert not file_a.exists() and file_b.exists()


def test_safe_datetime_never_raises():
    assert cleanup_service.safe_datetime(0).year in (1969, 1970)
    assert cleanup_service.safe_datetime(-1e20).year == 1970
    assert cleanup_service.safe_datetime(OLD).year >= 2024
