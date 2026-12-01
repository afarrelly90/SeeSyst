"""Dedicated, quiet upgrade workspace sharing Analysis' loaded observations."""
from datetime import datetime
from html import escape

from PySide6.QtCore import Qt, QObject, Signal, QRunnable, QThreadPool, QTimer, QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel, QPushButton, QComboBox,
    QSpinBox, QDoubleSpinBox, QLineEdit, QCheckBox, QTabWidget, QTextBrowser,
    QTableWidget, QTableWidgetItem, QHeaderView, QScrollArea, QApplication,
)

from app.services import ai_provider_service as ai
from app.services import bottleneck_service as adviser
from app.services import hardware_inventory as inventory
from app.services import hardware_prices as prices
from app.services import upgrade_catalog as catalog
from app.services.ai_report_format import report_html
from app.services.settings_service import app_settings


class JobSignals(QObject):
    finished = Signal(int, str, object)
    failed = Signal(int, str, str)


class Job(QRunnable):
    def __init__(self, generation, kind, function):
        super().__init__()
        self.generation, self.kind, self.function = generation, kind, function
        self.signals = JobSignals()

    def run(self):
        try:
            self.signals.finished.emit(self.generation, self.kind, self.function())
        except Exception as error:
            self.signals.failed.emit(self.generation, self.kind, str(error))
        finally:
            self.function = None  # Release captured request credentials promptly.


def label(text, parent=None):
    widget = QLabel(text, parent)
    widget.setTextFormat(Qt.TextFormat.PlainText)
    widget.setWordWrap(True)
    return widget


def browser(parent=None):
    widget = QTextBrowser(parent)
    widget.setOpenLinks(False)
    widget.setOpenExternalLinks(False)
    widget.document().setDocumentMargin(14)
    return widget


def table(headers, count, parent=None):
    widget = QTableWidget(count, len(headers), parent)
    widget.setHorizontalHeaderLabels(headers)
    widget.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
    widget.verticalHeader().hide()
    widget.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
    widget.setWordWrap(True)
    for row in range(count):
        for column in range(len(headers)):
            widget.setItem(row, column, QTableWidgetItem("—"))
    return widget


