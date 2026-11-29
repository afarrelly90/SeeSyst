from PySide6.QtCore import QSettings
from app.pages.ai_settings_panel import AISettingsPanel
from app.pages.update_panel import UpdatePanel
from app.services.utilities import show_inline_status
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication, QMessageBox, QSizePolicy, QLabel
from app.services.settings_service import (
    apply_theme as set_app_theme,
    is_dark_mode,
    resolve_theme_name,
    can_startup,
    startup_on,
    set_startup,
    refresh_startup,
    CLEANUP_HISTORY_ENABLED_KEY,
    ALERT_HISTORY_ENABLED_KEY,
    REPORT_EXPORT_HISTORY_ENABLED_KEY,
)


class SettingsPage:
    STARTUP_UNAVAILABLE_TOOLTIP = "Run on startup is available in the packaged Windows app only."
    STARTUP_INITIALIZED = "startup/initialized"
    MONITORING_PAUSED_KEY = "monitoring/paused"

    def __init__(self, ui, monitoring_service, is_production: bool, clear_monitoring_cache=None, clear_analysis_cache=None):
        self.ui = ui
        self.monitoring_service = monitoring_service
        if getattr(monitoring_service, "background", False):
            monitoring_service.data_cleared.connect(self.on_data_deleted)

        self.is_production = is_production
        self.clear_monitoring_cache = clear_monitoring_cache
        self.clear_analysis_cache = clear_analysis_cache
        self.settings = QSettings("SeeSyst", "SeeSyst")
        self.setup_settings_controls()
        self.ai_panel = AISettingsPanel(self.ui.settings_page)
        self.ui.verticalLayout_39.insertWidget(1, self.ai_panel)
        self.update_panel = UpdatePanel(self.ui.settings_page, packaged=self.is_production)
        self.ui.verticalLayout_39.insertWidget(1, self.update_panel)
        self.data_status = QLabel(self.ui.controls_frame)
        self.data_status.setWordWrap(True)
        self.ui.verticalLayout_37.addWidget(self.data_status)

    def shutdown(self):
        self.ai_panel.shutdown()
        self.update_panel.shutdown()

    def setup_settings_controls(self):
        self.load_settings()

        # temperature display celsius or fahrenheit
        self.ui.display_options.currentTextChanged.connect(self.on_temp_changed)
        self.on_temp_changed(self.ui.display_options.currentText())

        for option in (self.ui.auto_option, self.ui.dark_option, self.ui.light_option):
            option.toggled.connect(lambda checked, page=self: checked and page.on_theme_changed())
        self.ui.startup_option.toggled.connect(self.on_startup_changed)

        for checkbox, key in self.logging_toggles():
            checkbox.toggled.connect(lambda checked, setting_key=key: self.on_logging_toggled(setting_key, checked))

        self.ui.pause_monitoring_button.clicked.connect(self.on_pause_monitoring_clicked)
        self.update_pause_monitoring_button()

        self.ui.delete_all_data_button.clicked.connect(self.on_delete_all_data_clicked)
        self.apply_sel_theme()


    def load_settings(self):
        temp_unit = self.settings.value("units/temperature", "C")
        theme_mode = self.settings.value("theme/mode", "auto")
        monitoring_paused = self.settings_bool(self.MONITORING_PAUSED_KEY, False)
        cleanup_history_enabled = self.settings_bool(CLEANUP_HISTORY_ENABLED_KEY, True)
        alert_history_enabled = self.settings_bool(ALERT_HISTORY_ENABLED_KEY, True)
        report_export_history_enabled = self.settings_bool(REPORT_EXPORT_HISTORY_ENABLED_KEY, True)

        self.ui.display_options.blockSignals(True)
        try:
            self.set_temp_opt(temp_unit)
        finally:
            self.ui.display_options.blockSignals(False)

        self.ui.auto_option.blockSignals(True)
        self.ui.dark_option.blockSignals(True)
        self.ui.light_option.blockSignals(True)
        self.ui.startup_option.blockSignals(True)
        for checkbox, _ in self.logging_toggles():
            checkbox.blockSignals(True)
        try:
            self.set_theme_opt(theme_mode)
            self.set_startup_opt()
            self.apply_paused_setting(monitoring_paused)
            self.set_logging_options(
                cleanup_history_enabled=cleanup_history_enabled,
                alert_history_enabled=alert_history_enabled,
                report_export_history_enabled=report_export_history_enabled,
            )
        finally:
            self.ui.auto_option.blockSignals(False)
            self.ui.dark_option.blockSignals(False)
            self.ui.light_option.blockSignals(False)
            self.ui.startup_option.blockSignals(False)
            for checkbox, _ in self.logging_toggles():
                checkbox.blockSignals(False)

    def logging_toggles(self):
        options = []
        cleanup_logging = getattr(self.ui, "cleanup_logging", None)
        alerts_logging = getattr(self.ui, "alerts_logging", None)
        reports_logging = getattr(self.ui, "reports_logging", None)
        if cleanup_logging is not None:
            options.append((cleanup_logging, CLEANUP_HISTORY_ENABLED_KEY))
        if alerts_logging is not None:
            options.append((alerts_logging, ALERT_HISTORY_ENABLED_KEY))
        if reports_logging is not None:
            options.append((reports_logging, REPORT_EXPORT_HISTORY_ENABLED_KEY))
        return options

    def set_logging_options(self, cleanup_history_enabled, alert_history_enabled, report_export_history_enabled):
        cleanup_logging = getattr(self.ui, "cleanup_logging", None)
        alerts_logging = getattr(self.ui, "alerts_logging", None)
        reports_logging = getattr(self.ui, "reports_logging", None)

        if cleanup_logging is not None:
            cleanup_logging.setChecked(bool(cleanup_history_enabled))
        if alerts_logging is not None:
            alerts_logging.setChecked(bool(alert_history_enabled))
        if reports_logging is not None:
            reports_logging.setChecked(bool(report_export_history_enabled))

    def on_logging_toggled(self, setting_key, checked):
        self.settings.setValue(setting_key, bool(checked))

    def settings_bool(self, key, default=False):
        raw = self.settings.value(key, default)
        if isinstance(raw, bool):
            return raw
        if isinstance(raw, str):
            return raw.strip().lower() in {"1", "true", "yes", "on"}
        return bool(raw)

    def apply_paused_setting(self, should_pause):
        is_paused = bool(getattr(self.monitoring_service, "is_paused", lambda: False)())
        if is_paused == should_pause:
            return

        if should_pause:
            pause = getattr(self.monitoring_service, "pause_monitoring", None)
            if callable(pause):
                pause()
                return
        else:
            resume = getattr(self.monitoring_service, "resume_monitoring", None)
            if callable(resume):
                resume()
                return

        toggle = getattr(self.monitoring_service, "toggle_monitoring", None)
        if callable(toggle):
            toggle()

    def set_theme_opt(self, theme_mode):
        if theme_mode == "dark":
            self.ui.dark_option.setChecked(True)
        elif theme_mode == "light":
            self.ui.light_option.setChecked(True)
        else:
            self.ui.auto_option.setChecked(True)

    def set_startup_opt(self):
        can_edit_startup = self.is_production and can_startup()
        self.ui.startup_option.setEnabled(can_edit_startup)

        if can_edit_startup:
            refresh_startup()
            if not self.settings.contains(self.STARTUP_INITIALIZED):
                if startup_on() or set_startup(True):
                    self.settings.setValue(self.STARTUP_INITIALIZED, True)
            self.ui.startup_option.setToolTip("")
            self.ui.startup_option.setChecked(startup_on())
            return

        self.ui.startup_option.setChecked(False)
        self.ui.startup_option.setToolTip(self.STARTUP_UNAVAILABLE_TOOLTIP)

    def set_temp_opt(self, temp_unit):
        combo = self.ui.display_options
        target = "fahrenheit" if temp_unit == "F" else "celsius"
        for index in range(combo.count()):
            if target in combo.itemText(index).lower():
                combo.setCurrentIndex(index)
                return

    def on_temp_changed(self, text):
        temp_unit = "F" if "fahrenheit" in text.lower() else "C"
        self.monitoring_service.set_temperature_unit(temp_unit)
        self.settings.setValue("units/temperature", temp_unit)

    def on_theme_changed(self):
        if not (self.ui.auto_option.isChecked() or self.ui.dark_option.isChecked() or self.ui.light_option.isChecked()):
            return
        selected_mode = self.theme_mode()
        self.settings.setValue("theme/mode", selected_mode)
        self.settings.sync()
        self.apply_sel_theme(selected_mode)

    def on_startup_changed(self, enabled):
        if not (self.is_production and can_startup()):
            return

        if set_startup(enabled):
            return

        self.ui.startup_option.blockSignals(True)
        try:
            self.ui.startup_option.setChecked(not enabled)
        finally:
            self.ui.startup_option.blockSignals(False)

        QMessageBox.warning(
            self.ui.settings_page,
            "SeeSyst",
            "Could not update startup settings. Please try running SeeSyst as administrator.",
        )

    def update_pause_monitoring_button(self):
        button = self.ui.pause_monitoring_button

        pause_icon = QIcon.fromTheme(QIcon.ThemeIcon.MediaPlaybackPause)
        resume_icon = QIcon.fromTheme(QIcon.ThemeIcon.MediaPlaybackStart)
        is_paused = bool(getattr(self.monitoring_service, "is_paused", lambda: False)())
        paused_hint = getattr(self.ui, "paused_hint_global", None)
        if is_paused:
            button.setText(" Resume Monitoring")
            button.setIcon(resume_icon)
            button.setToolTip("Monitoring is paused. Click to resume.")
            if paused_hint is not None:
                paused_hint.setVisible(True)
        else:
            button.setText(" Pause Monitoring")
            button.setIcon(pause_icon)
            button.setToolTip("Monitoring is running. Click to pause.")
            if paused_hint is not None:
                paused_hint.setVisible(False)


    def on_pause_monitoring_clicked(self):
        is_paused = bool(getattr(self.monitoring_service, "is_paused", lambda: False)())
        if not is_paused:
            confirmation = QMessageBox(self.ui.settings_page)
            confirmation.setIcon(QMessageBox.Icon.Warning)
            confirmation.setWindowTitle("Pause Monitoring")
            confirmation.setText(
                "Pausing monitoring will stop collecting live system stats, stop chart updates, and temporarily stop saving new entries until you resume. Continue?"
            )
            confirmation.setStandardButtons(
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
            )
            confirmation.setDefaultButton(QMessageBox.StandardButton.No)
            yes_button = confirmation.button(QMessageBox.StandardButton.Yes)
            if yes_button is not None:
                yes_button.setText("Pause")

            if confirmation.exec() != QMessageBox.StandardButton.Yes:
                return

        toggle = getattr(self.monitoring_service, "toggle_monitoring", None)
        if callable(toggle):
            toggle()
        else:
            if bool(getattr(self.monitoring_service, "is_paused", lambda: False)()):
                resume = getattr(self.monitoring_service, "resume_monitoring", None)
                if callable(resume):
                    resume()
            else:
                pause = getattr(self.monitoring_service, "pause_monitoring", None)
                if callable(pause):
                    pause()

        self.settings.setValue(
            self.MONITORING_PAUSED_KEY,
            bool(getattr(self.monitoring_service, "is_paused", lambda: False)()),
        )
        self.update_pause_monitoring_button()

    def show_data_status(self, message):
        self.last_data_status = message
        label = getattr(self, "data_status", None)
        if label is not None:
            label.setText(message)
        show_inline_status(self.ui.settings_page, message)

    def on_data_deleted(self):
        for callback in (getattr(self, "clear_monitoring_cache", None), getattr(self, "clear_analysis_cache", None)):
            if callable(callback):
                callback()
        self.show_data_status("All saved monitoring and history data has been deleted.")

    def on_delete_all_data_clicked(self):
        has_data_to_delete = getattr(self.monitoring_service, "has_data_to_delete", None)
        if callable(has_data_to_delete) and not has_data_to_delete():
            self.show_data_status("There is no saved data to delete.")
            return

        confirmation = QMessageBox(self.ui.settings_page)
        confirmation.setIcon(QMessageBox.Icon.Warning)
        confirmation.setWindowTitle("Delete All Data")
        confirmation.setText("Are you sure you want to delete all saved monitoring and history data?")
        confirmation.setInformativeText("This action cannot be undone.")
        confirmation.setStandardButtons(
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.Cancel
        )
        yes_button = confirmation.button(QMessageBox.StandardButton.Yes)
        if yes_button is not None:
            yes_button.setText("Delete All")

        cancel_button = confirmation.button(QMessageBox.StandardButton.Cancel)
        if cancel_button is not None:
            cancel_button.setText("Keep Data")
        confirmation.setDefaultButton(QMessageBox.StandardButton.Cancel)

        if confirmation.exec() != QMessageBox.StandardButton.Yes:
            return

        delete_all = getattr(self.monitoring_service, "delete_all_data", None)
        if not callable(delete_all):
            QMessageBox.warning(
                self.ui.settings_page,
                "Delete All Data",
                "Delete all data is not available here.",
            )
            return

        try:
            result = delete_all()
            if result is False:
                # The worker emits data_cleared only after the transaction commits.
                return
            clear_monitoring_cache = getattr(self, "clear_monitoring_cache", None)
            if callable(clear_monitoring_cache):
                clear_monitoring_cache()
            clear_analysis_cache = getattr(self, "clear_analysis_cache", None)
            if callable(clear_analysis_cache):
                clear_analysis_cache()
        except Exception as exc:
            QMessageBox.warning(
                self.ui.settings_page,
                "Delete All Data",
                f"Could not delete data: {exc}",
            )
            return

        self.show_data_status("All saved monitoring and history data has been deleted.")

    def theme_mode(self):
        if self.ui.dark_option.isChecked():
            return "dark"
        if self.ui.light_option.isChecked():
            return "light"
        return "auto"

    def apply_sel_theme(self, theme_mode=None):
        selected_mode = self.theme_mode() if theme_mode is None else theme_mode
        if selected_mode == "auto":
            theme_name = "dark" if is_dark_mode() else "light"
        else:
            theme_name = resolve_theme_name(selected_mode)

        app = QApplication.instance()
        if app is not None:
            set_app_theme(app, theme_name, is_production=self.is_production)
