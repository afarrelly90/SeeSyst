from PySide6.QtCore import Qt

from app.pages import cleanup_page
from app.pages.cleanup_page import CleanupPage


class DummyLabel:
    def __init__(self):
        self.text = ""

    def setText(self, value):
        self.text = value


class DummyProgress:
    def __init__(self):
        self.value = None
        self.visible = None

    def setValue(self, value):
        self.value = value

    def setVisible(self, visible):
        self.visible = visible


class DummyButton:
    def __init__(self):
        self.enabled = True
        self.text = ""

    def setEnabled(self, enabled):
        self.enabled = enabled

    def setText(self, text):
        self.text = text


class DummyHeader:
    def __init__(self):
        self.sort_indicator = None

    def setSortIndicator(self, col, order):
        self.sort_indicator = (col, order)


class DummyResultsTable:
    def __init__(self):
        self.selected = False
        self.selection_cleared = False
        self._header = DummyHeader()

    def selectAll(self):
        self.selected = True

    def clearSelection(self):
        self.selection_cleared = True

    def horizontalHeader(self):
        return self._header


class DummyProxy:
    def __init__(self, rows):
        self._rows = rows
        self.sort_calls = []

    def rowCount(self):
        return self._rows

    def sort(self, col, order):
        self.sort_calls.append((col, order))


class DummySettings:
    def __init__(self, value):
        self._value = value

    def value(self, _key, default):
        return self._value if self._value is not None else default


class DummyUi:
    def __init__(self):
        self.last_scan_text = DummyLabel()
        self.status_text = DummyLabel()
        self.used_text = DummyLabel()
        self.free_text = DummyLabel()
        self.scan_clean_progress = DummyProgress()
        self.scan_button = DummyButton()
        self.clean_button = DummyButton()
        self.resultsTable = DummyResultsTable()
        self.disk_space_bar = DummyProgress()


def make_page():
    page = CleanupPage.__new__(CleanupPage)
    page.ui = DummyUi()
    page.results_proxy = DummyProxy(rows=0)
    page.current_sort_column = 1
    page.current_sort_order = Qt.SortOrder.DescendingOrder
    page.scanning = False
    page.cleaning = False
    page.scan_thread = object()
    page.scan_worker = object()
    page.clean_thread = object()
    page.clean_worker = object()
    return page


def test_size_format_thresholds():
    page = make_page()

    assert page.size_format(512) == "512 B"
    assert page.size_format(1024) == "1.00 KB"
    assert page.size_format(1024 ** 2) == "1.00 MB"
    assert page.size_format(1024 ** 3) == "1.00 GB"


def test_refresh_last_scan_text_handles_blank_value():
    page = make_page()
    page.settings = DummySettings("  ")

    page.refresh_last_scan_text()

    assert page.ui.last_scan_text.text == "Last scan: Never"


def test_on_scan_clicked_dispatches_based_on_state(monkeypatch):
    page = make_page()
    called = {"run": 0, "cancel": 0}

    page.run_scan = lambda: called.__setitem__("run", called["run"] + 1)
    page.cancel_scan = lambda: called.__setitem__("cancel", called["cancel"] + 1)

    page.scanning = False
    page.on_scan_clicked()
    page.scanning = True
    page.on_scan_clicked()

    assert called == {"run": 1, "cancel": 1}


def test_on_clean_clicked_dispatches_based_on_state():
    page = make_page()
    called = {"run": 0, "cancel": 0}

    page.clean_selected = lambda: called.__setitem__("run", called["run"] + 1)
    page.cancel_cleanup = lambda: called.__setitem__("cancel", called["cancel"] + 1)

    page.cleaning = False
    page.on_clean_clicked()
    page.cleaning = True
    page.on_clean_clicked()

    assert called == {"run": 1, "cancel": 1}


def test_select_and_deselect_items_respect_row_count():
    page = make_page()

    page.results_proxy = DummyProxy(rows=0)
    page.select_all_items()
    assert page.ui.resultsTable.selected is False

    page.results_proxy = DummyProxy(rows=2)
    page.select_all_items()
    assert page.ui.resultsTable.selected is True

    page.deselect_all_items()
    assert page.ui.resultsTable.selection_cleared is True


def test_on_header_clicked_toggles_same_column_then_sets_new_column():
    page = make_page()
    page.results_proxy = DummyProxy(rows=2)

    page.on_header_clicked(1)
    assert page.current_sort_order == Qt.SortOrder.AscendingOrder
    assert page.results_proxy.sort_calls[-1] == (1, Qt.SortOrder.AscendingOrder)

    page.on_header_clicked(3)
    assert page.current_sort_column == 3
    assert page.current_sort_order == Qt.SortOrder.DescendingOrder
    assert page.results_proxy.sort_calls[-1] == (3, Qt.SortOrder.DescendingOrder)
    assert page.ui.resultsTable.horizontalHeader().sort_indicator == (3, Qt.SortOrder.DescendingOrder)


def test_update_disk_usage_sets_text_and_progress(monkeypatch):
    page = make_page()
    monkeypatch.setattr(cleanup_page, "get_disk_usage", lambda: {"total": 200, "used": 100, "free": 100})

    page.update_disk_usage()

    assert page.ui.used_text.text == "Used: 0.00 GB"
    assert page.ui.free_text.text == "Free: 0.00 GB"
    assert page.ui.disk_space_bar.value == 50


def test_on_cleanup_progress_sets_status_and_percentage():
    page = make_page()

    page.on_cleanup_progress(3, 10)
    assert page.ui.status_text.text == "Status: Cleaning... (3/10)"
    assert page.ui.scan_clean_progress.value == 30

    page.on_cleanup_progress(0, 0)
    assert page.ui.scan_clean_progress.value == 30


def test_on_cleanup_error_resets_buttons_and_state():
    page = make_page()
    page.cleaning = True

    page.on_cleanup_error("boom")

    assert page.cleaning is False
    assert page.ui.status_text.text == "Status: Cleanup error boom"
    assert page.ui.scan_button.enabled is True
    assert page.ui.clean_button.text == "Clean"
    assert page.ui.clean_button.enabled is True
    assert page.ui.scan_clean_progress.visible is False


def test_scan_and_clean_done_clear_thread_refs():
    page = make_page()

    page.on_scan_done()
    page.on_clean_done()

    assert page.scan_thread is None
    assert page.scan_worker is None
    assert page.clean_thread is None
    assert page.clean_worker is None
