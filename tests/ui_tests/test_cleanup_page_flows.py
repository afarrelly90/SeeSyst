from datetime import datetime

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QStandardItem, QStandardItemModel

from app.pages import cleanup_page
from app.pages.cleanup_page import CleanupPage


class DummyLabel:
    def __init__(self):
        self.text = ""

    def setText(self, value):
        self.text = value


class DummyButton:
    def __init__(self):
        self.enabled = True
        self.text = ""

    def setText(self, value):
        self.text = value

    def setEnabled(self, value):
        self.enabled = value


class DummyProgress:
    def __init__(self):
        self.visible = None
        self.minimum = None
        self.maximum = None
        self.value = None

    def setVisible(self, value):
        self.visible = value

    def setMinimum(self, value):
        self.minimum = value

    def setMaximum(self, value):
        self.maximum = value

    def setValue(self, value):
        self.value = value


class DummyFrame:
    def __init__(self):
        self.visible = None

    def setVisible(self, value):
        self.visible = value


class DummyOption:
    def __init__(self, checked):
        self.checked = checked

    def isChecked(self):
        return self.checked


class DummySettings:
    def __init__(self):
        self.values = {}

    def setValue(self, key, value):
        self.values[key] = value


class DummySizeItem:
    def __init__(self, value):
        self._value = value

    def data(self, _role):
        return self._value


class DummyModel:
    def __init__(self, size_values=None):
        self.appended_rows = []
        self._size_values = list(size_values or [])
        self.begin_called = 0
        self.end_called = 0
        self.removed_all = None

    def beginResetModel(self):
        self.begin_called += 1

    def endResetModel(self):
        self.end_called += 1

    def appendRow(self, row):
        self.appended_rows.append(row)

    def removeRows(self, start, count):
        self.removed_all = (start, count)
        if start == 0 and count >= len(self._size_values):
            self._size_values.clear()

    def rowCount(self):
        return len(self._size_values)

    def removeRow(self, row):
        self._size_values.pop(row)

    def item(self, row, column):
        if column == 1 and 0 <= row < len(self._size_values):
            return DummySizeItem(self._size_values[row])
        return None


class DummyWorker:
    def __init__(self, cancelled=False):
        self.cancel_requested = cancelled


class DummyThread:
    def __init__(self, running):
        self._running = running

    def isRunning(self):
        return self._running


class DummySignal:
    def __init__(self):
        self.callbacks = []

    def connect(self, callback):
        self.callbacks.append(callback)


class FakeThread:
    def __init__(self):
        self.finished = DummySignal()
        self.started = DummySignal()
        self.started_called = False

    def isRunning(self):
        return False

    def start(self):
        self.started_called = True

    def quit(self):
        return None


class FakeScanWorker:
    def __init__(self, targets):
        self.targets = targets
        self.finished = DummySignal()
        self.error = DummySignal()
        self.cancelled = False
        self.thread = None

    def moveToThread(self, thread):
        self.thread = thread

    def run(self):
        return None

    def cancel(self):
        self.cancelled = True


class DummyUi:
    def __init__(self, *, temp=False, recycle=False, cache=False, logs=False):
        self.temp_files_option = DummyOption(temp)
        self.recycle_bin_option = DummyOption(recycle)
        self.app_caches_option = DummyOption(cache)
        self.log_files_option = DummyOption(logs)

        self.status_text = DummyLabel()
        self.items_found = DummyLabel()
        self.total_size = DummyLabel()
        self.scan_button = DummyButton()
        self.clean_button = DummyButton()
        self.scan_clean_progress = DummyProgress()
        self.summary_frame = DummyFrame()


def make_page_for_flow_tests(ui=None):
    page = CleanupPage.__new__(CleanupPage)
    page.ui = ui or DummyUi()
    page.settings = DummySettings()
    page.results_model = DummyModel()
    page.results_proxy = None
    page.scan_thread = None
    page.scan_worker = None
    page.clean_thread = None
    page.clean_worker = None
    page.scanning = False
    page.cleaning = False
    page.last_scan_id = None
    page.current_sort_column = 1
    page.current_sort_order = Qt.SortOrder.DescendingOrder
    page.refresh_last_scan_text = lambda: None
    page.update_disk_usage = lambda: None
    return page


