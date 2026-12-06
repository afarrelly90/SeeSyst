# app/mainWindow.py
# main application window managing navigation and pages
import os
import sys
from PySide6.QtWidgets import QMainWindow, QSystemTrayIcon, QMenu, QApplication, QMessageBox, QToolTip, QToolButton
from PySide6.QtCore import QPropertyAnimation, QEasingCurve, QSize
from PySide6.QtCore import QSettings
from app.pages.analysis_page import AnalysisPage
from ui.form_ui import Ui_MainWindow

from app.services.monitoring_service import MonitoringService
from app.pages.monitoring_page import StatsPage
from app.services.system_service import debug_list_sensors
from app.pages.dash_page import DashPage
from app.pages.cleanup_page import CleanupPage
from app.pages.history_page import HistoryPage
from app.pages.settings_page import SettingsPage
from app.pages.motion import fade_in
from app.services.alert_service import AlertService
from PySide6.QtCore import Qt
from PySide6.QtGui import QIcon, QAction
ALWAYS_CONSENT_PROMPT = False # for demo purposes (saves on first consent normally)

class MainWindow(QMainWindow):
    TELEMETRY_CONSENT_KEY = "privacy/telemetry_local_storage_consent"

    def __init__(self):
        super().__init__()
        self.startup_cancelled = False

        self.ui = Ui_MainWindow()
        self.ui.setupUi(self)
        self.setWindowTitle("SeeSyst")
        self.dashboard_button_text = self.ui.dash_button.text()
        self.dashboard_alert_marker = False

        # set icon with path handling for PyInstaller
        if getattr(sys, 'frozen', False):
            base_path = sys._MEIPASS
        else:
            base_path = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        icon_path = os.path.join(base_path, "icons", "SeeSyst.png")
        self.setWindowIcon(QIcon(icon_path))
        self.install_bottlenecks_navigation(base_path)
        self.settings = QSettings("SeeSyst", "SeeSyst")

        # background monitoring always running
        self.monitoring_service = MonitoringService(auto_start=False, require_consent=True)
        self.alert_service = AlertService()

        # pages
        self.dash_page = DashPage(self.ui, self.monitoring_service, self.alert_service)
        self.monitoring_page = StatsPage(self.ui, self.monitoring_service)
        self.cleanup_page = CleanupPage(self.ui)
        self.analysis_page = AnalysisPage(self.ui, self.monitoring_service)
        if hasattr(self.analysis_page, "bottlenecks_button"):
            self.analysis_page.bottlenecks_button.setIcon(self.ui.bottlenecks_button.icon())
        self.bottlenecks_page = None
        if hasattr(self.analysis_page, "bottlenecks_requested"):
            self.analysis_page.bottlenecks_requested.connect(self.open_bottlenecks)
        self.history_page = HistoryPage(self.ui)
        # navigation
        self.ui.sidebar_button.clicked.connect(self.minMax_sidebar)
        self.ui.dash_button.clicked.connect(lambda: self.show_page(self.ui.dash_page, self.ui.dash_button))
        self.ui.monitoring_button.clicked.connect(lambda: self.show_page(self.ui.monitoring_page, self.ui.monitoring_button))
        self.ui.settings_button.clicked.connect(lambda: self.show_page(self.ui.settings_page, self.ui.settings_button))
        self.ui.cleanup_button.clicked.connect(lambda: self.show_page(self.ui.cleanup_page, self.ui.cleanup_button))
        self.ui.history_button.clicked.connect(lambda: self.show_page(self.ui.history_page, self.ui.history_button))
        self.ui.analysis_button.clicked.connect(lambda: self.show_page(self.ui.analysis_page, self.ui.analysis_button))
        self.ui.bottlenecks_button.clicked.connect(self.open_bottlenecks)
        self.ui.stacked_widget.currentChanged.connect(self.animate_page_change)

        # only enable tray in production (frozen exe), not in development
        self.is_production = getattr(sys, 'frozen', False)
        self.notification_tray_icon = None
        clear_monitoring_cache = getattr(self.monitoring_page, "clear_history_cache", None)
        if not callable(clear_monitoring_cache):
            clear_monitoring_cache = lambda: None
        def clear_analysis_cache():
            callback = getattr(self.analysis_page, "clear_ai_cache", None)
            if callable(callback):
                callback()
            if self.bottlenecks_page is not None:
                self.bottlenecks_page.clear_advice()

        # settings page logic
        self.settings_page = SettingsPage(
            self.ui,
            self.monitoring_service,
            self.is_production,
            clear_monitoring_cache=clear_monitoring_cache,
            clear_analysis_cache=clear_analysis_cache,
        )

        if hasattr(self.settings_page, "ai_panel"):
            self.settings_page.ai_panel.configuration_changed.connect(self.analysis_page.on_ai_configuration_changed)
        if hasattr(self.settings_page, "update_panel"):
            self.settings_page.update_panel.restart_requested.connect(self.quit_application)
            self.settings_page.update_panel.can_restart = self.update_restart_is_safe

        if self.is_production:
            # system tray setup (only in production)
            self.setup_system_tray(icon_path)
            self.force_close = False
            self.monitoring_service.stats_updated.connect(self.update_tray_tooltip)
        else:
            if QSystemTrayIcon.isSystemTrayAvailable():
                self.setup_notification_tray(icon_path)
                print("running in dev mode with a status tray icon")
            else:
                print("running in dev mode tray feature disabled")

        self.monitoring_service.stats_updated.connect(self.handle_sustained_alerts)
        if self.telemetry_consent_granted():
            self.start_monitoring()
        else:
            self.request_telemetry_consent()
        if hasattr(self.monitoring_service, "collection_failed"):
            self.monitoring_service.collection_failed.connect(
                lambda error: self.statusBar().showMessage(f"Monitoring unavailable: {error}", 0))
            self.monitoring_service.stats_updated.connect(lambda _stats: self.statusBar().clearMessage())
        QApplication.instance().aboutToQuit.connect(self.shutdown_workers)

    def telemetry_consent_granted(self):
        if ALWAYS_CONSENT_PROMPT:
            return False
        raw = self.settings.value(self.TELEMETRY_CONSENT_KEY, False)
        if isinstance(raw, bool):
            return raw
        return bool(raw)

    def set_telemetry_consent(self, granted):
        self.settings.setValue(self.TELEMETRY_CONSENT_KEY, bool(granted))

    def request_telemetry_consent(self):
        if self.telemetry_consent_granted():
            self.start_monitoring()
            return True

        dialog = QMessageBox(None)
        dialog.setIcon(QMessageBox.Icon.Information)
        dialog.setWindowTitle("Welcome to SeeSyst")
        dialog.setText(
            "SeeSyst monitors your system and saves hardware readings and top-app resource summaries to an encrypted local database on this machine only."
        )
        dialog.setInformativeText(
            "All data is saved locally and can be deleted anytime in the settings menu. Click I consent to start monitoring."
        )
        consent_button = dialog.addButton("I consent", QMessageBox.ButtonRole.AcceptRole)
        dialog.addButton("Not now", QMessageBox.ButtonRole.RejectRole)
        dialog.setWindowModality(Qt.WindowModality.ApplicationModal)
        dialog.raise_()
        dialog.activateWindow()
        dialog.exec()

        if dialog.clickedButton() is consent_button:
            self.set_telemetry_consent(True)
            self.start_monitoring()
            return True

        #in development keep the app open so startup never appears to fail silently
        self.startup_cancelled = bool(self.is_production)
        return False

    def start_monitoring(self):
        grant = getattr(self.monitoring_service, "grant_consent", None)
        if callable(grant):
            paused = str(self.settings.value("monitoring/paused", False)).lower() in ("true", "1", "yes")
            grant(resume=not paused)
            self.settings_page.update_pause_monitoring_button()
            return
        resume = getattr(self.monitoring_service, "resume_monitoring", None)
        if callable(resume):
            resume()

    def is_dashboard_visible(self):
        ui = getattr(self, "ui", None)
        if ui is None or not hasattr(ui, "stacked_widget") or not hasattr(ui, "dash_page"):
            return False
        return ui.stacked_widget.currentWidget() is ui.dash_page

    def set_dashboard_alert_marker(self, enabled):
        if enabled:
            self.ui.dash_button.setText(f"{self.dashboard_button_text} (!)")
        else:
            self.ui.dash_button.setText(self.dashboard_button_text)
        self.dashboard_alert_marker = enabled

    def setup_system_tray(self, icon_path):
        self.tray_icon = QSystemTrayIcon(self)
        self.tray_icon.setIcon(QIcon(icon_path))
        self.notification_tray_icon = self.tray_icon

        tray_menu = QMenu()

        # restore
        restore_action = QAction("Restore", self)
        restore_action.triggered.connect(self.show_normal)
        tray_menu.addAction(restore_action)

        # quit
        quit_action = QAction("Quit", self)
        quit_action.triggered.connect(self.quit_application)
        tray_menu.addAction(quit_action)

        self.tray_icon.setContextMenu(tray_menu)
        self.tray_icon.activated.connect(self.tray_icon_activated)

        # onluy show tray icon if system tray is available
        if QSystemTrayIcon.isSystemTrayAvailable():
            self.tray_icon.show()
            print("system tray icon created successfully")

    def setup_notification_tray(self, icon_path):
        self.notification_tray_icon = QSystemTrayIcon(self)
        self.notification_tray_icon.setIcon(QIcon(icon_path))
        self.notification_tray_icon.show()

    def tray_icon_activated(self, reason):
        if reason == QSystemTrayIcon.ActivationReason.DoubleClick:
            self.show_normal()

    def handle_sustained_alerts(self, stats):
        events = self.alert_service.process_stats(stats)
        if events and not self.is_dashboard_visible() and hasattr(self, "ui"):
            self.set_dashboard_alert_marker(True)

        for event in events:
            self.show_alert_notification(event)

    def show_alert_notification(self, event):
        title, message = self.alert_service.create_notification_message(event,
            self.monitoring_service.format_temperature, )

        # Alerts stay in the dashboard/history and the existing status bar.
        self.statusBar().showMessage(f"{title}: {message}", 10000)

    def update_tray_tooltip(self, stats):
        if not self.is_production or not hasattr(self,"tray_icon"):
            return

        parts = []
        temp_unit_label = self.monitoring_service.get_temp_unit_label(degree_symbol=False)
        entries = [
            ("CPU", stats.get("cpu"), "%"),
            ("CPU Temp", stats.get("cpu_temp"), temp_unit_label),
            ("GPU", stats.get("gpu"), "%"),
            ("GPU Temp", stats.get("gpu_temp"), temp_unit_label),
            ("RAM", stats.get("ram"), "%"),
        ]

        for label, value, suffix in entries:
            if value is not None:
                if "Temp" in label:
                    converted = self.monitoring_service.convert_temperature(value)
                    if converted is not None:
                        parts.append(f"{label} {converted:.1f}{suffix}")
                        continue
                parts.append(f"{label} {value}{suffix}")

        if parts:
            self.tray_icon.setToolTip(" | ".join(parts))
    def show_normal(self):
        self.show()
        self.setWindowState(Qt.WindowState.WindowNoState)  # clear min or maxxed state
        self.activateWindow()

    def changeEvent(self, event):
        if event.type() == event.Type.WindowStateChange:
            if self.windowState() & Qt.WindowState.WindowMinimized:
                QToolTip.hideText()
                # only minimize to tray in production mode
                if self.is_production and QSystemTrayIcon.isSystemTrayAvailable():
                    event.ignore()
                    self.hide()
                    return
        super().changeEvent(event)

    def install_bottlenecks_navigation(self, base_path):
        """Extend the generated sidebar without losing it on UI regeneration."""
        template = self.ui.analysis_button
        button = QToolButton(self.ui.sidebar)
        button.setObjectName("bottlenecks_button")
        button.setText("  Bottlenecks")
        button.setToolTip("Bottlenecks and upgrade advice")
        button.setAccessibleName("Bottlenecks and upgrades")
        button.setSizePolicy(template.sizePolicy())
        button.setMaximumSize(template.maximumSize())
        button.setFont(template.font())
        button.setCursor(Qt.CursorShape.PointingHandCursor)
        button.setIcon(QIcon(os.path.join(base_path, "icons", "bottlenecks-icon.svg")))
        button.setIconSize(template.iconSize())
        button.setToolButtonStyle(template.toolButtonStyle())
        button.setCheckable(True)
        button.setAutoRaise(True)
        self.ui.sidebar_buttons.addButton(button)
        self.ui.verticalLayout.insertWidget(self.ui.verticalLayout.indexOf(template) + 1, button)
        self.ui.bottlenecks_button = button

    def open_bottlenecks(self):
        if self.bottlenecks_page is None:
            from app.pages.bottlenecks_page import BottlenecksPage
            self.bottlenecks_page = BottlenecksPage(self.analysis_page, self.monitoring_service, self.ui.stacked_widget)
            self.ui.stacked_widget.addWidget(self.bottlenecks_page)
            self.bottlenecks_page.back_requested.connect(lambda: self.show_page(self.ui.analysis_page, self.ui.analysis_button))
            if hasattr(self.settings_page, "ai_panel"):
                self.settings_page.ai_panel.configuration_changed.connect(self.bottlenecks_page.update_buttons)
        self.show_page(self.bottlenecks_page, self.ui.bottlenecks_button)
        if not self.analysis_page.series_loading:
            self.analysis_page.refresh()

    def update_restart_is_safe(self):
        if getattr(getattr(self, "bottlenecks_page", None), "busy", False):
            return False
        if getattr(self.analysis_page, "ai_in_progress", False) or getattr(self.analysis_page, "series_loading", False):
            return False
        return not any(thread is not None and thread.isRunning() for thread in
                       (getattr(self.cleanup_page, "scan_thread", None), getattr(self.cleanup_page, "clean_thread", None)))

    def shutdown_workers(self):
        for component in (getattr(self, "bottlenecks_page", None), getattr(self, "analysis_page", None), getattr(self, "cleanup_page", None), getattr(self, "settings_page", None), getattr(self, "monitoring_service", None)):
            shutdown = getattr(component, "shutdown", None)
            if callable(shutdown):
                shutdown()

    def closeEvent(self, event):
        # in development mode always close normally
        if not self.is_production or self.force_close:
            self.shutdown_workers()
            event.accept()
            return

        if QSystemTrayIcon.isSystemTrayAvailable():
            event.ignore()
            self.hide()
            QToolTip.hideText()
        else:
            self.shutdown_workers()
            event.accept()

    def quit_application(self):
        if self.is_production:
            self.force_close = True
            self.tray_icon.hide()
        QApplication.quit()

    def minMax_sidebar(self):
        # determine target size
        current_width = self.ui.sidebar.width()
        target_width = 50 if current_width > 50 else 250

        self.sidebar_animation = QPropertyAnimation(self.ui.sidebar, b"maximumSize")
        self.sidebar_animation.setDuration(150)
        self.sidebar_animation.setEasingCurve(QEasingCurve.Linear)  # smooth easing
        current_max_size = self.ui.sidebar.maximumSize()
        self.sidebar_animation.setStartValue(current_max_size)
        self.sidebar_animation.setEndValue(QSize(target_width, current_max_size.height()))

        self.sidebar_animation.start()

    def animate_page_change(self, _index):
        if self.isVisible():
            fade_in(self.ui.stacked_widget.currentWidget())

    def show_page(self, page_widget, button):
        self.ui.stacked_widget.setCurrentWidget(page_widget)
        if hasattr(self.ui, "dash_page") and page_widget is self.ui.dash_page and self.dashboard_alert_marker:
            self.set_dashboard_alert_marker(False)
        button.setChecked(True)
