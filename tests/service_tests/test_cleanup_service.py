import os

from app.services import cleanup_service



def test_get_cleanup_targets_windows_includes_selected_groups(monkeypatch):
    monkeypatch.setattr(cleanup_service.os, "name", "nt", raising=False) # simulate windows 
    monkeypatch.setenv("LOCALAPPDATA", r"C:\Users\u\AppData\Local")
    monkeypatch.setenv("APPDATA", r"C:\Users\u\AppData\Roaming")
    monkeypatch.setenv("WINDIR", r"C:\Windows")
    monkeypatch.setenv("TEMP", r"C:\TempA")
    monkeypatch.setenv("TMP", r"C:\TempB")

    monkeypatch.setattr(cleanup_service.os.path, "exists", lambda p: p == "C:\\")

    targets = cleanup_service.get_cleanup_targets(
        include_temp=True,
        include_recycle=True,
        include_app_caches=True,
        include_logs=True,
    )

    labels = [label for label, _ in targets]
    assert labels.count("Temp") >= 2
    assert "App Caches" in labels
    assert "Logs" in labels
    assert "Recycle Bin" in labels

def test_get_cleanup_targets_non_windows_returns_empty(monkeypatch):
    monkeypatch.setattr(cleanup_service.os, "name", "posix", raising=False) # simulate non-windows
    targets = cleanup_service.get_cleanup_targets(True, True, True, True)

    assert targets == []

def test_scan_cleanup_targets_sorted_orders_by_size_desc(tmp_path): 
    root = tmp_path / "scan"
    root.mkdir()
    small = root / "small.bin"
    big = root / "big.bin"
    small.write_bytes(b"a" * 10)
    big.write_bytes(b"b" * 100)

    targets = [("Temp", str(root))]
    rows = cleanup_service.scan_cleanup_targets_sorted(targets)

    assert len(rows) == 2
    assert rows[0]["name"] == "big.bin"
    assert rows[1]["name"] == "small.bin"


def test_clean_cleanup_entries_deletes_and_reports_progress(tmp_path):
    file_a = tmp_path / "a.tmp"
    file_b = tmp_path / "b.tmp"
    file_a.write_bytes(b"x" * 5)
    file_b.write_bytes(b"y" * 7)

    seen_progress = []

    entries = [
        {"path": str(file_a), "row": 1, "size": 5},
        {"path": str(file_b), "row": 2, "size": 7},
    ]

    removed, size_deleted, rows_to_delete, failed_entries = cleanup_service.clean_cleanup_entries(
        entries,
        progress_callback=lambda current, total: seen_progress.append((current, total)),
    )

    assert removed == 2
    assert size_deleted == 12
    assert rows_to_delete == [2, 1]
    assert failed_entries == []
    assert seen_progress == [(1, 2), (2, 2)]
    assert not os.path.exists(file_a)
    assert not os.path.exists(file_b)


def test_clean_cleanup_entries_skips_missing_files(tmp_path):
    missing = tmp_path / "does_not_exist.tmp"
    entries = [{"path": str(missing), "row": 4, "size": 99}]

    removed, size_deleted, rows_to_delete, failed_entries = cleanup_service.clean_cleanup_entries(entries)

    assert removed == 0
    assert size_deleted == 0
    assert rows_to_delete == []
    assert len(failed_entries) == 1
    assert failed_entries[0]["path"] == str(missing)


def test_clean_cleanup_entries_reports_locked_files(tmp_path, monkeypatch):
    file_a = tmp_path / "locked.tmp"
    file_b = tmp_path / "open.tmp"
    file_a.write_bytes(b"x" * 5)
    file_b.write_bytes(b"y" * 7)

    entries = [
        {"path": str(file_a), "row": 1, "size": 5},
        {"path": str(file_b), "row": 2, "size": 7},
    ]

    original_remove = cleanup_service.os.remove

    def fake_remove(path):
        if path == str(file_b):
            raise PermissionError("file is in use")
        return original_remove(path)

    monkeypatch.setattr(cleanup_service.os, "remove", fake_remove)

    removed, size_deleted, rows_to_delete, failed_entries = cleanup_service.clean_cleanup_entries(entries)

    assert removed == 1
    assert size_deleted == 5
    assert rows_to_delete == [1]
    assert len(failed_entries) == 1
    assert failed_entries[0]["path"] == str(file_b)
    assert not os.path.exists(file_a)
    assert os.path.exists(file_b)

    