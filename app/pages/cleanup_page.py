import ntpath
import os
import traceback
from datetime import datetime
from time import monotonic

from PySide6.QtCore import Qt, QAbstractTableModel, QModelIndex, QThread, QTimer, Signal, QObject, QSettings
from PySide6.QtGui import QPalette
from PySide6.QtWidgets import (
    QAbstractItemView, QMessageBox, QHeaderView, QHBoxLayout, QGridLayout, QVBoxLayout, QWidget,
)

from app.pages.motion import fade_in
from app.pages.upgrade_widgets import Card, Meter, text_label, tone
from app.services.cleanup_service import (
    CATEGORY_HELP,
    get_disk_usage,
    get_cleanup_targets,
    scan_cleanup_targets_sorted,
    clean_cleanup_entries,
)
from app.services.database_service import (
    save_cleanup_scan,
    update_cleanup_deleted,
)
from app.services.settings_service import cleanup_history_enabled
from app.services.utilities import show_inline_status

NAME, SIZE, MODIFIED, CATEGORY, LOCATION = range(5)
PROGRESS_INTERVAL = 0.15


def size_text(size_bytes):
    size_bytes = int(size_bytes or 0)
    if size_bytes >= 1024 ** 3:
        return f"{size_bytes / (1024 ** 3):.2f} GB"
    if size_bytes >= 1024 ** 2:
        return f"{size_bytes / (1024 ** 2):.2f} MB"
    if size_bytes >= 1024:
        return f"{size_bytes / 1024:.2f} KB"
    return f"{size_bytes} B"


def plural(count, word):
    return f"{count:,} {word}{'' if count == 1 else 's'}"


class ScanWorker(QObject):
    progress = Signal(int, object)  # files found, bytes found
    finished = Signal(list)
    error = Signal(str)

    def __init__(self, targets):
        super().__init__()
        self.targets = targets
        self.cancel_requested = False
        self.last_progress = 0.0

    def cancel(self):
        self.cancel_requested = True

    def report_progress(self, count, size):
        now = monotonic()
        if now - self.last_progress >= PROGRESS_INTERVAL:
            self.last_progress = now
            self.progress.emit(count, size)

    def run(self):
        try:
            results = scan_cleanup_targets_sorted(
                self.targets,
                cancel_check=lambda: self.cancel_requested,
                progress_callback=self.report_progress,
            )
        except Exception as e:  # pylint: disable=broad-except
            self.error.emit(str(e))
            return
        if self.cancel_requested and not results:
            self.finished.emit([])
            return
        self.finished.emit(build_rows(results))


class CleanupWorker(QObject):
    progress = Signal(int, int)  # current, total
    finished = Signal(object, object, object, object)  # removed, size_deleted, rows_to_delete, failed_entries
    error = Signal(str)

    def __init__(self, entries, allowed_roots=None):
        super().__init__()
        self.entries = entries
        self.allowed_roots = allowed_roots
        self.last_progress = 0
        self.cancel_requested = False

    def cancel(self):
        self.cancel_requested = True

    def report_progress(self, current, total):
        now = monotonic()
        if current == total or now - self.last_progress >= 0.1:
            self.last_progress = now
            self.progress.emit(current, total)

    def run(self):
        try:
            result = clean_cleanup_entries(
                self.entries,
                progress_callback=self.report_progress,
                cancel_check=lambda: self.cancel_requested,
                allowed_roots=self.allowed_roots,
            )
        except Exception as e:  # pylint: disable=broad-except
            self.error.emit(str(e))
            return
        self.finished.emit(*result)


class ResultRow:
    """One scan result, formatted once (in the scan thread) so the table only looks values up."""
    __slots__ = ("uid", "name", "size", "size_label", "mtime", "modified_label", "category", "location",
                 "path", "original", "is_dir", "extra_paths", "check_mtime", "skipped", "name_key", "location_key")

    def __init__(self, uid, item):
        path = str(item.get("path", ""))
        self.uid = uid
        self.path = path
        self.size = int(item.get("size", 0) or 0)
        self.size_label = size_text(self.size)
        mtime = item.get("mtime")
        modified = item.get("modified")
        if mtime is None and isinstance(modified, datetime):
            try:
                mtime = modified.timestamp()
            except (OSError, OverflowError, ValueError):
                mtime = 0.0
        self.mtime = float(mtime or 0.0)
        self.modified_label = modified.strftime("%d/%m/%Y %H:%M") if isinstance(modified, datetime) else ""
        self.name = str(item.get("name", "") or os.path.basename(path))
        self.original = str(item.get("original") or "")
        self.location = ntpath.dirname(self.original) if self.original else os.path.dirname(path)
        self.category = str(item.get("category", ""))
        self.is_dir = bool(item.get("is_dir"))
        self.extra_paths = list(item.get("extra_paths") or [])
        self.check_mtime = item.get("check_mtime")
        self.skipped = ""
        self.name_key = self.name.lower()
        self.location_key = self.location.lower()

    def entry(self):
        return {"row": self.uid, "path": self.path, "size": self.size, "is_dir": self.is_dir,
                "extra_paths": list(self.extra_paths), "check_mtime": self.check_mtime}


