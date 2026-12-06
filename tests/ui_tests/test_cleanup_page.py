import os
import time
from types import SimpleNamespace

import pytest
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QMainWindow, QMessageBox

from app.pages import cleanup_page
from app.pages.cleanup_page import CleanupPage
from ui.form_ui import Ui_MainWindow

OLD = time.time() - 3 * 86400


def make_file(path, data=b"x"):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    os.utime(path, (OLD, OLD))
    return path


@pytest.fixture
def page(qtbot, tmp_path, monkeypatch):
    window = QMainWindow()
    ui = Ui_MainWindow()
    ui.setupUi(window)
    qtbot.addWidget(window)
    root = tmp_path / "Temp"
    make_file(root / "big.tmp", b"b" * 300)
    make_file(root / "nested" / "small.log", b"s" * 20)
    monkeypatch.setattr(cleanup_page, "get_cleanup_targets", lambda **_kw: [("Temp", str(root))])
    monkeypatch.setattr(cleanup_page, "save_cleanup_scan", lambda *_a: 7)
    monkeypatch.setattr(cleanup_page, "update_cleanup_deleted", lambda *_a: None)
    monkeypatch.setattr(QMessageBox, "question", lambda *_a, **_k: QMessageBox.StandardButton.Yes)
    monkeypatch.setattr(QMessageBox, "warning", lambda *_a, **_k: None)
    created = CleanupPage(ui)
    window.show()
    created.root = root
    yield created
    created.shutdown()


def scan(page, qtbot):
    page.ui.temp_files_option.setChecked(True)
    page.on_scan_clicked()
    assert page.scanning
    qtbot.waitUntil(lambda: page.scan_thread is None, timeout=5000)


def test_scan_finishes_and_lets_you_clean(page, qtbot):
    scan(page, qtbot)
    assert not page.scanning
    assert not page.ui.scan_clean_progress.isVisible()
    assert page.ui.scan_button.text() == "Scan" and page.ui.scan_button.isEnabled()
    assert page.results_model.rowCount() == 2
    assert "Found 320 B in 2 files" in page.ui.status_text.text()
    assert not page.ui.clean_button.isEnabled()  # nothing selected yet
    page.select_all_items()
    assert page.ui.clean_button.isEnabled()
    assert "2 items selected, 320 B" in page.selection_label.text()

    page.on_clean_clicked()
    qtbot.waitUntil(lambda: page.clean_thread is None, timeout=5000)
    assert not page.cleaning
    assert page.results_model.rowCount() == 0
    assert not (page.root / "big.tmp").exists()
    assert "Cleaned 2 items and freed 320 B" in page.ui.status_text.text()


def test_scan_ends_cleanly_when_saving_history_fails(page, qtbot, monkeypatch):
    def broken(*_args):
        raise RuntimeError("database is locked")
    monkeypatch.setattr(cleanup_page, "save_cleanup_scan", broken)
    scan(page, qtbot)
    assert not page.scanning and not page.ui.scan_clean_progress.isVisible()
    assert page.ui.scan_button.text() == "Scan"
    page.select_all_items()
    assert page.ui.clean_button.isEnabled()


def test_scan_ends_cleanly_when_a_result_is_malformed(page, qtbot, monkeypatch):
    real = cleanup_page.scan_cleanup_targets_sorted

    def with_bad_row(*args, **kwargs):
        return real(*args, **kwargs) + [{"name": "odd", "path": "x", "size": "not a number", "modified": None}]
    monkeypatch.setattr(cleanup_page, "scan_cleanup_targets_sorted", with_bad_row)
    scan(page, qtbot)
    assert not page.scanning and page.results_model.rowCount() == 2
    assert "Found 320 B in 2 files" in page.ui.status_text.text()
    assert page.ui.scan_button.isEnabled()


def test_cancel_with_no_running_scan_resets_the_page(page):
    page.scanning = True
    page.ui.scan_clean_progress.setVisible(True)
    page.cancel_scan()
    assert not page.scanning
    assert page.ui.scan_button.text() == "Scan" and page.ui.scan_button.isEnabled()
    assert not page.ui.scan_clean_progress.isVisible()


def test_cancel_scan_asks_the_worker_to_stop(page):
    page.scanning = True
    page.scan_worker = SimpleNamespace(cancel_requested=False, cancel=lambda: setattr(page.scan_worker, "cancel_requested", True))
    page.cancel_scan()
    assert page.scan_worker.cancel_requested
    assert page.ui.scan_button.text() == "Cancelling…" and not page.ui.scan_button.isEnabled()