def test_run_scan_returns_immediately_when_scan_already_running():
    page = make_page_for_flow_tests()
    page.scan_thread = DummyThread(running=True)

    page.run_scan()

    assert page.scanning is False


def test_run_scan_sets_up_worker_and_thread_when_targets_present(monkeypatch):
    page = make_page_for_flow_tests(ui=DummyUi(temp=True))
    page.results_model = DummyModel(size_values=[100, 200])

    monkeypatch.setattr(cleanup_page, "QThread", FakeThread)
    monkeypatch.setattr(cleanup_page, "ScanWorker", FakeScanWorker)
    monkeypatch.setattr(cleanup_page, "get_cleanup_targets", lambda **_kwargs: ["temp", "logs"])

    page.run_scan()

    assert page.scanning is True
    assert page.ui.status_text.text == "Status: Scanning..."
    assert page.ui.scan_button.text == "Cancel Scan"
    assert page.ui.clean_button.enabled is False
    assert page.ui.scan_clean_progress.visible is True
    assert page.ui.scan_clean_progress.maximum == 0
    assert isinstance(page.scan_thread, FakeThread)
    assert isinstance(page.scan_worker, FakeScanWorker)
    assert page.scan_worker.targets == ["temp", "logs"]
    assert page.results_model.removed_all == (0, 2)
    assert page.scan_thread.started_called is True


def test_run_scan_without_targets_sets_status_and_shows_warning(monkeypatch):
    ui = DummyUi(temp=False, recycle=False, cache=False, logs=False)
    page = make_page_for_flow_tests(ui=ui)

    monkeypatch.setattr(cleanup_page, "get_cleanup_targets", lambda **_kwargs: [])

    warnings = []
    monkeypatch.setattr(
        cleanup_page.QMessageBox,
        "warning",
        lambda parent, title, msg: warnings.append((parent, title, msg)),
    )

    page.run_scan()

    assert page.ui.status_text.text == "Status: No targets selected"
    assert len(warnings) == 1
    assert warnings[0][1] == "No Targets Selected"


def test_on_scan_finished_completed_updates_summary_and_saves_scan(monkeypatch):
    page = make_page_for_flow_tests(ui=DummyUi())
    page.scan_worker = DummyWorker(cancelled=False)
    page.results_model = DummyModel()

    refresh_called = {"count": 0}
    page.refresh_last_scan_text = lambda: refresh_called.__setitem__("count", refresh_called["count"] + 1)
    disk_called = {"count": 0}
    page.update_disk_usage = lambda: disk_called.__setitem__("count", disk_called["count"] + 1)

    saved = {}
    monkeypatch.setattr(
        cleanup_page,
        "save_cleanup_scan",
        lambda ts, targets_text, items: saved.update({"targets": targets_text, "items": items}) or 99,
    )
    monkeypatch.setattr(cleanup_page, "cleanup_history_enabled", lambda: True)

    results = [
        {
            "name": "a.tmp",
            "size": 1024,
            "modified": datetime(2026, 4, 9, 12, 0),
            "category": "Temp",
            "path": r"C:\Temp\a.tmp",
        },
        {
            "name": "b.log",
            "size": 2048,
            "modified": datetime(2026, 4, 9, 13, 0),
            "category": "Logs",
            "path": r"C:\Logs\b.log",
        },
    ]

    page.on_scan_finished(results)

    assert page.scanning is False
    assert page.ui.status_text.text == "Status: Completed"
    assert page.ui.items_found.text == "Items found: 2"
    assert page.ui.total_size.text == "Total size: 3.00 KB"
    assert page.last_scan_id == 99
    assert saved == {"targets": "Logs, Temp", "items": 2}
    assert refresh_called["count"] == 1
    assert disk_called["count"] == 1
    assert page.ui.summary_frame.visible is True