class BottlenecksPage(QWidget):
    back_requested = Signal()

    def __init__(self, analysis, monitoring, parent=None):
        super().__init__(parent)
        self.setObjectName("bottlenecks_page")
        self.analysis, self.monitoring = analysis, monitoring
        self.settings = app_settings()
        self.series = analysis.current_series or {}
        self.detected, self.dirty = {}, set()
        self.generation, self.busy, self.closed = 0, False, False
        self.reports, self.pending, self.offers = {}, {}, []
        self.pool = QThreadPool(self)
        self.pool.setMaxThreadCount(1)
        self.job = None
        self.preference_timer = QTimer(self)
        self.preference_timer.setSingleShot(True)
        self.preference_timer.timeout.connect(self.save_preferences)
        self.last_refresh = datetime.min
        outer = QVBoxLayout(self)
        outer.setContentsMargins(18, 14, 18, 14)
        heading = QHBoxLayout()
        back = QPushButton("Back to Analysis")
        back.clicked.connect(self.back_requested)
        heading.addWidget(back)
        heading.addStretch()
        self.range = QComboBox()
        self.range.addItems([analysis.ui.analysis_range_combo.itemText(index)
                             for index in range(analysis.ui.analysis_range_combo.count())])
        self.range.setCurrentText(analysis.ui.analysis_range_combo.currentText())
        self.range.currentTextChanged.connect(self.change_range)
        heading.addWidget(label("History period"))
        heading.addWidget(self.range)
        self.refresh = QPushButton("Refresh readings")
        self.refresh.clicked.connect(analysis.refresh)
        heading.addWidget(self.refresh)
        outer.addLayout(heading)
        title = label("Bottlenecks & upgrades")
        font = title.font()
        font.setPointSize(22)
        font.setBold(True)
        title.setFont(font)
        outer.addWidget(title)
        outer.addWidget(label("Find what may limit your workload, decide whether an upgrade is useful, and check the whole upgrade path."))
        self.snapshot = label("Waiting for Analysis readings. Set your hardware and goals before asking for advice.")
        outer.addWidget(self.snapshot)
        self.tabs = QTabWidget()
        outer.addWidget(self.tabs, 1)
        self._pressure_tab()
        self._profile_tab()
        self._advice_tab("needs", "Recommended upgrades")
        self._advice_tab("explore", "Explore upgrades")
        self._prices_tab()
        self.status = label("")
        outer.addWidget(self.status)
        analysis.series_updated.connect(self.accept_series)
        monitoring.stats_updated.connect(self.on_stats)
        if hasattr(monitoring, "data_cleared"):
            monitoring.data_cleared.connect(self.clear_data)
        analysis.ui.analysis_range_combo.currentTextChanged.connect(self.sync_range)
        self.clear_prices()
        self.accept_series(self.series)
        self.update_buttons()

    def _pressure_tab(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        self.headline, self.coverage = label(""), label("")
        layout.addWidget(self.headline)
        layout.addWidget(self.coverage)
        self.pressure_table = table(["Resource", "Observed reading", "Signal", "What to check"], 6)
        self.pressure_table.setFixedHeight(6 * 54 + 32)
        self.pressure_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Fixed)
        self.pressure_table.setColumnWidth(0, 100)
        for row in range(6):
            self.pressure_table.setRowHeight(row, 54)
        layout.addWidget(self.pressure_table, 1)
        self.paired, self.cooling = label(""), label("")
        layout.addWidget(self.paired)
        layout.addWidget(self.cooling)
        layout.addWidget(label(adviser.LIMITATION))
        next_button = QPushButton("Set hardware && goals →")
        next_button.clicked.connect(lambda: self.tabs.setCurrentWidget(self.profile_tab))
        layout.addWidget(next_button, alignment=Qt.AlignmentFlag.AlignLeft)
        layout.addStretch()
        self.tabs.addTab(page, "Measured pressure")

    def _profile_tab(self):
        self.profile_tab = QScrollArea()
        self.profile_tab.setWidgetResizable(True)
        body = QWidget()
        layout = QVBoxLayout(body)
        layout.addWidget(label("Check detected details and fill the unknowns. PSU, case clearance and BIOS compatibility cannot be certified automatically."))
        self.detect_button = QPushButton("Detect hardware")
        self.detect_button.clicked.connect(self.detect_hardware)
        self.detect_status = label("Hardware has not been detected in this session.")
        row = QHBoxLayout()
        row.addWidget(self.detect_button)
        row.addWidget(self.detect_status, 1)
        layout.addLayout(row)
        self.fields = {}
        grid = QGridLayout()
        definitions = [("cpu", "CPU"), ("gpu", "GPU(s)"), ("motherboard", "Motherboard / revision"),
                       ("system_model", "PC / laptop model"), ("psu_model", "Power supply model"),
                       ("case_cooler", "Case / cooler / clearance"), ("storage_notes", "Storage / available slots")]
        for index, (key, title) in enumerate(definitions):
            edit = QLineEdit()
            edit.setMaxLength(120)
            edit.setPlaceholderText("Unknown — add details if available")
            edit.textEdited.connect(lambda _text, name=key: self.profile_edited(name))
            self.fields[key] = edit
            row, column = index // 2, (index % 2) * 2
            grid.addWidget(label(title), row, column)
            grid.addWidget(edit, row, column + 1)
        self.device = QComboBox()
        self.device.addItems(["Unknown", "Desktop", "Laptop"])
        self.socket = QComboBox()
        self.socket.addItems(["Unknown", "AM4", "AM5", "LGA1151", "LGA1200", "LGA1700", "LGA1851"])
        self.ram_type = QComboBox()
        self.ram_type.addItems(["Unknown", "DDR3", "DDR4", "DDR5", "LPDDR4", "LPDDR5"])
        self.ram = QDoubleSpinBox()
        self.ram.setRange(0, 2048)
        self.ram.setSuffix(" GB")
        self.ram.setSpecialValueText("Unknown")
        self.psu = QSpinBox()
        self.psu.setRange(0, 3000)
        self.psu.setSingleStep(50)
        self.psu.setSuffix(" W")
        self.psu.setSpecialValueText("Unknown")
        for index, (title, widget, key) in enumerate((("Device type", self.device, "device_type"),
                ("CPU socket (confirm)", self.socket, "cpu_socket"), ("Memory type", self.ram_type, "ram_type"),
                ("Installed memory", self.ram, "ram_gb"), ("PSU rated power", self.psu, "psu_w")), len(definitions)):
            row, column = index // 2, (index % 2) * 2
            grid.addWidget(label(title), row, column)
            grid.addWidget(widget, row, column + 1)
            signal = widget.currentTextChanged if isinstance(widget, QComboBox) else widget.valueChanged
            signal.connect(lambda _value, name=key: self.profile_edited(name))
        layout.addLayout(grid)
        layout.addWidget(label("Your goals"))
        goals = QGridLayout()
        self.workload = QComboBox()
        self.workload.addItems(["Gaming", "General use", "Creative / rendering", "AI / compute"])
        self.resolution = QComboBox()
        self.resolution.addItems(["Not specified", "1920 × 1080", "2560 × 1440", "3840 × 2160", "3440 × 1440"])
        self.fps = QSpinBox()
        self.fps.setRange(0, 1000)
        self.fps.setSpecialValueText("Not specified")
        self.fps.setSuffix(" FPS / Hz")
        self.country = QComboBox()
        self.country.addItems(list(prices.COUNTRIES))
        self.currency = QComboBox()
        self.currency.addItems(["EUR", "GBP", "USD", "CAD", "AUD"])
        self.budget = QSpinBox()
        self.budget.setRange(0, 100000)
        self.budget.setSingleStep(50)
        self.budget.setSpecialValueText("Not set")
        self.notes = QLineEdit()
        self.notes.setMaxLength(300)
        self.notes.setPlaceholderText("Games / apps, symptoms, settings, ray tracing or VRAM needs")
        for index, (title, widget) in enumerate((("Workload", self.workload), ("Resolution target", self.resolution),
                ("Native FPS / refresh target", self.fps), ("Shopping country", self.country),
                ("Currency", self.currency), ("Whole-upgrade budget", self.budget), ("Workload / symptoms", self.notes))):
            row, column = index // 2, (index % 2) * 2
            goals.addWidget(label(title), row, column)
            goals.addWidget(widget, row, column + 1, 1, 3 if widget is self.notes else 1)
        layout.addLayout(goals)
        self.representative = QCheckBox("This history includes the workloads I want to improve")
        layout.addWidget(self.representative)
        for key in ("workload", "resolution", "country", "currency"):
            widget = getattr(self, key)
            value = str(self.settings.value("upgrades/" + key, widget.currentText()))
            if widget.findText(value) >= 0:
                widget.setCurrentText(value)
        for key in ("fps", "budget"):
            try:
                getattr(self, key).setValue(int(self.settings.value("upgrades/" + key, 0)))
            except (TypeError, ValueError):
                pass
        self.country.currentTextChanged.connect(self.country_changed)
        for key in ("workload", "resolution", "country", "currency", "fps", "budget", "notes", "representative"):
            widget = getattr(self, key)
            signal = (widget.currentTextChanged if isinstance(widget, QComboBox) else widget.valueChanged
                      if isinstance(widget, QSpinBox) else widget.toggled if isinstance(widget, QCheckBox) else widget.textChanged)
            signal.connect(self.inputs_changed)
        layout.addWidget(label("Hardware details and advice stay in this session. Only country, currency, budget and target preferences are remembered. No serial numbers, computer/user names or product IDs are collected."))
        layout.addStretch()
        self.profile_tab.setWidget(body)
        self.tabs.addTab(self.profile_tab, "Hardware && goals")

    def _advice_tab(self, mode, title):
        page = QWidget()
        layout = QVBoxLayout(page)
        if mode == "explore":
            row = QHBoxLayout()
            self.category = QComboBox()
            self.category.addItems(["GPU", "CPU", "Memory", "Storage"])
            self.candidate = QComboBox()
            self.candidate.setEditable(True)
            self.candidate.lineEdit().setMaxLength(120)
            row.addWidget(label("Upgrade to explore"))
            row.addWidget(self.category)
            row.addWidget(self.candidate, 1)
            price_button = QPushButton("Look up this part")
            price_button.clicked.connect(self.lookup_candidate)
            row.addWidget(price_button)
            self.category.currentTextChanged.connect(self.populate_candidates)
            self.candidate.currentTextChanged.connect(self.inputs_changed)
            layout.addLayout(row)
            self.compatibility_output = browser()
            self.compatibility_output.setMaximumHeight(150)
            layout.addWidget(self.compatibility_output)
        else:
            layout.addWidget(label("Telemetry first: ask whether an upgrade would help, which component to investigate, and what else must change. Keeping the current system is a valid recommendation."))
        setattr(self, mode + "_context", label("Uses your configured AI provider. Review Hardware & goals first."))
        getattr(self, mode + "_context").setFixedHeight(48)
        layout.addWidget(getattr(self, mode + "_context"))
        consent = QCheckBox("Send this snapshot to my AI provider")
        consent.setChecked(False)
        setattr(self, mode + "_consent", consent)
        layout.addWidget(consent)
        layout.addWidget(label("Includes hardware details, selected telemetry, app summaries and goals. Uses your provider account; API charges may apply. Requests run only when you choose the button below."))
        consent.toggled.connect(self.update_buttons)
        row = QHBoxLayout()
        run = QPushButton("Analyse measured needs" if mode == "needs" else "Compare upgrade options")
        setattr(self, mode + "_run", run)
        run.clicked.connect(lambda _checked=False, kind=mode: self.run_advice(kind))
        row.addWidget(run)
        copy = QPushButton("Copy advice")
        copy.clicked.connect(lambda _checked=False, kind=mode: QApplication.clipboard().setText(self.reports.get(kind, {}).get("text", "")))
        row.addWidget(copy)
        row.addStretch()
        layout.addLayout(row)
        output = browser()
        output.setPlainText("No advice requested yet. Requests run only when you choose the button above.")
        setattr(self, mode + "_output", output)
        layout.addWidget(output, 1)
        age_note = " Review overdue; check current manufacturer specifications." if catalog.context()["stale"] else ""
        layout.addWidget(label(f"Manufacturer reference set reviewed {catalog.REVIEWED}: selected desktop candidates, not a live market ranking or price feed. Exact part fit and performance need verification." + age_note))
        sources = QHBoxLayout()
        for name, url in (("NVIDIA specifications", catalog.NVIDIA), ("AMD GPU specifications", catalog.AMD_GPU), ("AMD CPU platforms", catalog.AMD_CPU), ("Intel platform", catalog.INTEL_CPU)):
            button = QPushButton(name)
            button.clicked.connect(lambda _checked=False, destination=url: QDesktopServices.openUrl(QUrl(destination)))
            sources.addWidget(button)
        layout.addLayout(sources)
        self.tabs.addTab(page, title)

    def _prices_tab(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.addWidget(label("Search an exact part/model. Retailer searches need no API account. Optional eBay API results need your own application access token and production Browse API access; this is separate from your AI key."))
        row = QHBoxLayout()
        self.price_query = QLineEdit()
        self.price_query.setMaxLength(120)
        self.price_query.setPlaceholderText("Exact GPU / CPU / RAM kit / SSD model")
        row.addWidget(self.price_query, 1)
        retail, ebay = QPushButton("Search retailers"), QPushButton("Search eBay")
        retail.clicked.connect(lambda: self.search_retail(True))
        ebay.clicked.connect(lambda: self.search_retail(False))
        row.addWidget(retail)
        row.addWidget(ebay)
        layout.addLayout(row)
        token_row = QHBoxLayout()
        self.price_token = QLineEdit()
        self.price_token.setEchoMode(QLineEdit.EchoMode.Password)
        self.price_token.setMaxLength(8192)
        self.price_token.setPlaceholderText("Optional eBay application access token — session only")
        token_row.addWidget(self.price_token, 1)
        self.price_run = QPushButton("Find eBay offers")
        self.price_run.clicked.connect(self.find_prices)
        token_row.addWidget(self.price_run)
        help_button = QPushButton("API access requirements")
        help_button.clicked.connect(lambda: QDesktopServices.openUrl(QUrl(prices.API_HELP)))
        token_row.addWidget(help_button)
        layout.addLayout(token_row)
        self.price_context = label("")
        layout.addWidget(self.price_context)
        self.price_table = table(["Listing / model (verify)", "Item price", "Shipping", "Condition"], 5)
        for index in range(5):
            self.price_table.setRowHeight(index, 64)
        self.price_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        layout.addWidget(self.price_table, 1)
        self.open_offer = QPushButton("Open selected offer")
        self.open_offer.setEnabled(False)
        self.open_offer.clicked.connect(self.open_selected_offer)
        layout.addWidget(self.open_offer, alignment=Qt.AlignmentFlag.AlignLeft)
        self.use_price = QCheckBox("Use the selected listing as a price reference — I checked its exact model and condition")
        self.use_price.toggled.connect(self.inputs_changed)
        self.price_table.itemSelectionChanged.connect(self.inputs_changed)
        layout.addWidget(self.use_price)
        self.price_note = label("No live prices loaded. Offers may exclude shipping, tax/import charges or delivery restrictions. No currency conversion or whole-build total is inferred.")
        layout.addWidget(self.price_note)
        self.price_query.textChanged.connect(self.clear_prices)
        self.tabs.addTab(page, "Prices && sources")
        self.populate_candidates()

    def profile_edited(self, key):
        self.dirty.add(key)
        self.inputs_changed()

    def profile(self):
        result = dict(self.detected)
        result.update({key: inventory.text(widget.text()) for key, widget in self.fields.items()})
        result.update(device_type=self.device.currentText(), cpu_socket=self.socket.currentText(),
                      ram_type=self.ram_type.currentText(), ram_gb=self.ram.value() or None,
                      psu_w=self.psu.value() or None, user_overrides=sorted(self.dirty))
        live = getattr(self.monitoring, "latest_stats", {})
        result["currently_monitored_gpu"] = inventory.text(live.get("gpu_name"))
        result["currently_monitored_cpu"] = inventory.text(live.get("cpu_name"))
        return result

    def goals(self):
        return {"workload": self.workload.currentText(), "resolution": self.resolution.currentText(),
                "native_fps_target": self.fps.value() or None, "country": self.country.currentText(),
                "currency": self.currency.currentText(), "whole_upgrade_budget": self.budget.value() or None,
                "symptoms": inventory.text(self.notes.text(), 300), "representative_history_confirmed": self.representative.isChecked()}

    def snapshot_for(self, mode):
        candidate = self.candidate.currentText() if mode == "explore" else ""
        if candidate == "Suggest suitable options":
            candidate = ""
        result = adviser.payload(self.series, self.profile(), self.goals(), mode, candidate)
        result["price_reference"] = self.selected_price_reference()
        if mode == "explore":
            result["upgrade_category"] = self.category.currentText()
        return result

    def request_context(self, mode, config):
        return adviser.identity({"hardware": self.profile(), "goals": self.goals(),
                                 "range": self.range.currentText(), "mode": mode,
                                 "category": self.category.currentText() if mode == "explore" else "",
                                 "candidate": self.candidate.currentText() if mode == "explore" else "",
                                 "price_reference": self.selected_price_reference()}, config)

    def inputs_changed(self, *_args):
        if not hasattr(self, "explore_output"):
            return
        self.preference_timer.start(250)
        checks = adviser.compatibility(self.profile(), self.candidate.currentText())
        self.compatibility_output.setHtml("".join(f"<p><b>{escape(name)} — {escape(state)}:</b> {escape(detail)}</p>" for name, state, detail in checks))
        self.update_buttons()

    def save_preferences(self):
        for key in ("workload", "resolution", "country", "currency", "fps", "budget"):
            widget = getattr(self, key)
            value = widget.currentText() if isinstance(widget, QComboBox) else widget.value()
            if self.settings.value("upgrades/" + key) != value:
                self.settings.setValue("upgrades/" + key, value)

    def history_matches(self):
        context = getattr(self.analysis, "current_context", None)
        return bool(context and context[0] == self.range.currentText() and not self.analysis.series_loading)

    def update_buttons(self, *_args):
        if not hasattr(self, "price_run"):
            return
        config = ai.load_config(self.settings)
        try:
            config.validate()
            configured = config.local or ai.has_api_key(config)
        except (ValueError, OSError):
            configured = False
        for mode in ("needs", "explore"):
            button = getattr(self, mode + "_run")
            button.setEnabled(not self.busy and configured and self.history_matches() and getattr(self, mode + "_consent").isChecked())
            report = self.reports.get(mode)
            context = f"{config.label} / {config.model or 'choose a model in AI settings'} · {self.range.currentText()}"
            if report:
                same = report["identity"] == adviser.identity(self.snapshot_for(mode), config)
                context = (f"Advice: {report['provider']} / {report['model']} · {report['range']} · Generated {report['created']} · "
                           + ("Matching snapshot" if same else "Older inputs/readings — run again to update")
                           + f"\nNext request: {config.label} / {config.model}")
            else:
                context += " · No advice generated for this session"
            getattr(self, mode + "_context").setText(context)
            getattr(self, mode + "_context").setToolTip("AI destination: " + config.url)
        self.detect_button.setEnabled(not self.busy)
        self.price_run.setEnabled(not self.busy)

    def country_changed(self, country):
        self.currency.setCurrentText(prices.COUNTRIES[country][1])
        self.clear_prices()

    def populate_candidates(self, *_args):
        self.candidate.blockSignals(True)
        self.candidate.clear()
        self.candidate.addItem("Suggest suitable options")
        self.candidate.addItems([part["name"] for part in catalog.PARTS if part["kind"] == self.category.currentText()])
        self.candidate.blockSignals(False)
        self.inputs_changed()

    def sync_range(self, value):
        self.range.blockSignals(True)
        self.range.setCurrentText(value)
        self.range.blockSignals(False)
        self.update_buttons()

    def change_range(self, value):
        self.analysis.ui.analysis_range_combo.setCurrentText(value)

    def accept_series(self, series):
        if self.closed:
            return
        self.series = series or {}
        report = adviser.pressure(self.series)
        self.headline.setText(report["headline"])
        self.coverage.setText(report["coverage"])
        for index, row in enumerate(report["rows"]):
            for column, key in enumerate(("label", "reading", "status", "action")):
                item = self.pressure_table.item(index, column)
                if item.text() != row[key]:
                    item.setText(row[key])
                    item.setToolTip(row[key])
        self.paired.setText(report["paired"])
        self.cooling.setText(report["cooling"])
        self.snapshot.setText(f"{self.range.currentText()} · {report['coverage']} Hardware details describe this session; older readings may predate hardware changes.")
        self.last_refresh = datetime.now()
        self.update_buttons()

    def on_stats(self, _stats):
        if self.isVisible() and not self.window().isMinimized() and (datetime.now() - self.last_refresh).total_seconds() >= 30:
            if not self.analysis.series_loading:
                self.analysis.refresh()

    def showEvent(self, event):
        super().showEvent(event)
        if not self.detected and not self.busy and getattr(self.monitoring, "_consent_granted", True):
            QTimer.singleShot(0, self.detect_hardware)
        self.update_buttons()

    def start_job(self, kind, function):
        if self.busy or self.closed:
            return
        self.busy = True
        self.job = Job(self.generation, kind, function)
        self.job.signals.finished.connect(self.finished)
        self.job.signals.failed.connect(self.failed)
        self.pool.start(self.job)
        self.update_buttons()

    def detect_hardware(self):
        if self.busy:
            return
        self.detect_status.setText("Reading local hardware details…")
        self.start_job("inventory", inventory.collect)

    def apply_inventory(self, result):
        self.detected = result
        live = getattr(self.monitoring, "latest_stats", {})
        for key in self.fields:
            value = result.get(key, "")
            if key == "cpu":
                value = value or live.get("cpu_name", "")
            if key == "gpu":
                value = value or live.get("gpu_name", "")
            if key == "storage_notes":
                value = "; ".join(row.get("model", "") for row in result.get("storage", []))
            if key not in self.dirty:
                self.fields[key].setText(inventory.text(value))
        for key, widget in (("device_type", self.device), ("ram_type", self.ram_type), ("ram_gb", self.ram)):
            if key not in self.dirty:
                widget.blockSignals(True)
                if isinstance(widget, QComboBox):
                    widget.setCurrentText(result.get(key, "Unknown"))
                else:
                    widget.setValue(result.get(key, 0) or 0)
                widget.blockSignals(False)
        self.detect_status.setText("Detected locally; review unknowns and manually edited fields. " + ("Some Windows inventory classes were unavailable." if result.get("unavailable") else ""))
        self.inputs_changed()

    def run_advice(self, mode):
        if self.busy or not getattr(self, mode + "_consent").isChecked():
            return
        if not self.history_matches():
            self.status.setText("Wait for the selected history period to finish loading, or refresh its readings before requesting advice.")
            return
        profile = self.profile()
        if not profile.get("cpu") or not profile.get("gpu"):
            self.status.setText("Detect or enter the current CPU and GPU in Hardware & goals first.")
            return
        if mode == "needs" and not self.series.get("enough_data"):
            self.status.setText("More monitoring is needed for measured upgrade advice. Optional exploration can use hardware and goals with limited telemetry.")
            return
        if mode == "explore" and self.workload.currentText() == "Gaming" and (not self.fps.value() or self.resolution.currentText() == "Not specified"):
            self.status.setText("Set a resolution and native FPS/refresh target in Hardware & goals for a useful gaming comparison.")
            return
        try:
            config = ai.load_config(self.settings).validate()
            key = ai.get_api_key(config)
            if not key and not config.local:
                raise ValueError("Configure your AI key in Settings first.")
            snapshot = self.snapshot_for(mode)
            self.pending = {"mode": mode, "identity": adviser.identity(snapshot, config),
                            "context": self.request_context(mode, config)}
        except (OSError, ValueError, RuntimeError) as error:
            self.status.setText(str(error))
            return
        self.status.setText("Generating upgrade advice in the background. Existing advice remains visible.")
        self.start_job(mode, lambda: adviser.analyse(snapshot, config, key))

    def finished(self, generation, kind, result):
        self.busy = False
        self.job = None
        if generation != self.generation or self.closed:
            self.update_buttons()
            return
        if kind == "inventory":
            self.apply_inventory(result)
        elif kind == "prices":
            if self.pending.get("query") == self.price_query.text().strip() and self.pending.get("country") == self.country.currentText():
                self.show_prices(result)
        else:
            config = ai.load_config(self.settings)
            if self.pending.get("context") != self.request_context(kind, config):
                self.status.setText("Hardware, goals, provider or period changed during the request. The older response was discarded; run again when ready.")
                self.update_buttons()
                return
            self.reports[kind] = {"identity": self.pending["identity"], "text": result, "created": datetime.now().strftime("%d %b %H:%M"),
                                  "provider": config.label, "model": config.model, "range": self.range.currentText()}
            output = getattr(self, kind + "_output")
            position = output.verticalScrollBar().value()
            output.setHtml(report_html(result))
            output.verticalScrollBar().setValue(position)
            self.status.setText("Advice is ready. This is a snapshot, not verified compatibility or a purchase guarantee.")
        self.update_buttons()

    def failed(self, generation, kind, message):
        self.busy = False
        self.job = None
        if generation == self.generation and not self.closed:
            if kind == "inventory":
                self.detect_status.setText("Hardware detection was unavailable. Enter the models manually; monitoring is unchanged.")
            else:
                self.status.setText(message)
        self.update_buttons()

    def search_retail(self, retail):
        try:
            url = prices.search_url(self.price_query.text(), self.country.currentText(), retailer=retail)
        except ValueError as error:
            self.status.setText(str(error))
            return
        QDesktopServices.openUrl(QUrl(url))

    def clear_prices(self, *_args):
        self.offers = []
        if not hasattr(self, "price_table"):
            return
        self.open_offer.setEnabled(False)
        self.use_price.setChecked(False)
        self.price_context.setText("Shopping country: " + self.country.currentText() + ". Searches send only the part query and marketplace, not your hardware profile.")
        for row in range(5):
            for column in range(4):
                self.price_table.item(row, column).setText("—")

    def lookup_candidate(self):
        candidate = self.candidate.currentText().strip()
        if not candidate or candidate == "Suggest suitable options":
            self.status.setText("Choose or enter an exact component model before looking up prices.")
            return
        self.price_query.setText(candidate)
        self.tabs.setCurrentIndex(4)

    def selected_price_reference(self):
        row = self.price_table.currentRow()
        if self.use_price.isChecked() and 0 <= row < len(self.offers):
            offer = self.offers[row]
            return {key: offer[key] for key in ("title", "price", "shipping", "condition")} | {
                "user_checked_model_and_condition": True, "country": self.country.currentText(),
                "checked_at": getattr(self, "price_checked_at", ""),
                "scope": "One user-selected eBay listing, not a full upgrade bundle or whole-market best price. Fees/availability need checkout verification."}
        return None

    def find_prices(self):
        if self.busy:
            return
        query, country, token = self.price_query.text().strip(), self.country.currentText(), self.price_token.text().strip()
        if not query or not token:
            self.status.setText("Enter a model and an eBay application token, or use the retailer searches without a token.")
            return
        self.clear_prices()
        self.pending = {"query": query, "country": country}
        self.status.setText("Searching eBay offers…")
        self.start_job("prices", lambda: prices.fetch(query, country, token))

    def show_prices(self, result):
        self.offers = result["offers"]
        self.price_checked_at = result["checked_at"]
        self.price_context.setText(f"{result['country']} · {result['query']} · Checked {result['checked_at']} (UTC)")
        self.price_note.setText(result["note"])
        for row, offer in enumerate(self.offers):
            price = offer["price"]
            shipping = offer.get("shipping")
            values = (offer["title"], price["amount"] + " " + price["currency"],
                      shipping["amount"] + " " + shipping["currency"] if shipping else "Not supplied", offer["condition"])
            for column, value in enumerate(values):
                self.price_table.item(row, column).setText(value)
                self.price_table.item(row, column).setToolTip(value)
        self.open_offer.setEnabled(bool(self.offers))
        self.status.setText("Offers loaded; verify the exact model and total checkout cost." if self.offers else "No usable offers returned. Try a more exact model or retailer searches.")

    def open_selected_offer(self):
        row = self.price_table.currentRow()
        if 0 <= row < len(self.offers):
            url = prices.offer_url(self.offers[row]["url"])
            if url:
                QDesktopServices.openUrl(QUrl(url))

    def clear_data(self):
        self.clear_advice()
        self.detected, self.dirty = {}, set()
        self.price_token.clear()
        self.notes.clear()
        for widget in self.fields.values():
            widget.clear()
        for widget in (self.device, self.socket, self.ram_type):
            widget.setCurrentText("Unknown")
        self.ram.setValue(0)
        self.psu.setValue(0)
        self.representative.setChecked(False)
        self.price_query.clear()
        self.candidate.setCurrentIndex(0)
        self.dirty.clear()
        self.clear_prices()
        self.accept_series({})
        self.status.setText("Hardware details and upgrade advice cleared.")

    def clear_advice(self):
        self.generation += 1
        self.pending, self.reports = {}, {}
        for mode in ("needs", "explore"):
            getattr(self, mode + "_output").setPlainText("Advice cleared.")
            getattr(self, mode + "_consent").setChecked(False)
        self.update_buttons()

    def shutdown(self):
        self.closed = True
        self.generation += 1
        self.preference_timer.stop()
        self.save_preferences()
        self.price_token.clear()
        self.pool.clear()
        self.pool.waitForDone()