def test_files_that_could_not_be_deleted_stay_listed_with_the_reason(page, qtbot, monkeypatch):
    scan(page, qtbot)
    locked = str(page.root / "big.tmp")
    page.select_all_items()
    rows = page.selected_source_rows()
    page.cleaning = True
    done = [page.entry_for_row(r)["row"] for r in rows if page.entry_for_row(r)["path"] != locked]
    page.on_cleanup_finished(1, 20, done, [{"path": locked, "error": "File could not be deleted"}])
    assert page.results_model.rowCount() == 1
    tip = page.results_model.data(page.results_model.index(0, 0), Qt.ItemDataRole.ToolTipRole)
    assert tip.startswith("Skipped (File could not be deleted)")
    assert "1 file skipped" in page.ui.status_text.text()
    assert not page.cleaning and page.ui.scan_button.isEnabled()


def test_target_choices_are_remembered(page, qtbot):
    page.ui.recycle_bin_option.setChecked(True)
    page.ui.temp_files_option.setChecked(False)
    page.ui.recycle_bin_option.setChecked(False)
    page.ui.log_files_option.setChecked(True)
    page.ui.recycle_bin_option.setChecked(True)
    assert set(page.settings.value(page.TARGETS_SETTINGS_KEY).split(",")) == {"recycle", "logs"}


def test_no_targets_warns_instead_of_scanning(page, monkeypatch):
    monkeypatch.setattr(cleanup_page, "get_cleanup_targets", lambda **_kw: [])
    page.run_scan()
    assert not page.scanning and page.scan_thread is None


def test_header_click_toggles_sort(page):
    page.on_header_clicked(1)
    assert page.current_sort_order.name == "AscendingOrder"
    page.on_header_clicked(0)
    assert page.current_sort_column == 0 and page.current_sort_order.name == "DescendingOrder"


class Status:
    def __init__(self):
        self.messages = []

    def showMessage(self, message, _timeout):
        self.messages.append(message)


class Label:
    def setText(self, text):
        self.text = text


@pytest.mark.parametrize("visible,minimized", [(True, False), (False, False), (True, True)])
def test_cleanup_completion_is_inline_in_every_window_state(monkeypatch, visible, minimized):
    status = Status()
    window = SimpleNamespace(isVisible=lambda: visible, isMinimized=lambda: minimized, statusBar=lambda: status)
    page = CleanupPage.__new__(CleanupPage)
    page.ui = SimpleNamespace(resultsTable=SimpleNamespace(window=lambda: window), status_text=Label())
    monkeypatch.setattr(QMessageBox, "information", lambda *_args: pytest.fail("Completion must not open a dialog"))
    page.notify_cleanup_completed(3, 2048)
    assert "Items cleaned: 3" in page.last_cleanup_message
    assert "Space freed: 2.00 KB" in status.messages[0]
    assert "Cleaned 3 items" in page.ui.status_text.text


def test_cleanup_completion_with_no_window_never_opens_a_fallback_dialog(monkeypatch):
    page = CleanupPage.__new__(CleanupPage)

    def broken_window():
        raise RuntimeError("window unavailable")
    page.ui = SimpleNamespace(resultsTable=SimpleNamespace(window=broken_window), status_text=Label())
    monkeypatch.setattr(QMessageBox, "information", lambda *_args: pytest.fail("No fallback popups allowed"))
    page.notify_cleanup_completed(2, 2048, failed_entries=[{"path": "locked.tmp"}])
    assert "Files skipped: 1" in page.last_cleanup_message
    assert "1 file skipped" in page.ui.status_text.text


def test_size_text_thresholds():
    assert cleanup_page.size_text(512) == "512 B"
    assert cleanup_page.size_text(2048) == "2.00 KB"
    assert cleanup_page.size_text(5 * 1024 ** 2) == "5.00 MB"
    assert cleanup_page.size_text(3 * 1024 ** 3) == "3.00 GB"


def test_fifty_thousand_results_load_select_sort_and_shrink_quickly(page, qtbot):
    now = time.time()
    results = [{"name": f"f{i}.tmp", "path": f"/x/d{i % 300}/f{i}.tmp", "size": (i * 7919) % 10 ** 7,
                "mtime": now - i, "category": ("Temp", "Logs", "App Caches")[i % 3]} for i in range(50000)]
    rows = cleanup_page.build_rows(results)
    page.scanning = True
    started = time.perf_counter()
    page.on_scan_finished(rows)
    page.select_all_items()
    page.update_selection_summary()
    page.on_header_clicked(0)
    page.select_all_items()
    selected = page.selected_source_rows()
    page.cleaning = True
    page.on_cleanup_finished(25000, 0, [page.entry_for_row(r)["row"] for r in selected[:25000]], [])
    elapsed = time.perf_counter() - started
    assert page.results_model.rowCount() == 25000
    assert not page.scanning and not page.cleaning
    assert elapsed < 5, elapsed