def test_on_scan_finished_cancelled_sets_cancelled_status_without_save(monkeypatch):
    page = make_page_for_flow_tests(ui=DummyUi())
    page.scan_worker = DummyWorker(cancelled=True)
    page.results_model = DummyModel()

    saved = {"count": 0}
    monkeypatch.setattr(cleanup_page, "save_cleanup_scan", lambda *_args, **_kwargs: saved.__setitem__("count", saved["count"] + 1))

    page.on_scan_finished([])

    assert page.ui.status_text.text == "Status: Scan cancelled"
    assert page.ui.items_found.text == "Items found: 0"
    assert page.ui.total_size.text == "Total size: 0 B"
    assert saved["count"] == 0


def test_on_scan_finished_empty_results_shows_prompt(monkeypatch):
    page = make_page_for_flow_tests(ui=DummyUi())
    page.scan_worker = DummyWorker(cancelled=False)
    page.results_model = DummyModel()

    captured = {}
    monkeypatch.setattr(
        cleanup_page.QMessageBox,
        "information",
        lambda parent, title, message: captured.update({"parent": parent, "title": title, "message": message}),
    )

    page.on_scan_finished([])

    assert captured["title"] == "No Results Found"
    assert "no cleanup items were found" in captured["message"].lower()
    assert page.ui.status_text.text == "Status: Completed"
    assert page.ui.items_found.text == "Items found: 0"
    assert page.ui.total_size.text == "Total size: 0 B"


def test_on_scan_finished_skips_scan_history_when_logging_disabled(monkeypatch):
    page = make_page_for_flow_tests(ui=DummyUi())
    page.scan_worker = DummyWorker(cancelled=False)
    page.results_model = DummyModel()

    saved = {"count": 0}
    monkeypatch.setattr(cleanup_page, "save_cleanup_scan", lambda *_args, **_kwargs: saved.__setitem__("count", saved["count"] + 1))
    monkeypatch.setattr(cleanup_page, "cleanup_history_enabled", lambda: False)

    page.on_scan_finished(
        [
            {
                "name": "a.tmp",
                "size": 1024,
                "modified": datetime(2026, 4, 9, 12, 0),
                "category": "Temp",
                "path": r"C:\Temp\a.tmp",
            }
        ]
    )

    assert saved["count"] == 0


def test_on_cleanup_finished_updates_rows_and_persists_deleted(monkeypatch):
    page = make_page_for_flow_tests(ui=DummyUi())
    page.clean_worker = DummyWorker(cancelled=False)
    page.results_model = DummyModel(size_values=[100, 200, 300])
    page.last_scan_id = 7

    notified = {"count": 0}
    page.notify_cleanup_completed = lambda removed, size: notified.__setitem__("count", notified["count"] + 1)
    disk_called = {"count": 0}
    page.update_disk_usage = lambda: disk_called.__setitem__("count", disk_called["count"] + 1)

    persisted = {}
    monkeypatch.setattr(
        cleanup_page,
        "update_cleanup_deleted",
        lambda scan_id, removed, size: persisted.update(
            {"scan_id": scan_id, "removed": removed, "size": size}
        ),
    )
    monkeypatch.setattr(cleanup_page, "cleanup_history_enabled", lambda: True)

    page.on_cleanup_finished(removed=2, size_deleted=300, rows_to_delete=[2, 0])

    assert page.cleaning is False
    assert page.results_model.rowCount() == 1
    assert page.ui.items_found.text == "Items found: 1"
    assert page.ui.total_size.text == "Total size: 200 B"
    assert page.ui.status_text.text == "Status: Removed 2 files"
    assert page.ui.scan_button.enabled is True
    assert page.ui.clean_button.text == "Clean"
    assert page.ui.scan_clean_progress.visible is False
    assert notified["count"] == 1
    assert disk_called["count"] == 1
    assert persisted == {"scan_id": 7, "removed": 2, "size": 300}


