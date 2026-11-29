from app.pages import cleanup_page
from app.pages.cleanup_page import CleanupPage, CleanupWorker, ScanWorker


class DummyButton:
    def __init__(self):
        self.enabled = True
        self.text = ""

    def setEnabled(self, value):
        self.enabled = value

    def setText(self, value):
        self.text = value


class DummyLabel:
    def __init__(self):
        self.text = ""

    def setText(self, value):
        self.text = value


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


class DummySelectionIndex:
    def __init__(self, row):
        self._row = row

    def row(self):
        return self._row


class DummySelectionModel:
    def __init__(self, selected_rows=None, has=True):
        self._selected_rows = selected_rows or []
        self._has = has

    def hasSelection(self):
        return self._has

    def selectedRows(self):
        return [DummySelectionIndex(r) for r in self._selected_rows]


class DummyResultsTable:
    def __init__(self, selection_model):
        self._selection = selection_model

    def selectionModel(self):
        return self._selection


class DummyPathItem:
    def __init__(self, text):
        self._text = text

    def text(self):
        return self._text


class DummySizeItem:
    def __init__(self, value):
        self._value = value

    def data(self, _role):
        return self._value


class DummyModel:
    def __init__(self, with_path=True):
        self.with_path = with_path

    def item(self, row, col):
        if col == 4:
            return DummyPathItem(f"C:/tmp/{row}.tmp") if self.with_path else None
        if col == 1:
            return DummySizeItem(123)
        return None


def make_page(selection_model, with_path=True):
    page = CleanupPage.__new__(CleanupPage)

    class Ui:
        pass

    ui = Ui()
    ui.resultsTable = DummyResultsTable(selection_model)
    ui.status_text = DummyLabel()
    ui.scan_button = DummyButton()
    ui.clean_button = DummyButton()
    ui.scan_clean_progress = DummyProgress()

    page.ui = ui
    page.results_model = DummyModel(with_path=with_path)
    page.results_proxy = type(
        "Proxy",
        (),
        {"mapToSource": staticmethod(lambda index: index)},
    )
    page.clean_thread = None
    page.cleaning = False
    return page


class DummySignal:
    def __init__(self):
        self.callbacks = []

    def connect(self, callback):
        self.callbacks.append(callback)


class FakeThread:
    def __init__(self):
        self.started = DummySignal()
        self.finished = DummySignal()
        self.started_called = False

    def isRunning(self):
        return False

    def quit(self):
        return None

    def start(self):
        self.started_called = True


class FakeCleanupWorker:
    def __init__(self, entries):
        self.entries = entries
        self.progress = DummySignal()
        self.finished = DummySignal()
        self.error = DummySignal()
        self.thread = None

    def moveToThread(self, thread):
        self.thread = thread

    def run(self):
        return None


def test_scan_worker_success_and_error_paths(monkeypatch):
    rows = []
    errors = []

    worker = ScanWorker([("Temp", "C:/tmp")])
    worker.finished.connect(lambda result: rows.append(result))
    worker.error.connect(lambda msg: errors.append(msg))

    monkeypatch.setattr(cleanup_page, "scan_cleanup_targets_sorted", lambda targets, cancel_check: [{"name": "a"}])
    worker.run()
    assert rows == [[{"name": "a"}]]
    assert errors == []

    monkeypatch.setattr(cleanup_page, "scan_cleanup_targets_sorted", lambda *_args, **_kwargs: (_ for _ in ()).throw(RuntimeError("scan failed")))
    worker.run()
    assert "scan failed" in errors[-1]


def test_cleanup_worker_success_and_error_paths(monkeypatch):
    progress = []
    finished = []
    errors = []

    worker = CleanupWorker([{"path": "C:/tmp/a.tmp"}])
    worker.progress.connect(lambda current, total: progress.append((current, total)))
    worker.finished.connect(lambda removed, size, rows, failed: finished.append((removed, size, rows, failed)))
    worker.error.connect(lambda msg: errors.append(msg))

    def fake_clean(entries, progress_callback, cancel_check):
        progress_callback(1, 2)
        progress_callback(2, 2)
        return 2, 100, [1, 0], []

    monkeypatch.setattr(cleanup_page, "clean_cleanup_entries", fake_clean)
    worker.run()

    assert progress == [(1, 2), (2, 2)]
    assert finished[-1] == (2, 100, [1, 0], [])
    assert errors == []

    monkeypatch.setattr(cleanup_page, "clean_cleanup_entries", lambda *_args, **_kwargs: (_ for _ in ()).throw(RuntimeError("cleanup failed")))
    worker.run()
    assert "cleanup failed" in errors[-1]


def test_clean_selected_handles_no_selection_and_cancel(monkeypatch):
    warnings = []
    monkeypatch.setattr(cleanup_page.QMessageBox, "warning", lambda *args: warnings.append(args))

    page = make_page(DummySelectionModel(has=False))
    page.clean_selected()
    assert warnings[-1][1] == "No Files Selected"

    monkeypatch.setattr(
        cleanup_page.QMessageBox,
        "question",
        lambda *_args, **_kwargs: cleanup_page.QMessageBox.StandardButton.No,
    )
    page = make_page(DummySelectionModel(selected_rows=[0], has=True))
    page.clean_selected()
    assert page.cleaning is False


def test_clean_selected_warns_when_no_valid_entries(monkeypatch):
    warnings = []
    monkeypatch.setattr(cleanup_page.QMessageBox, "warning", lambda *args: warnings.append(args))
    monkeypatch.setattr(
        cleanup_page.QMessageBox,
        "question",
        lambda *_args, **_kwargs: cleanup_page.QMessageBox.StandardButton.Yes,
    )

    page = make_page(DummySelectionModel(selected_rows=[0], has=True), with_path=False)
    page.clean_selected()

    assert warnings[-1][1] == "No Valid Files Found"


def test_clean_selected_sets_up_cleanup_worker_and_thread(monkeypatch):
    monkeypatch.setattr(
        cleanup_page.QMessageBox,
        "question",
        lambda *_args, **_kwargs: cleanup_page.QMessageBox.StandardButton.Yes,
    )
    monkeypatch.setattr(cleanup_page, "QThread", FakeThread)
    monkeypatch.setattr(cleanup_page, "CleanupWorker", FakeCleanupWorker)

    page = make_page(DummySelectionModel(selected_rows=[0, 1], has=True), with_path=True)
    page.clean_selected()

    assert page.cleaning is True
    assert page.ui.status_text.text == "Status: Cleaning..."
    assert page.ui.scan_button.enabled is False
    assert page.ui.clean_button.text == "Cancel"
    assert page.ui.scan_clean_progress.visible is True
    assert isinstance(page.clean_thread, FakeThread)
    assert isinstance(page.clean_worker, FakeCleanupWorker)
    assert len(page.clean_worker.entries) == 2
    assert page.clean_thread.started_called is True