def build_rows(results):
    rows = []
    for item in results:
        try:
            rows.append(ResultRow(len(rows), item))
        except Exception:  # pylint: disable=broad-except
            continue  # one odd file never stops the rest from showing
    return rows


class ResultsModel(QAbstractTableModel):
    """Plain list-backed table: tens of thousands of rows load, sort and shrink in one reset."""
    HEADERS = ("Name", "Size", "Modified", "Type", "Location")
    SORT_KEYS = (lambda r: r.name_key, lambda r: r.size, lambda r: r.mtime,
                 lambda r: r.category, lambda r: r.location_key)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.rows = []
        self.muted = None
        self.sort_column = SIZE
        self.sort_order = Qt.SortOrder.DescendingOrder

    def rowCount(self, parent=QModelIndex()):  # pylint: disable=invalid-name
        return 0 if parent.isValid() else len(self.rows)

    def columnCount(self, parent=QModelIndex()):  # pylint: disable=invalid-name
        return 0 if parent.isValid() else len(self.HEADERS)

    def headerData(self, section, orientation, role=Qt.ItemDataRole.DisplayRole):  # pylint: disable=invalid-name
        if orientation == Qt.Orientation.Horizontal and role == Qt.ItemDataRole.DisplayRole and 0 <= section < 5:
            return self.HEADERS[section]
        return None

    def data(self, index, role=Qt.ItemDataRole.DisplayRole):
        if not index.isValid() or index.row() >= len(self.rows):
            return None
        row = self.rows[index.row()]
        column = index.column()
        if role == Qt.ItemDataRole.DisplayRole:
            return (row.name, row.size_label, row.modified_label, row.category, row.location)[column]
        if role == Qt.ItemDataRole.ToolTipRole:
            tip = row.original or row.path
            if column == CATEGORY:
                tip = CATEGORY_HELP.get(row.category, row.category)
            return f"Skipped ({row.skipped}): {tip}" if row.skipped else tip
        if role == Qt.ItemDataRole.TextAlignmentRole:
            horizontal = Qt.AlignmentFlag.AlignRight if column == SIZE else Qt.AlignmentFlag.AlignLeft
            return int(horizontal | Qt.AlignmentFlag.AlignVCenter)
        if role == Qt.ItemDataRole.ForegroundRole and row.skipped and self.muted is not None:
            return self.muted
        if role == Qt.ItemDataRole.UserRole:
            return self.SORT_KEYS[column](row)
        return None

    def sort(self, column, order=Qt.SortOrder.AscendingOrder):
        if not 0 <= column < 5:
            return
        self.sort_column, self.sort_order = column, order
        self.layoutAboutToBeChanged.emit()
        self.rows.sort(key=self.SORT_KEYS[column], reverse=order == Qt.SortOrder.DescendingOrder)
        self.layoutChanged.emit()

    def set_rows(self, rows):
        self.beginResetModel()
        self.rows = list(rows)
        self.rows.sort(key=self.SORT_KEYS[self.sort_column], reverse=self.sort_order == Qt.SortOrder.DescendingOrder)
        self.endResetModel()

    def clear(self):
        self.set_rows([])

    def remove_uids(self, uids):
        uids = set(uids)
        if not uids:
            return
        self.beginResetModel()
        self.rows = [row for row in self.rows if row.uid not in uids]
        self.endResetModel()

    def mark_skipped(self, paths_and_reasons):
        changed = False
        for row in self.rows:
            reason = paths_and_reasons.get(row.path)
            if reason:
                row.skipped = reason
                changed = True
        if changed and self.rows:
            self.dataChanged.emit(self.index(0, 0), self.index(len(self.rows) - 1, 4))

    def total_size(self):
        return sum(row.size for row in self.rows)