def test_on_cleanup_finished_cancelled_skips_notify_and_disk_update(monkeypatch):
    page = make_page_for_flow_tests(ui=DummyUi())
    page.clean_worker = DummyWorker(cancelled=True)
    page.results_model = DummyModel(size_values=[100, 200])
    page.last_scan_id = 7

    notified = {"count": 0}
    page.notify_cleanup_completed = lambda removed, size: notified.__setitem__("count", notified["count"] + 1)
    disk_called = {"count": 0}
    page.update_disk_usage = lambda: disk_called.__setitem__("count", disk_called["count"] + 1)

    persisted = {"count": 0}
    monkeypatch.setattr(
        cleanup_page,
        "update_cleanup_deleted",
        lambda *_args, **_kwargs: persisted.__setitem__("count", persisted["count"] + 1),
    )
    monkeypatch.setattr(cleanup_page, "cleanup_history_enabled", lambda: True)

    page.on_cleanup_finished(removed=1, size_deleted=100, rows_to_delete=[1])

    assert page.ui.status_text.text == "Status: Cancelled — 1 file(s) removed"
    assert notified["count"] == 0
    assert disk_called["count"] == 0
    assert persisted["count"] == 1


def test_on_cleanup_finished_reports_partial_cleanup_and_keeps_remaining_rows(monkeypatch):
    page = make_page_for_flow_tests(ui=DummyUi())
    page.clean_worker = DummyWorker(cancelled=False)
    page.results_model = DummyModel(size_values=[100, 200, 300])
    page.last_scan_id = 7

    notified = {"args": None}

    def fake_notify(removed, size, failed_entries=None):
        notified["args"] = (removed, size, failed_entries)

    page.notify_cleanup_completed = fake_notify
    page.update_disk_usage = lambda: None

    persisted = {}
    monkeypatch.setattr(
        cleanup_page,
        "update_cleanup_deleted",
        lambda scan_id, removed, size: persisted.update(
            {"scan_id": scan_id, "removed": removed, "size": size}
        ),
    )
    monkeypatch.setattr(cleanup_page, "cleanup_history_enabled", lambda: True)

    failed_entries = [{"path": r"C:\Temp\locked.tmp", "row": 1, "size": 200, "error": "File could not be deleted"}]
    page.on_cleanup_finished(removed=2, size_deleted=400, rows_to_delete=[2, 0], failed_entries=failed_entries)

    assert page.results_model.rowCount() == 1
    assert page.ui.items_found.text == "Items found: 1"
    assert page.ui.total_size.text == "Total size: 200 B"
    assert page.ui.status_text.text == "Status: Removed 2 files; 1 file(s) could not be deleted"
    assert notified["args"] == (2, 400, failed_entries)
    assert persisted == {"scan_id": 7, "removed": 2, "size": 400}


def test_on_cleanup_finished_marks_failed_rows_as_skipped(monkeypatch):
    monkeypatch.setattr(cleanup_page, "update_cleanup_deleted", lambda *_args: None)
    page = make_page_for_flow_tests(ui=DummyUi())
    page.clean_worker = DummyWorker(cancelled=False)
    page.last_scan_id = 7

    model = QStandardItemModel(0, 5)
    rows = [
        ("a.tmp", 100, r"C:\Temp\a.tmp"),
        ("b.tmp", 200, r"C:\Temp\b.tmp"),
        ("c.tmp", 300, r"C:\Temp\c.tmp"),
    ]
    for name, size, path in rows:
        items = [
            QStandardItem(name),
            QStandardItem(str(size)),
            QStandardItem("09/04/2026 12:00"),
            QStandardItem("Temp"),
            QStandardItem(path),
        ]
        items[0].setToolTip(name)
        items[1].setToolTip(str(size))
        items[1].setData(size, Qt.ItemDataRole.UserRole)
        items[2].setToolTip("09/04/2026 12:00")
        items[3].setToolTip("Temp")
        items[4].setToolTip(path)
        model.appendRow(items)

    page.results_model = model
    page.notify_cleanup_completed = lambda *_args, **_kwargs: None
    page.update_disk_usage = lambda: None

    failed_entries = [{"path": r"C:\Temp\b.tmp", "row": 1, "size": 200, "error": "File could not be deleted"}]
    page.on_cleanup_finished(removed=2, size_deleted=400, rows_to_delete=[2, 0], failed_entries=failed_entries)

    assert page.results_model.rowCount() == 1
    skipped_path_item = page.results_model.item(0, 4)
    assert skipped_path_item.text() == r"C:\Temp\b.tmp"
    assert skipped_path_item.toolTip().startswith("Skipped:")
    assert page.results_model.item(0, 0).toolTip().startswith("Skipped:")
    assert page.ui.status_text.text == "Status: Removed 2 files; 1 file(s) could not be deleted"


