from datetime import datetime
from time import monotonic
from PySide6.QtCore import Qt, QSortFilterProxyModel, QThread, Signal, QObject, QSettings
from PySide6.QtGui import QBrush, QColor, QStandardItemModel, QStandardItem
from PySide6.QtWidgets import QAbstractItemView, QMessageBox, QHeaderView, QSystemTrayIcon
from app.services.cleanup_service import (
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

class ScanWorker(QObject):
    progress = Signal(int)  # emits current file count
    finished = Signal(list)  # emits results
    error = Signal(str)  # emits error message

    def __init__(self, targets):
        super().__init__()
        self.targets = targets
        self.cancel_requested = False

    def cancel(self):
        self.cancel_requested = True

    def run(self):
        try:
            results = scan_cleanup_targets_sorted(self.targets, cancel_check=lambda: self.cancel_requested)
            self.finished.emit(results)
        except Exception as e:
            self.error.emit(str(e))

class CleanupWorker(QObject):  # used for tracking progress of cleanup since it can take a while for large files
    progress = Signal(int, int)  # emits (current, total)
    finished = Signal(object, object, object, object)  # emits (removed, size_deleted, rows_to_delete, failed_entries)
    error = Signal(str)

    def __init__(self, entries):
        super().__init__()
        self.entries = entries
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
            removed, size_deleted, rows_to_delete, failed_entries = clean_cleanup_entries(
                self.entries,
                progress_callback=self.report_progress,
                cancel_check=lambda: self.cancel_requested,
            )
            self.finished.emit(removed, size_deleted, rows_to_delete, failed_entries)
        except Exception as e:
            self.error.emit(str(e))




class CleanupPage(QObject):
    LAST_SCAN_SETTINGS_KEY = "cleanup/last_scan"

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
        self.current_sort_column = 1  # track the current sort column (default size)
        self.current_sort_order = Qt.SortOrder.DescendingOrder  # track current sort order

        self.update_disk_usage()


        self.results_model = QStandardItemModel(0, 5)
        self.results_model.setHorizontalHeaderLabels(
            ["Name", "Size", "Modified", "Category", "Path"]
        )
        self.results_proxy = QSortFilterProxyModel()
        self.results_proxy.setSourceModel(self.results_model)
        self.results_proxy.setSortRole(Qt.ItemDataRole.UserRole)
        self.ui.resultsTable.setModel(self.results_proxy)
        self.ui.resultsTable.setSortingEnabled(False)  # disable default sorting
        self.ui.resultsTable.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.ui.resultsTable.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self.ui.resultsTable.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.ui.resultsTable.setTextElideMode(Qt.TextElideMode.ElideMiddle)
        results_header = self.ui.resultsTable.horizontalHeader()
        max_column_width = int(1000 / 5)
        results_header.setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        results_header.setMinimumSectionSize(100)
        results_header.setMaximumSectionSize(max_column_width)
        results_header.setMaximumWidth(1000)
        results_header.resizeSection(0, max_column_width)  # Name
        results_header.resizeSection(2, max_column_width)  # Modified
        results_header.resizeSection(4, 800)  # Path can be wider but still limited
        results_header.setStretchLastSection(False)
        results_header.setSectionsClickable(True)
        self.ui.summary_frame.setVisible(False)
        results_header.sectionClicked.connect(self.on_header_clicked)
        results_header.setSortIndicatorShown(True)

        self.results_proxy.sort(self.current_sort_column, self.current_sort_order)
        results_header.setSortIndicator(self.current_sort_column, self.current_sort_order)

        self.ui.scan_button.clicked.connect(self.on_scan_clicked)
        self.ui.clean_button.clicked.connect(self.on_clean_clicked)
        self.ui.selectall_button.clicked.connect(self.select_all_items)
        self.ui.deselectall_button.clicked.connect(self.deselect_all_items)
        self.ui.status_text.setText("Status: Ready")
        self.ui.items_found.setText("Items found: 0")
        self.ui.total_size.setText("Total size: 0 B")

        self.ui.scan_clean_progress.setVisible(False)
        self.ui.scan_clean_progress.setValue(0)
        self.refresh_last_scan_text()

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
        if self.results_proxy.rowCount() == 0:
            return
        self.ui.resultsTable.selectAll()

    def deselect_all_items(self):
        self.ui.resultsTable.clearSelection()

    def cancel_scan(self):
        if self.scan_worker is not None:
            self.scan_worker.cancel()
        self.ui.scan_button.setEnabled(False)
        self.ui.scan_button.setText("Cancelling...")
        self.ui.status_text.setText("Status: Cancelling scan...")

    def cancel_cleanup(self):
        if self.clean_worker is not None:
            self.clean_worker.cancel()
        self.ui.clean_button.setEnabled(False)
        self.ui.clean_button.setText("Cancelling...")
        self.ui.status_text.setText("Status: Cancelling cleanup...")

    def on_header_clicked(self, index):
        # if clicking the same column, toggle the order
        if index == self.current_sort_column:
            self.current_sort_order = Qt.SortOrder.AscendingOrder if self.current_sort_order == Qt.SortOrder.DescendingOrder else Qt.SortOrder.DescendingOrder
        else:
            # if clicking a different column, use descending as default
            self.current_sort_column = index
            self.current_sort_order = Qt.SortOrder.DescendingOrder

        # apply
        self.results_proxy.sort(self.current_sort_column, self.current_sort_order)
        self.ui.resultsTable.horizontalHeader().setSortIndicator(self.current_sort_column, self.current_sort_order)

    def update_disk_usage(self):
        usage = get_disk_usage()
        total = usage["total"]/(1024 ** 3)
        used = usage["used"]/(1024 ** 3)
        free = usage["free"]/(1024 ** 3)

        self.ui.used_text.setText(f"Used: {used:.2f} GB")
        self.ui.free_text.setText(f"Free: {free:.2f} GB")
        self.ui.disk_space_bar.setValue(int((used / total) * 100))

    def run_scan(self):
        # prevent multiple scans at once
        if self.scan_thread is not None and self.scan_thread.isRunning():
            return
        targets = get_cleanup_targets(
            include_temp = self.ui.temp_files_option.isChecked(),
            include_recycle = self.ui.recycle_bin_option.isChecked(),
            include_app_caches = self.ui.app_caches_option.isChecked(),
            include_logs = self.ui.log_files_option.isChecked(),
        )

        if len(targets) == 0:
            self.ui.status_text.setText("Status: No targets selected")
            parent = getattr(self.ui, "cleanup_page", None)
            QMessageBox.warning(parent, "No Targets Selected", "Please select at least one cleanup target to scan.")
            return

        self.scanning = True
        self.ui.summary_frame.setVisible(False)
        self.ui.status_text.setText("Status: Scanning...")
        self.ui.scan_button.setText("Cancel Scan")
        self.ui.scan_button.setEnabled(True)
        self.ui.clean_button.setEnabled(False)
        self.ui.items_found.setText("Items found: 0")
        self.ui.total_size.setText("Total size: 0 B")
        self.results_model.removeRows(0, self.results_model.rowCount())
        self.ui.scan_clean_progress.setMinimum(0)
        self.ui.scan_clean_progress.setMaximum(0)# pulse
        self.ui.scan_clean_progress.setValue(0)
        self.ui.scan_clean_progress.setVisible(True)

        self.scan_thread = QThread()
        self.scan_worker = ScanWorker(targets)
        self.scan_worker.moveToThread(self.scan_thread)

        self.scan_worker.finished.connect(self.on_scan_finished)
        self.scan_worker.error.connect(self.on_scan_error)
        self.scan_worker.finished.connect(self.scan_thread.quit)
        self.scan_worker.error.connect(self.scan_thread.quit)
        self.scan_thread.finished.connect(self.on_scan_done)
        self.scan_thread.started.connect(self.scan_worker.run)
        self.scan_thread.start()

    def on_scan_finished(self, results):
        self.scanning = False
        cancelled = bool(self.scan_worker and self.scan_worker.cancel_requested)
        self.results_model.beginResetModel()
        for item in results:
            name_item = QStandardItem(item["name"])
            name_item.setEditable(False)
            name_item.setToolTip(item["name"])
            name_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            name_item.setData(item["name"].lower(), Qt.ItemDataRole.UserRole)  # for case-insensitive sorting

            size_item = QStandardItem(self.size_format(item["size"]))
            size_item.setEditable(False)
            size_item.setData(item["size"], Qt.ItemDataRole.UserRole)
            size_item.setToolTip(self.size_format(item["size"]))
            size_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)

            modified_text = item["modified"].strftime("%d/%m/%Y %H:%M")
            modified_item = QStandardItem(modified_text)
            modified_item.setEditable(False)
            modified_item.setToolTip(modified_text)
            modified_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            modified_item.setData(item["modified"].timestamp(), Qt.ItemDataRole.UserRole)  # for proper date sorting

            category_item = QStandardItem(item["category"])
            category_item.setEditable(False)
            category_item.setToolTip(item["category"])
            category_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            category_item.setData(item["category"].lower(), Qt.ItemDataRole.UserRole)  # for sorting

            path_item = QStandardItem(item["path"])
            path_item.setEditable(False)
            path_item.setToolTip(item["path"])
            path_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            path_item.setData(item["path"].lower(), Qt.ItemDataRole.UserRole)

            self.results_model.appendRow(
                [name_item, size_item, modified_item, category_item, path_item]
            )
        self.results_model.endResetModel()

        timestamp = datetime.now()
        display_timestamp = timestamp.strftime("%d/%m/%Y %H:%M")
        total_items = len(results)
        total_size_bytes = sum(int(item.get("size", 0) or 0) for item in results)
        if cancelled:
            self.ui.status_text.setText("Status: Scan cancelled")
        else:
            self.ui.status_text.setText("Status: Completed")
            self.settings.setValue(self.LAST_SCAN_SETTINGS_KEY, display_timestamp)
            self.refresh_last_scan_text()
        self.ui.summary_frame.setVisible(True)
        self.ui.items_found.setText(f"Items found: {total_items}")
        self.ui.total_size.setText(f"Total size: {self.size_format(total_size_bytes)}")

        if not cancelled and results and cleanup_history_enabled():
            targets_text = ", ".join(sorted({item["category"] for item in results}))
            self.last_scan_id = save_cleanup_scan(timestamp, targets_text, len(results))

        self.ui.scan_button.setText("Scan")
        self.ui.scan_button.setEnabled(True)
        self.ui.clean_button.setEnabled(True)
        self.ui.scan_clean_progress.setVisible(False)
        self.update_disk_usage()
        if not cancelled and total_items == 0:
            parent = getattr(self.ui, "cleanup_page", None)
            QMessageBox.information(
                parent,
                "No Results Found",
                "The scan completed, but no cleanup items were found for the selected targets.",
            )        

    def on_scan_done(self):
        self.scan_thread = None
        self.scan_worker = None

    def on_scan_error(self, error):
        self.scanning = False
        self.ui.status_text.setText(f"Status: Scan error {error}")
        self.ui.scan_button.setText("Scan")
        self.ui.scan_button.setEnabled(True)
        self.ui.clean_button.setEnabled(True)
        self.ui.scan_clean_progress.setVisible(False)

    def clean_selected(self):
        if self.clean_thread is not None and self.clean_thread.isRunning():
            return

        selection = self.ui.resultsTable.selectionModel()
        if selection is None or not selection.hasSelection():
            parent = getattr(self.ui, "cleanup_page", None)
            QMessageBox.warning(parent, "No Files Selected", "Please select at least one file to clean up.")
            return

        # confirm deletion
        parent = getattr(self.ui, "cleanup_page", None)
        confirm = QMessageBox.question(
            parent,
            "Confirm Cleanup",
            f"Are you sure you want to delete the selected {len(selection.selectedRows())} files?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )

        if confirm != QMessageBox.StandardButton.Yes:
            return

        source_rows = {
            self.results_proxy.mapToSource(index).row()
            for index in selection.selectedRows()
        }

        entries = []
        for source_row in source_rows:
            path_item = self.results_model.item(source_row, 4)
            if path_item is None:
                continue
            size_item = self.results_model.item(source_row, 1)
            size_value = size_item.data(Qt.ItemDataRole.UserRole) if size_item is not None else 0
            entries.append({
                "row": source_row,
                "path": path_item.text(),
                "size": int(size_value or 0),
                }
            )

        if not entries:
            parent = getattr(self.ui, "cleanup_page", None)
            QMessageBox.warning(parent, "No Valid Files Found", "No valid files were found in the current selection of files.")
            return

        self.cleaning = True
        self.ui.status_text.setText("Status: Cleaning...")
        self.ui.scan_button.setEnabled(False)
        self.ui.clean_button.setText("Cancel")
        self.ui.clean_button.setEnabled(True)
        self.ui.scan_clean_progress.setMinimum(0)
        self.ui.scan_clean_progress.setMaximum(100)
        self.ui.scan_clean_progress.setValue(0)
        self.ui.scan_clean_progress.setVisible(True)

        self.clean_thread = QThread()
        self.clean_worker = CleanupWorker(entries)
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
        self.ui.status_text.setText(f"Status: Cleaning... ({current}/{total})")
        if total > 0:
            self.ui.scan_clean_progress.setValue(int(current / total * 100))

    def remove_result_rows(self, rows_to_delete):
        valid_rows = []
        for row in rows_to_delete or []:
            try:
                valid_rows.append(int(row))
            except (TypeError, ValueError):
                continue

        for row in sorted(set(valid_rows), reverse=True):
            if 0 <= row < self.results_model.rowCount():
                self.results_model.removeRow(row)

    def refresh_results_summary(self):
        remaining_items = self.results_model.rowCount()
        remaining_size_bytes = 0
        for row in range(remaining_items):
            size_item = self.results_model.item(row, 1)
            if size_item is not None:
                remaining_size_bytes += int(size_item.data(Qt.ItemDataRole.UserRole) or 0)

        self.ui.items_found.setText(f"Items found: {remaining_items}")
        self.ui.total_size.setText(f"Total size: {self.size_format(remaining_size_bytes)}")

    def find_result_row_by_path(self, path):
        if not path:
            return None

        target_path = str(path)
        for row in range(self.results_model.rowCount()):
            path_item = self.results_model.item(row, 4)
            if path_item is not None and path_item.text() == target_path:
                return row
        return None

    def mark_row_skipped(self, row):
        for column in range(self.results_model.columnCount()):
            item = self.results_model.item(row, column)
            if item is None:
                continue
            existing_tooltip = item.toolTip() or item.text()
            item.setToolTip(f"Skipped: {existing_tooltip}")

    def on_cleanup_finished(self, removed, size_deleted, rows_to_delete, failed_entries=None):
        self.cleaning = False
        cancelled = bool(self.clean_worker and self.clean_worker.cancel_requested)
        removed = int(removed)
        size_deleted = int(size_deleted)
        rows_to_delete = rows_to_delete or []
        failed_entries = failed_entries or []

        if cancelled:
            self.remove_result_rows(rows_to_delete)
            self.refresh_results_summary()
            if hasattr(self.ui, "resultsTable"):
                self.ui.resultsTable.clearSelection()
            self.ui.status_text.setText(f"Status: Cancelled — {removed} file(s) removed")
        elif failed_entries:
            self.remove_result_rows(rows_to_delete)
            for failed_entry in failed_entries:
                row = self.find_result_row_by_path(failed_entry.get("path"))
                if row is not None:
                    self.mark_row_skipped(row)
            self.refresh_results_summary()
            if hasattr(self.ui, "resultsTable"):
                self.ui.resultsTable.clearSelection()
            self.ui.status_text.setText(
                f"Status: Removed {removed} files; {len(failed_entries)} file(s) could not be deleted"
            )
            self.update_disk_usage()
            self.notify_cleanup_completed(removed, size_deleted, failed_entries)
        else:
            self.remove_result_rows(rows_to_delete)
            self.refresh_results_summary()
            if hasattr(self.ui, "resultsTable"):
                self.ui.resultsTable.clearSelection()
            self.ui.status_text.setText(f"Status: Removed {removed} files")
            self.update_disk_usage()
            self.notify_cleanup_completed(removed, size_deleted)
        if self.last_scan_id is not None and removed > 0 and cleanup_history_enabled():
            update_cleanup_deleted(self.last_scan_id, removed, size_deleted)
            
        if self.results_model.rowCount() == 0:
            self.ui.summary_frame.setVisible(False)

        self.ui.scan_button.setEnabled(True)
        self.ui.clean_button.setText("Clean")
        self.ui.clean_button.setEnabled(True)
        self.ui.scan_clean_progress.setVisible(False)

    def notify_cleanup_completed(self, removed, size_deleted, failed_entries=None):
        failed_entries = failed_entries or []
        warning_text = ""
        if failed_entries:
            failure_count = len(failed_entries)
            warning_text = (
                "\n\nSome files could not be deleted.\n"
                f"Files skipped: {failure_count}"
            )
        message = (
            ("Cleanup completed successfully." if not failed_entries else "Cleanup completed with warnings.")
            + "\n\n"
            f"Items cleaned: {removed}\n"
            f"Space freed: {self.size_format(size_deleted)}"
            f"{warning_text}"
        )
        # get parent window via any UI widget (all are children of MainWindow)
        window = None
        try:
            window = self.ui.resultsTable.window()
        except:
            pass

        if not window:
            # fallback: show message with no parent (will still work, just not parented)
            QMessageBox.information(None, "Cleanup Complete", message)
            return

        window_visible = window.isVisible()
        window_minimized = bool(window.windowState() & Qt.WindowState.WindowMinimized)
        tray_icon = getattr(window, "tray_icon", None)

        # use tray notification if app is hidden
        if (not window_visible or window_minimized) and tray_icon and tray_icon.isVisible():
            tray_icon.showMessage(
                "Cleanup Complete",
                message,
                QSystemTrayIcon.MessageIcon.Information,
                5000,
            )
            return

        QMessageBox.information(window, "Cleanup Complete", message)

    def on_clean_done(self):
        self.clean_thread = None
        self.clean_worker = None

    def on_cleanup_error(self, error):
        self.cleaning = False
        self.ui.status_text.setText(f"Status: Cleanup error {error}")
        self.ui.scan_button.setEnabled(True)
        self.ui.clean_button.setText("Clean")
        self.ui.clean_button.setEnabled(True)
        self.ui.scan_clean_progress.setVisible(False)

    def size_format(self, size_bytes):
        if size_bytes >= 1024**3:
            return f"{size_bytes/(1024**3):.2f} GB"
        if size_bytes >= 1024**2:
            return f"{size_bytes/(1024**2):.2f} MB"
        if size_bytes >= 1024:
            return f"{size_bytes/1024:.2f} KB"
        return f"{size_bytes} B"