def hide_layout_item(item):
    widget = item.widget()
    if widget is not None:
        widget.hide()
        return
    child = item.layout()
    if child is not None:
        for index in range(child.count()):
            hide_layout_item(child.itemAt(index))


class CleanupPage(QObject):
    LAST_SCAN_SETTINGS_KEY = "cleanup/last_scan"
    TARGETS_SETTINGS_KEY = "cleanup/targets"
    OPTION_KEYS = (("temp_files_option", "temp"), ("recycle_bin_option", "recycle"),
                   ("app_caches_option", "caches"), ("log_files_option", "logs"))

    def __init__(self, ui):
        super().__init__()
        self.ui = ui
        self.settings = QSettings("SeeSyst", "SeeSyst")
        self.last_scan_id = None
        self.scan_thread = None
        self.scan_worker = None
        self.clean_thread = None
        self.clean_worker = None
        self.scanning = False
        self.cleaning = False
        self.scanned_roots = None
        self.last_cleanup_message = ""
        self.current_sort_column = SIZE
        self.current_sort_order = Qt.SortOrder.DescendingOrder

        self.results_model = ResultsModel()
        self.selection_timer = QTimer(self.ui.resultsTable)
        self.selection_timer.setSingleShot(True)
        self.selection_timer.setInterval(60)
        self.selection_timer.timeout.connect(self.update_selection_summary)

        self.build_layout()
        self.setup_table()

        self.ui.scan_button.clicked.connect(self.on_scan_clicked)
        self.ui.clean_button.clicked.connect(self.on_clean_clicked)
        self.ui.selectall_button.clicked.connect(self.select_all_items)
        self.ui.deselectall_button.clicked.connect(self.deselect_all_items)
        self.restore_target_choices()
        self.set_status("Ready. Choose what to scan, then press Scan.")
        self.ui.scan_clean_progress.setVisible(False)
        self.ui.scan_clean_progress.setValue(0)
        self.show_results_state(False)
        self.refresh_results_summary()
        self.refresh_last_scan_text()
        self.update_disk_usage()
        self.update_buttons()

    # ---------- layout ----------

    def build_layout(self):
        """Rebuild the designer page with the shared card style used on Dashboard and Monitoring."""
        ui = self.ui
        layout = getattr(ui, "verticalLayout_12", None)
        if layout is None:
            return
        ui.cleanup_content.setProperty("upRole", "canvas")
        ui.cleanup_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        ui.cleanup_scroll.viewport().setProperty("upRole", "canvas")
        while layout.count():
            hide_layout_item(layout.takeAt(0))
        layout.setSpacing(14)
        layout.setContentsMargins(4, 4, 12, 12)

        ui.cleanup_title.setMaximumWidth(16777215)
        ui.cleanup_title.show()
        layout.addWidget(ui.cleanup_title)
        ui.cleanup_subtitle.setProperty("upRole", "muted")
        ui.cleanup_subtitle.setMaximumWidth(16777215)
        ui.cleanup_subtitle.setText("Find files Windows and your apps no longer need. Nothing is removed until you "
                                    "pick files and press Clean. Files changed in the last hour are left alone.")
        ui.cleanup_subtitle.show()
        layout.addWidget(ui.cleanup_subtitle)

        top = QHBoxLayout()
        top.setSpacing(14)

        # Storage: free space first, one bar, one detail line.
        self.storage_card = Card()
        self.storage_card.setObjectName("cleanup_storage")
        head = QHBoxLayout()
        head.addWidget(text_label("PRIMARY DISK", "eyebrow"))
        head.addStretch()
        self.disk_badge = text_label("", "badge")
        head.addWidget(self.disk_badge)
        self.storage_card.box.addLayout(head)
        self.disk_free = text_label("–", "metric")
        self.storage_card.box.addWidget(self.disk_free)
        self.disk_meter = Meter(self.storage_card)
        self.storage_card.box.addWidget(self.disk_meter)
        self.disk_detail = text_label("", "muted")
        self.storage_card.box.addWidget(self.disk_detail)
        ui.last_scan_text.setProperty("upRole", "muted")
        ui.last_scan_text.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        ui.last_scan_text.show()
        self.storage_card.box.addWidget(ui.last_scan_text)
        self.storage_card.box.addStretch()
        top.addWidget(self.storage_card, 2)

        # What to scan: each option says what it removes.
        self.targets_card = Card("What to scan")
        self.targets_card.setObjectName("cleanup_targets")
        grid = QGridLayout()
        grid.setHorizontalSpacing(18)
        grid.setVerticalSpacing(2)
        options = (
            (ui.temp_files_option, "Temporary files", "Temp"),
            (ui.recycle_bin_option, "Recycle Bin", "Recycle Bin"),
            (ui.app_caches_option, "App and shader caches", "App Caches"),
            (ui.log_files_option, "Crash dumps and logs", "Logs"),
        )
        for index, (box, label, category) in enumerate(options):
            box.setText(label)
            box.setToolTip(CATEGORY_HELP[category])
            box.show()
            cell = QVBoxLayout()
            cell.setSpacing(0)
            cell.addWidget(box)
            hint = text_label(CATEGORY_HELP[category], "muted")
            hint.setContentsMargins(24, 0, 0, 6)
            cell.addWidget(hint)
            grid.addLayout(cell, index // 2, index % 2)
            box.toggled.connect(self.save_target_choices)
        self.targets_card.box.addLayout(grid)
        actions = QHBoxLayout()
        actions.setSpacing(10)
        ui.scan_button.setMinimumWidth(130)
        ui.scan_button.setMinimumHeight(32)
        ui.scan_button.show()
        actions.addWidget(ui.scan_button)
        ui.status_text.setProperty("upRole", "body")
        ui.status_text.setWordWrap(True)
        ui.status_text.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        ui.status_text.show()
        actions.addWidget(ui.status_text, 1)
        self.targets_card.box.addLayout(actions)
        progress_bar = ui.scan_clean_progress
        progress_bar.setProperty("upRole", "thinProgress")
        progress_bar.setTextVisible(False)
        progress_bar.setFixedHeight(6)
        self.targets_card.box.addWidget(progress_bar)
        top.addWidget(self.targets_card, 3)
        layout.addLayout(top)

        # Results: summary, table, then the actions that act on the selection.
        self.results_card = Card()
        self.results_card.setObjectName("cleanup_results")
        head = QHBoxLayout()
        head.addWidget(text_label("Results", "section"))
        head.addStretch()
        self.results_badge = text_label("", "badge")
        head.addWidget(self.results_badge)
        self.results_card.box.addLayout(head)
        self.breakdown = text_label("", "muted")
        self.results_card.box.addWidget(self.breakdown)
        self.empty_hint = text_label("Results show here after a scan, biggest first. Pick what to remove, or "
                                     "use Select all.", "muted")
        self.results_card.box.addWidget(self.empty_hint)
        self.empty_spacer = QWidget()
        self.empty_spacer.setProperty("upRole", "canvas")
        self.empty_spacer.setMinimumHeight(120)
        self.results_card.box.addWidget(self.empty_spacer, 1)
        ui.resultsTable.setMinimumHeight(340)
        self.results_card.box.addWidget(ui.resultsTable, 1)
        footer = QHBoxLayout()
        footer.setSpacing(8)
        for button in (ui.selectall_button, ui.deselectall_button):
            button.setText("Select all" if button is ui.selectall_button else "Select none")
            button.setMinimumHeight(30)
            button.show()
            footer.addWidget(button)
        self.selection_label = text_label("", "muted")
        footer.addWidget(self.selection_label, 1)
        ui.clean_button.setProperty("upRole", "primary")
        ui.clean_button.setMinimumWidth(170)
        ui.clean_button.setMinimumHeight(32)
        ui.clean_button.show()
        footer.addWidget(ui.clean_button)
        self.results_card.box.addLayout(footer)
        for button in (ui.scan_button, ui.clean_button, ui.selectall_button, ui.deselectall_button):
            button.setCursor(Qt.CursorShape.PointingHandCursor)
        layout.addWidget(self.results_card, 1)
        # The old summary labels are kept on the ui object but live in the card badge now.
        for name in ("items_found", "total_size", "summary_frame", "used_text", "free_text", "disk_space_bar"):
            widget = getattr(ui, name, None)
            if widget is not None:
                widget.hide()

    def setup_table(self):
        table = self.ui.resultsTable
        table.setModel(self.results_model)
        self.results_model.muted = table.palette().color(QPalette.ColorRole.PlaceholderText)
        table.setSortingEnabled(False)  # the header click handler sorts
        table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        table.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        table.setTextElideMode(Qt.TextElideMode.ElideMiddle)
        table.setWordWrap(False)
        table.setShowGrid(False)
        table.verticalHeader().setVisible(False)
        table.verticalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Fixed)
        table.verticalHeader().setDefaultSectionSize(28)
        header = table.horizontalHeader()
        header.setMinimumSectionSize(70)
        header.setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        header.setSectionResizeMode(NAME, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(LOCATION, QHeaderView.ResizeMode.Stretch)
        header.resizeSection(SIZE, 100)
        header.resizeSection(MODIFIED, 140)
        header.resizeSection(CATEGORY, 120)
        header.setStretchLastSection(False)
        header.setSectionsClickable(True)
        header.setSortIndicatorShown(True)
        header.sectionClicked.connect(self.on_header_clicked)
        self.results_model.sort(self.current_sort_column, self.current_sort_order)
        header.setSortIndicator(self.current_sort_column, self.current_sort_order)
        selection = table.selectionModel()
        if selection is not None:
            selection.selectionChanged.connect(lambda *_a: self.selection_timer.start())

    # ---------- small state helpers ----------

    def set_status(self, text):
        self.ui.status_text.setText(text)

    def show_results_state(self, has_results):
        if hasattr(self, "empty_hint"):
            self.empty_hint.setVisible(not has_results)
            self.empty_spacer.setVisible(not has_results)
            self.ui.resultsTable.setVisible(has_results)
            self.breakdown.setVisible(has_results)

    def update_buttons(self):
        busy = self.scanning or self.cleaning
        selection = self.ui.resultsTable.selectionModel()
        has_selection = bool(selection is not None and selection.hasSelection()) and not busy
        has_rows = self.results_model.rowCount() > 0
        self.ui.scan_button.setEnabled(not self.cleaning)
        self.ui.scan_button.setText("Cancel scan" if self.scanning else "Scan")
        if self.cleaning:
            self.ui.clean_button.setText("Cancel")
            self.ui.clean_button.setEnabled(True)
        else:
            self.ui.clean_button.setText("Clean selected")
            self.ui.clean_button.setEnabled(has_selection)
        self.ui.selectall_button.setEnabled(has_rows and not busy)
        self.ui.deselectall_button.setEnabled(has_rows and not busy)
        for attr, _key in self.OPTION_KEYS:
            box = getattr(self.ui, attr, None)
            if box is not None:
                box.setEnabled(not busy)

    def restore_target_choices(self):
        saved = self.settings.value(self.TARGETS_SETTINGS_KEY, "temp")
        chosen = set(str(saved or "").split(",")) if saved is not None else {"temp"}
        for attr, key in self.OPTION_KEYS:
            box = getattr(self.ui, attr, None)
            if box is not None:
                box.blockSignals(True)
                box.setChecked(key in chosen)
                box.blockSignals(False)

    def save_target_choices(self, *_args):
        chosen = [key for attr, key in self.OPTION_KEYS
                  if getattr(self.ui, attr, None) is not None and getattr(self.ui, attr).isChecked()]
        self.settings.setValue(self.TARGETS_SETTINGS_KEY, ",".join(chosen))

    def shutdown(self):
        for worker, thread in ((self.scan_worker, self.scan_thread), (self.clean_worker, self.clean_thread)):
            if worker is not None:
                worker.cancel()
            if thread is not None and thread.isRunning():
                thread.quit()
                thread.wait()

    def refresh_last_scan_text(self):
        last_scan_value = self.settings.value(self.LAST_SCAN_SETTINGS_KEY, "Never")
        display_value = str(last_scan_value).strip() if last_scan_value is not None else "Never"
        if not display_value:
            display_value = "Never"
        self.ui.last_scan_text.setText(f"Last scan: {display_value}")

    # ---------- buttons ----------

    def on_scan_clicked(self):
        if self.scanning:
            self.cancel_scan()
        else:
            self.run_scan()

    def on_clean_clicked(self):
        if self.cleaning:
            self.cancel_cleanup()
        else:
            self.clean_selected()

    def select_all_items(self):
        if self.results_model.rowCount() == 0:
            return
        self.ui.resultsTable.selectAll()
        self.selection_timer.stop()
        self.update_selection_summary()

    def deselect_all_items(self):
        self.ui.resultsTable.clearSelection()
        self.selection_timer.stop()
        self.update_selection_summary()

    def cancel_scan(self):
        if self.scan_worker is None:
            # Nothing is running any more, so make sure the page isn't left looking busy.
            self.finish_scan_ui()
            return
        self.scan_worker.cancel()
        self.ui.scan_button.setEnabled(False)
        self.ui.scan_button.setText("Cancelling…")
        self.set_status("Cancelling scan…")

    def cancel_cleanup(self):
        if self.clean_worker is None:
            self.finish_clean_ui()
            return
        self.clean_worker.cancel()
        self.ui.clean_button.setEnabled(False)
        self.ui.clean_button.setText("Cancelling…")
        self.set_status("Cancelling cleanup…")

    def on_header_clicked(self, index):
        if index == self.current_sort_column:
            self.current_sort_order = (Qt.SortOrder.AscendingOrder
                                       if self.current_sort_order == Qt.SortOrder.DescendingOrder
                                       else Qt.SortOrder.DescendingOrder)
        else:
            self.current_sort_column = index
            self.current_sort_order = Qt.SortOrder.DescendingOrder
        self.results_model.sort(self.current_sort_column, self.current_sort_order)
        self.ui.resultsTable.horizontalHeader().setSortIndicator(self.current_sort_column, self.current_sort_order)

    def update_disk_usage(self):
        try:
            usage = get_disk_usage()
        except OSError:
            return
        total = usage["total"] or 1
        used_fraction = usage["used"] / total
        free_gb = usage["free"] / (1024 ** 3)
        used_gb = usage["used"] / (1024 ** 3)
        total_gb = usage["total"] / (1024 ** 3)
        self.ui.used_text.setText(f"Used: {used_gb:.2f} GB")
        self.ui.free_text.setText(f"Free: {free_gb:.2f} GB")
        self.ui.disk_space_bar.setValue(int(used_fraction * 100))
        if not hasattr(self, "disk_meter"):
            return
        state = "critical" if used_fraction >= 0.95 else "warning" if used_fraction >= 0.85 else "accent"
        self.disk_free.setText(f"{free_gb:.1f} GB free")
        tone(self.disk_free, state if state != "accent" else "")
        self.disk_meter.set_value(used_fraction, state)
        self.disk_detail.setText(f"{used_gb:.1f} GB used of {total_gb:.1f} GB")
        self.disk_badge.setText({"critical": "Almost full", "warning": "Getting full"}.get(state, f"{used_fraction:.0%} used"))
        tone(self.disk_badge, {"critical": "critical", "warning": "warning"}.get(state, ""))

    # ---------- scan ----------

    def run_scan(self):
        if self.scan_thread is not None and self.scan_thread.isRunning():
            return
        targets = get_cleanup_targets(
            include_temp=self.ui.temp_files_option.isChecked(),
            include_recycle=self.ui.recycle_bin_option.isChecked(),
            include_app_caches=self.ui.app_caches_option.isChecked(),
            include_logs=self.ui.log_files_option.isChecked(),
        )

        if len(targets) == 0:
            self.set_status("Choose at least one thing to scan.")
            parent = getattr(self.ui, "cleanup_page", None)
            QMessageBox.warning(parent, "Nothing to scan", "Please choose at least one area to scan.")
            return

        self.scanning = True
        self.scanned_roots = [path for _label, path in targets]
        self.set_status("Scanning…")
        self.results_model.clear()
        self.refresh_results_summary()
        self.show_results_state(False)
        progress_bar = self.ui.scan_clean_progress
        progress_bar.setMinimum(0)
        progress_bar.setMaximum(0)  # busy pulse; the status line counts files
        progress_bar.setValue(0)
        progress_bar.setVisible(True)
        self.update_buttons()

        self.scan_thread = QThread()
        self.scan_worker = ScanWorker(targets)
        self.scan_worker.moveToThread(self.scan_thread)

        self.scan_worker.progress.connect(self.on_scan_progress)
        self.scan_worker.finished.connect(self.on_scan_finished)
        self.scan_worker.error.connect(self.on_scan_error)
        self.scan_worker.finished.connect(self.scan_thread.quit)
        self.scan_worker.error.connect(self.scan_thread.quit)
        self.scan_thread.finished.connect(self.on_scan_done)
        self.scan_thread.started.connect(self.scan_worker.run)
        self.scan_thread.start()

    def on_scan_progress(self, count, size):
        if self.scanning and not (self.scan_worker and self.scan_worker.cancel_requested):
            self.set_status(f"Scanning… {plural(int(count), 'file')} found, {size_text(size)}")

    def on_scan_finished(self, results):
        cancelled = bool(self.scan_worker and self.scan_worker.cancel_requested)
        try:
            self.fill_results(results)
            total_items = self.results_model.rowCount()
            total_size_bytes = self.model_total_size()
            timestamp = datetime.now()
            if cancelled:
                self.set_status(f"Scan cancelled. Showing the {plural(total_items, 'file')} found so far.")
            elif total_items == 0:
                self.set_status("Scan complete. Nothing to clean in the areas you chose.")
            else:
                self.set_status(f"Scan complete. Found {size_text(total_size_bytes)} in {plural(total_items, 'file')}.")
            if not cancelled:
                self.settings.setValue(self.LAST_SCAN_SETTINGS_KEY, timestamp.strftime("%d/%m/%Y %H:%M"))
                self.refresh_last_scan_text()
            if not cancelled and results and cleanup_history_enabled():
                try:
                    targets_text = ", ".join(sorted({item["category"] for item in results}))
                    self.last_scan_id = save_cleanup_scan(timestamp, targets_text, len(results))
                except Exception:  # pylint: disable=broad-except
                    self.last_scan_id = None  # history is optional; never block cleaning on it
        except Exception as exc:  # pylint: disable=broad-except
            traceback.print_exc()
            self.set_status(f"Scan finished, but some results could not be shown: {exc}")
        finally:
            self.finish_scan_ui()

    def fill_results(self, results):
        rows = results if results and isinstance(results[0], ResultRow) else build_rows(results)
        self.results_model.set_rows(rows)
        has_rows = self.results_model.rowCount() > 0
        self.show_results_state(has_rows)
        self.refresh_results_summary()
        if has_rows and hasattr(self, "results_card"):
            fade_in(self.results_card)

    def finish_scan_ui(self):
        self.scanning = False
        self.ui.scan_clean_progress.setVisible(False)
        self.ui.scan_clean_progress.setMaximum(100)
        self.update_buttons()
        self.update_disk_usage()

    def on_scan_done(self):
        self.scan_thread = None
        self.scan_worker = None
        if self.scanning:  # the worker ended without reporting back
            self.finish_scan_ui()

    def on_scan_error(self, error):
        self.set_status(f"Scan stopped: {error}")
        self.finish_scan_ui()

    # ---------- clean ----------

    def selected_source_rows(self):
        """Row positions in the table, read from selection ranges so select-all stays instant."""
        selection = self.ui.resultsTable.selectionModel()
        if selection is None or not selection.hasSelection():
            return []
        rows = set()
        for selected in selection.selection():
            rows.update(range(selected.top(), selected.bottom() + 1))
        return sorted(row for row in rows if row < self.results_model.rowCount())

    def entry_for_row(self, row):
        if not 0 <= row < len(self.results_model.rows):
            return None
        result = self.results_model.rows[row]
        return result.entry() if result.path else None

    def update_selection_summary(self, *_args):
        rows = self.selected_source_rows()
        if not hasattr(self, "selection_label"):
            self.update_buttons()
            return
        if rows:
            data = self.results_model.rows
            total = sum(data[row].size for row in rows)
            self.selection_label.setText(f"{plural(len(rows), 'item')} selected, {size_text(total)}")
        else:
            self.selection_label.setText("Select files to clean." if self.results_model.rowCount() else "")
        self.update_buttons()

    def clean_selected(self):
        if self.clean_thread is not None and self.clean_thread.isRunning():
            return
        parent = getattr(self.ui, "cleanup_page", None)
        source_rows = self.selected_source_rows()
        if not source_rows:
            QMessageBox.warning(parent, "Nothing selected", "Select at least one file to clean.")
            return

        entries = [entry for entry in (self.entry_for_row(row) for row in source_rows) if entry]
        if not entries:
            QMessageBox.warning(parent, "No Valid Files Found", "No valid files were found in the current selection of files.")
            return

        total = sum(entry["size"] for entry in entries)
        permanent = any(self.results_model.rows[row].category == "Recycle Bin" for row in source_rows)
        note = "\n\nRecycle Bin items are removed for good." if permanent else ""
        confirm = QMessageBox.question(
            parent,
            "Confirm Cleanup",
            f"Delete {plural(len(entries), 'item')} ({size_text(total)})?{note}",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if confirm != QMessageBox.StandardButton.Yes:
            return

        self.cleaning = True
        self.set_status("Cleaning…")
        progress_bar = self.ui.scan_clean_progress
        progress_bar.setMinimum(0)
        progress_bar.setMaximum(100)
        progress_bar.setValue(0)
        progress_bar.setVisible(True)
        self.update_buttons()

        self.clean_thread = QThread()
        self.clean_worker = CleanupWorker(entries, allowed_roots=self.scanned_roots)
        self.clean_worker.moveToThread(self.clean_thread)

        self.clean_worker.progress.connect(self.on_cleanup_progress)
        self.clean_worker.finished.connect(self.on_cleanup_finished)
        self.clean_worker.error.connect(self.on_cleanup_error)
        self.clean_worker.finished.connect(self.clean_thread.quit)
        self.clean_worker.error.connect(self.clean_thread.quit)
        self.clean_thread.finished.connect(self.on_clean_done)
        self.clean_thread.started.connect(self.clean_worker.run)
        self.clean_thread.start()

    def on_cleanup_progress(self, current, total):
        self.set_status(f"Cleaning… {current:,} of {total:,}")
        if total > 0:
            self.ui.scan_clean_progress.setValue(int(current / total * 100))

    def remove_result_rows(self, rows_to_delete):
        """rows_to_delete holds the ids the cleaner reports back (ResultRow.uid)."""
        uids = set()
        for row in rows_to_delete or []:
            try:
                uids.add(int(row))
            except (TypeError, ValueError):
                continue
        self.results_model.remove_uids(uids)

    def model_total_size(self):
        return self.results_model.total_size()

    def refresh_results_summary(self):
        rows = self.results_model.rows
        remaining_items = len(rows)
        by_category = {}
        for row in rows:
            by_category[row.category] = by_category.get(row.category, 0) + row.size
        remaining_size_bytes = sum(by_category.values())
        self.ui.items_found.setText(f"Items found: {remaining_items}")
        self.ui.total_size.setText(f"Total size: {size_text(remaining_size_bytes)}")
        if hasattr(self, "results_badge"):
            self.results_badge.setText(f"{plural(remaining_items, 'item')} · {size_text(remaining_size_bytes)}"
                                       if remaining_items else "No results yet")
            parts = sorted(by_category.items(), key=lambda pair: pair[1], reverse=True)
            self.breakdown.setText(" · ".join(f"{name} {size_text(size)}" for name, size in parts if name))
            self.update_selection_summary()

    def find_result_row_by_path(self, path):
        for index, row in enumerate(self.results_model.rows):
            if row.path == str(path):
                return index
        return None

    def on_cleanup_finished(self, removed, size_deleted, rows_to_delete, failed_entries=None):
        cancelled = bool(self.clean_worker and self.clean_worker.cancel_requested)
        try:
            removed = int(removed)
            size_deleted = int(size_deleted)
            failed_entries = failed_entries or []
            self.remove_result_rows(rows_to_delete or [])
            self.results_model.mark_skipped({str(entry.get("path")): entry.get("error") or "Could not be deleted"
                                             for entry in failed_entries if entry.get("path")})
            self.ui.resultsTable.clearSelection()
            self.refresh_results_summary()
            if cancelled:
                self.set_status(f"Cleanup cancelled. Removed {plural(removed, 'item')}, freed {size_text(size_deleted)}.")
            else:
                self.notify_cleanup_completed(removed, size_deleted, failed_entries)
            if self.last_scan_id is not None and removed > 0 and cleanup_history_enabled():
                try:
                    update_cleanup_deleted(self.last_scan_id, removed, size_deleted)
                except Exception:  # pylint: disable=broad-except
                    pass
            self.show_results_state(self.results_model.rowCount() > 0)
        finally:
            self.finish_clean_ui()

    def finish_clean_ui(self):
        self.cleaning = False
        self.ui.scan_clean_progress.setVisible(False)
        self.update_buttons()
        self.update_disk_usage()

    def notify_cleanup_completed(self, removed, size_deleted, failed_entries=None):
        failed_entries = failed_entries or []
        warning_text = ""
        if failed_entries:
            warning_text = ("\n\nSome files could not be deleted.\n"
                            f"Files skipped: {len(failed_entries)}")
        message = (
            ("Cleanup completed successfully." if not failed_entries else "Cleanup completed with warnings.")
            + "\n\n"
            f"Items cleaned: {removed}\n"
            f"Space freed: {size_text(size_deleted)}"
            f"{warning_text}"
        )
        self.last_cleanup_message = message
        skipped = (f" {plural(len(failed_entries), 'file')} skipped because they are in use or changed; "
                   "hover a greyed row to see why.") if failed_entries else ""
        self.set_status(f"Cleaned {plural(removed, 'item')} and freed {size_text(size_deleted)}.{skipped}")
        show_inline_status(getattr(self.ui, "resultsTable", None), message.replace("\n", " "))

    def on_clean_done(self):
        self.clean_thread = None
        self.clean_worker = None
        if self.cleaning:
            self.finish_clean_ui()

    def on_cleanup_error(self, error):
        self.set_status(f"Cleanup stopped: {error}")
        self.finish_clean_ui()

    def size_format(self, size_bytes):
        return size_text(size_bytes)