def test_on_cleanup_finished_skips_persist_when_logging_disabled(monkeypatch):
    page = make_page_for_flow_tests(ui=DummyUi())
    page.clean_worker = DummyWorker(cancelled=False)
    page.results_model = DummyModel(size_values=[100, 200])
    page.last_scan_id = 7

    persisted = {"count": 0}
    monkeypatch.setattr(
        cleanup_page,
        "update_cleanup_deleted",
        lambda *_args, **_kwargs: persisted.__setitem__("count", persisted["count"] + 1),
    )
    monkeypatch.setattr(cleanup_page, "cleanup_history_enabled", lambda: False)

    page.notify_cleanup_completed = lambda *_args, **_kwargs: None
    page.update_disk_usage = lambda: None
    page.on_cleanup_finished(removed=1, size_deleted=100, rows_to_delete=[0])

    assert persisted["count"] == 0


def test_on_cleanup_finished_ignores_invalid_row_indexes():
    page = make_page_for_flow_tests(ui=DummyUi())
    page.clean_worker = DummyWorker(cancelled=False)
    page.results_model = DummyModel(size_values=[100, 200])
    page.notify_cleanup_completed = lambda *_args, **_kwargs: None
    page.update_disk_usage = lambda: None
    page.last_scan_id = None

    page.on_cleanup_finished(removed=0, size_deleted=0, rows_to_delete=["bad", "also_bad"])

    assert page.results_model.rowCount() == 2


def test_cancel_scan_and_cleanup_update_buttons_and_worker_state():
    page = make_page_for_flow_tests(ui=DummyUi())

    class Worker:
        def __init__(self):
            self.called = 0

        def cancel(self):
            self.called += 1

    scan_worker = Worker()
    clean_worker = Worker()
    page.scan_worker = scan_worker
    page.clean_worker = clean_worker

    page.cancel_scan()
    assert scan_worker.called == 1
    assert page.ui.scan_button.enabled is False
    assert page.ui.scan_button.text == "Cancelling..."

    page.cancel_cleanup()
    assert clean_worker.called == 1
    assert page.ui.clean_button.enabled is False
    assert page.ui.clean_button.text == "Cancelling..."


def test_clean_selected_returns_if_cleanup_thread_already_running(monkeypatch):
    page = make_page_for_flow_tests(ui=DummyUi())
    page.clean_thread = DummyThread(running=True)

    warned = {"count": 0}
    monkeypatch.setattr(cleanup_page.QMessageBox, "warning", lambda *_args, **_kwargs: warned.__setitem__("count", warned["count"] + 1))

    page.clean_selected()

    assert page.cleaning is False
    assert warned["count"] == 0


def test_on_scan_error_resets_ui_state():
    page = make_page_for_flow_tests(ui=DummyUi())
    page.scanning = True

    page.on_scan_error("boom")

    assert page.scanning is False
    assert page.ui.status_text.text == "Status: Scan error boom"
    assert page.ui.scan_button.text == "Scan"
    assert page.ui.scan_button.enabled is True
    assert page.ui.clean_button.enabled is True
    assert page.ui.scan_clean_progress.visible is False
