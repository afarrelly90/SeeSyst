"""Dedicated, quiet upgrade workspace sharing Analysis' loaded observations."""
from datetime import datetime, timezone

from PySide6.QtCore import Qt, QObject, Signal, QRunnable, QThreadPool, QTimer, QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel, QPushButton, QComboBox,
    QSpinBox, QDoubleSpinBox, QLineEdit, QCheckBox, QTabWidget,
    QTableWidget, QTableWidgetItem, QHeaderView, QApplication, QButtonGroup,
)

from app.services import ai_provider_service as ai
from app.services import bottleneck_service as adviser
from app.services import hardware_inventory as inventory
from app.services import hardware_prices as prices
from app.services import upgrade_catalog as catalog
from app.pages.upgrade_widgets import (Card, Disclosure, ResourceCard, AdviceView, CompatibilityView, OfferCard, scroll_page, text_label, tone,
                                       SensorAccessBanner, PerformanceChecks, SessionList, sensor_status)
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


def field_cell(title, widget):
    body = QWidget()
    body.setProperty("upRole", "canvas")
    layout = QVBoxLayout(body)
    layout.setContentsMargins(0, 0, 0, 0)
    layout.setSpacing(5)
    layout.addWidget(text_label(title, "eyebrow"))
    widget.setMinimumWidth(0)
    layout.addWidget(widget)
    return body


def run_performance_checks():
    from app.services import performance_checks
    return performance_checks.run_checks()


def read_game_sessions(start, end):
    from app.services import game_sessions
    return game_sessions.read_sessions(start, end, limit=SessionList.slots)


def extra_readings(statistics):
    """Busiest core, power draw and GPU limits, when the sensors provide them."""
    source = statistics.get("game") if (statistics.get("game") or {}).get("sample_count", 0) >= 100 else statistics
    metrics = (source or {}).get("metrics", {})
    parts = []

    def item(key):
        value = metrics.get(key, {})
        return value if value.get("count", 0) >= 20 else None

    core = item("cpu_core_max")
    if core:
        parts.append(f"Busiest processor core maxed out {core['high_count'] / core['count']:.0%} of the time")
    for key, name in (("cpu_power", "Processor power"), ("gpu_power", "Graphics card power")):
        power = item(key)
        if power:
            parts.append(f"{name} {power['sum'] / power['count']:.0f} W average, {power['max']:.0f} W peak")
    for key, name in (("gpu_power_limited", "at its power limit"), ("gpu_thermal_limited", "slowed by heat")):
        flag = item(key)
        if flag and flag["high_count"]:
            parts.append(f"Graphics card {name} {flag['high_count'] / flag['count']:.0%} of the time")
    if not parts:
        return ""
    return ("While gaming: " if source is statistics.get("game") else "") + " · ".join(parts) + "."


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
        # Local reads (game sessions, settings checks) never wait behind an AI request.
        self.side_pool = QThreadPool(self)
        self.side_pool.setMaxThreadCount(1)
        self.side_jobs = {}
        self.sessions_revision = None
        self.checks_started = False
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
        outer.addWidget(label("See what limits your games, and what an upgrade would really need."))
        self.snapshot = text_label("Waiting for Analysis readings", "muted")
        outer.addWidget(self.snapshot)
        self.tabs = QTabWidget()
        outer.addWidget(self.tabs, 1)
        self._pressure_tab()
        self._profile_tab()
        self._advice_tabs()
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
        page, layout = scroll_page()
        self.sensor_banner = SensorAccessBanner(lambda url: QDesktopServices.openUrl(QUrl(url)))
        hero = Card()
        top = QHBoxLayout()
        top.addWidget(text_label("What limits your games", "eyebrow"), 1)
        self.verdict_badge = text_label("Waiting", "badge")
        top.addWidget(self.verdict_badge)
        hero.box.addLayout(top)
        self.headline = text_label("", "title")
        self.headline.setMinimumHeight(30)
        self.verdict_detail = text_label("")
        self.verdict_next = text_label("")
        self.verdict_also = text_label("", "muted")
        self.coverage = text_label("", "muted")
        for widget in (self.headline, self.verdict_detail, self.verdict_next, self.verdict_also, self.coverage):
            hero.box.addWidget(widget)
        actions = QHBoxLayout()
        advice_button = QPushButton("Get upgrade advice")
        advice_button.setProperty("upRole", "primary")
        advice_button.clicked.connect(lambda: self.tabs.setCurrentWidget(self.advice_tab))
        goals_button = QPushButton("Set your goals")
        goals_button.clicked.connect(lambda: self.tabs.setCurrentWidget(self.profile_tab))
        actions.addWidget(advice_button)
        actions.addWidget(goals_button)
        actions.addStretch()
        hero.box.addLayout(actions)
        self.hero = hero
        layout.addWidget(hero)
        layout.addWidget(self.sensor_banner)
        self.checks = PerformanceChecks()
        self.checks.refresh.clicked.connect(self.run_checks)
        layout.addWidget(self.checks)
        self.cards_title = text_label("How often each part was near its limit", "headline")
        layout.addWidget(self.cards_title)
        grid = QGridLayout()
        grid.setSpacing(12)
        self.resource_cards = {}
        for index, (key, name) in enumerate((("cpu_usage", "Processor"), ("gpu_usage", "Graphics card"),
                ("ram_usage", "Memory"), ("gpu_memory_usage", "Graphics memory"),
                ("disk_usage", "Storage space"), ("disk_active_time", "Disk activity"))):
            card = ResourceCard(name)
            self.resource_cards[key] = card
            grid.addWidget(card, index // 3, index % 3)
        layout.addLayout(grid)
        self.extra_readings = text_label("", "muted")
        layout.addWidget(self.extra_readings)
        self.sessions = SessionList()
        layout.addWidget(self.sessions)
        details = Disclosure("How this was worked out")
        self.paired, self.cooling = text_label("", "muted"), text_label("", "muted")
        details.content.addWidget(self.paired)
        details.content.addWidget(self.cooling)
        details.content.addWidget(text_label(adviser.LIMITATION, "muted"))
        details.content.addWidget(text_label("Historical readings may predate a hardware change. App pressure thresholds are investigation triggers, not hardware safety limits.", "muted"))
        self.pressure_table = table(["Resource", "Observed reading", "Signal", "What to check"], 6)
        self.pressure_table.setFixedHeight(6 * 54 + 32)
        self.pressure_table.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        for row in range(6):
            self.pressure_table.setRowHeight(row, 54)
        details.content.addWidget(self.pressure_table)
        layout.addWidget(details)
        layout.addStretch()
        self.tabs.addTab(page, "Overview")

    def _profile_tab(self):
        self.profile_tab, layout = scroll_page()
        goals_card = Card("1  Your target", "Choose the experience and budget you are aiming for.")
        self.workload, self.resolution = QComboBox(), QComboBox()
        self.workload.addItems(["Gaming", "General use", "Creative / rendering", "AI / compute"])
        self.resolution.addItems(["Not specified", "1920 × 1080", "2560 × 1440", "3840 × 2160", "3440 × 1440"])
        self.fps = QSpinBox()
        self.fps.setRange(0, 1000)
        self.fps.setSpecialValueText("Not specified")
        self.fps.setSuffix(" FPS / Hz")
        self.country, self.currency = QComboBox(), QComboBox()
        self.country.addItems(list(prices.COUNTRIES))
        self.currency.addItems(["EUR", "GBP", "USD", "CAD", "AUD"])
        self.budget = QSpinBox()
        self.budget.setRange(0, 100000)
        self.budget.setSingleStep(50)
        self.budget.setSpecialValueText("Not set")
        self.notes = QLineEdit()
        self.notes.setMaxLength(300)
        self.notes.setPlaceholderText("For example: stutters in a game, slow renders, or settings you want to use")
        grid = QGridLayout()
        grid.setSpacing(12)
        for index, (title, widget) in enumerate((("Main use", self.workload), ("Resolution", self.resolution),
                ("Native FPS / refresh target", self.fps), ("Shopping country", self.country),
                ("Total upgrade budget", self.budget), ("Budget currency", self.currency))):
            grid.addWidget(field_cell(title, widget), index // 3, index % 3)
        grid.addWidget(field_cell("What would you like to improve?", self.notes), 2, 0, 1, 3)
        goals_card.box.addLayout(grid)
        self.representative = QCheckBox("My recorded history includes this workload")
        goals_card.box.addWidget(self.representative)
        layout.addWidget(goals_card)
        hardware = Card("2  Your current system", "Check the detected models. You can correct any field.")
        row = QHBoxLayout()
        self.detect_button = QPushButton("Detect hardware")
        self.detect_button.clicked.connect(self.detect_hardware)
        self.detect_status = text_label("Not detected in this session", "muted")
        row.addWidget(self.detect_button)
        row.addWidget(self.detect_status, 1)
        hardware.box.addLayout(row)
        self.fields = {}
        for key in ("cpu", "gpu", "motherboard", "system_model", "psu_model", "case_cooler", "storage_notes"):
            edit = QLineEdit()
            edit.setMaxLength(120)
            edit.setPlaceholderText("Add if known")
            edit.textEdited.connect(lambda _text, name=key: self.profile_edited(name))
            self.fields[key] = edit
        self.device, self.socket, self.ram_type = QComboBox(), QComboBox(), QComboBox()
        self.device.addItems(["Unknown", "Desktop", "Laptop"])
        self.socket.addItems(["Unknown", "AM4", "AM5", "LGA1151", "LGA1200", "LGA1700", "LGA1851"])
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
        for key, widget in (("device_type", self.device), ("cpu_socket", self.socket), ("ram_type", self.ram_type),
                            ("ram_gb", self.ram), ("psu_w", self.psu)):
            signal = widget.currentTextChanged if isinstance(widget, QComboBox) else widget.valueChanged
            signal.connect(lambda _value, name=key: self.profile_edited(name))
        primary = QGridLayout()
        primary.setSpacing(12)
        for index, (title, widget) in enumerate((("Processor", self.fields["cpu"]), ("Graphics card(s)", self.fields["gpu"]),
                ("Motherboard / revision", self.fields["motherboard"]), ("Installed memory", self.ram),
                ("Memory type", self.ram_type), ("Device type", self.device))):
            primary.addWidget(field_cell(title, widget), index // 3, index % 3)
        hardware.box.addLayout(primary)
        self.hardware_details = Disclosure("Power supply, socket, case and storage")
        advanced = QGridLayout()
        advanced.setSpacing(12)
        for index, (title, widget) in enumerate((("PC / laptop model", self.fields["system_model"]), ("CPU socket · confirm manually", self.socket),
                ("PSU rated power", self.psu), ("Power supply model", self.fields["psu_model"]),
                ("Case / cooler / clearance", self.fields["case_cooler"]), ("Storage / available slots", self.fields["storage_notes"]))):
            advanced.addWidget(field_cell(title, widget), index // 3, index % 3)
        self.hardware_details.content.addLayout(advanced)
        self.hardware_details.content.addWidget(text_label("A model name or matching socket does not certify fit. Check the exact board, BIOS, PSU connectors and physical clearance before buying.", "muted"))
        hardware.box.addWidget(self.hardware_details)
        layout.addWidget(hardware)
        privacy = Disclosure("What is remembered / shared?")
        privacy.content.addWidget(text_label("Country, budget and target preferences are remembered. Hardware, notes, advice and price tokens stay in this session. No serial numbers or user/computer names are collected.", "muted"))
        privacy.content.addWidget(text_label("Nothing is sent to AI until you allow a snapshot and request advice. Hardware detection is a local read-only check.", "muted"))
        layout.addWidget(privacy)
        layout.addStretch()
        for key in ("workload", "resolution", "country", "currency"):
            widget = getattr(self, key)
            default = prices.COUNTRIES[self.country.currentText()][1] if key == "currency" else widget.currentText()
            value = str(self.settings.value("upgrades/" + key, default))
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
        self.tabs.addTab(self.profile_tab, "Your system")

    def _advice_tabs(self):
        """One tab, two questions: what to upgrade, or does a specific part make sense."""
        self.advice_tab, layout = scroll_page()
        switch = QHBoxLayout()
        switch.setSpacing(6)
        self.advice_mode = QButtonGroup(self)
        self.advice_mode.setExclusive(True)
        self.advice_panels = []
        for index, (mode, text) in enumerate((("needs", "What should I upgrade?"), ("explore", "Check a specific part"))):
            button = QPushButton(text)
            button.setCheckable(True)
            button.setProperty("upRole", "segment")
            button.setChecked(index == 0)
            self.advice_mode.addButton(button, index)
            switch.addWidget(button)
            panel = QWidget()
            panel.setProperty("upRole", "canvas")
            box = QVBoxLayout(panel)
            box.setContentsMargins(0, 0, 0, 0)
            box.setSpacing(14)
            self._advice_panel(mode, box)
            panel.setVisible(index == 0)
            self.advice_panels.append(panel)
        switch.addStretch()
        self.advice_mode.idClicked.connect(self._switch_advice_panel)
        layout.addLayout(switch)
        for panel in self.advice_panels:
            layout.addWidget(panel)
        layout.addStretch()
        self.tabs.addTab(self.advice_tab, "Upgrade advice")

    def _switch_advice_panel(self, index):
        # Hidden panels take no space, so the shorter panel never leaves a gap.
        for position, panel in enumerate(self.advice_panels):
            panel.setVisible(position == index)

    def current_advice_mode(self):
        return "needs" if self.advice_mode.checkedId() == 0 else "explore"

    def show_advice_mode(self, mode):
        index = 0 if mode == "needs" else 1
        self.advice_mode.button(index).setChecked(True)
        self._switch_advice_panel(index)
        self.tabs.setCurrentWidget(self.advice_tab)

    def _advice_panel(self, mode, layout):
        page = self.advice_tab
        if mode == "explore":
            selector = Card("Choose an upgrade to compare", "Check a part you have in mind, or ask for suitable options.")
            row = QHBoxLayout()
            self.category, self.candidate = QComboBox(), QComboBox()
            self.category.addItems(["GPU", "CPU", "Memory", "Storage"])
            self.candidate.setEditable(True)
            self.candidate.lineEdit().setMaxLength(120)
            row.addWidget(self.category)
            row.addWidget(self.candidate, 1)
            price_button = QPushButton("Find prices")
            price_button.clicked.connect(self.lookup_candidate)
            row.addWidget(price_button)
            selector.box.addLayout(row)
            self.category.currentTextChanged.connect(self.populate_candidates)
            self.candidate.currentTextChanged.connect(self.inputs_changed)
            layout.addWidget(selector)
            self.compatibility_output = CompatibilityView()
            layout.addWidget(self.compatibility_output)
        request = Card("Ask for an upgrade plan" if mode == "needs" else "Ask for a comparison")
        row = QHBoxLayout()
        provider, state = text_label("", "muted"), text_label("", "badge")
        setattr(self, mode + "_provider", provider)
        setattr(self, mode + "_state", state)
        row.addWidget(provider, 1)
        row.addWidget(state)
        request.box.addLayout(row)
        consent = QCheckBox("Allow this snapshot to be sent to my AI provider")
        setattr(self, mode + "_consent", consent)
        request.box.addWidget(consent)
        consent.toggled.connect(self.update_buttons)
        actions = QHBoxLayout()
        run = QPushButton("Find useful upgrades" if mode == "needs" else "Compare this upgrade")
        run.setProperty("upRole", "primary")
        setattr(self, mode + "_run", run)
        run.clicked.connect(lambda _checked=False, kind=mode: self.run_advice(kind))
        actions.addWidget(run)
        copy = QPushButton("Copy advice")
        setattr(self, mode + "_copy", copy)
        copy.clicked.connect(lambda _checked=False, kind=mode: QApplication.clipboard().setText(self.reports.get(kind, {}).get("text", "")))
        actions.addWidget(copy)
        actions.addStretch()
        edit = QPushButton("Edit your system")
        edit.clicked.connect(lambda: self.tabs.setCurrentWidget(self.profile_tab))
        actions.addWidget(edit)
        request.box.addLayout(actions)
        helper = text_label("", "muted")
        setattr(self, mode + "_helper", helper)
        request.box.addWidget(helper)
        layout.addWidget(request)
        output = AdviceView(page)
        output.setPlainText("No advice requested yet.")
        setattr(self, mode + "_output", output)
        layout.addWidget(output)
        information = Disclosure("Report details, sources and data sharing")
        context = text_label("", "muted")
        setattr(self, mode + "_context", context)
        information.content.addWidget(context)
        information.content.addWidget(text_label("Requests share hardware models, the selected readings, app summaries, goals and any selected price reference. Uses your provider account; API charges may apply.", "muted"))
        age_note = " Review overdue." if catalog.context()["stale"] else ""
        information.content.addWidget(text_label(f"Reference set reviewed {catalog.REVIEWED}.{age_note} Selected desktop candidates; not a live market ranking or price feed. Verify exact part fit and game-specific performance.", "muted"))
        sources = QHBoxLayout()
        for name, url in (("NVIDIA GPUs", catalog.NVIDIA), ("AMD GPUs", catalog.AMD_GPU), ("AMD CPUs", catalog.AMD_CPU), ("Intel platform", catalog.INTEL_CPU)):
            button = QPushButton(name)
            button.clicked.connect(lambda _checked=False, destination=url: QDesktopServices.openUrl(QUrl(destination)))
            sources.addWidget(button)
        information.content.addLayout(sources)
        layout.addWidget(information)


    def _prices_tab(self):
        page, layout = scroll_page()
        self.prices_tab = page
        search = Card("Find an exact part", "Search retailers in your browser, or load eBay offers below.")
        row = QHBoxLayout()
        self.price_query = QLineEdit()
        self.price_query.setMaxLength(120)
        self.price_query.setPlaceholderText("For example: GeForce RTX 5070")
        row.addWidget(self.price_query, 1)
        retail, ebay = QPushButton("Search retailers"), QPushButton("Search eBay")
        retail.setProperty("upRole", "primary")
        retail.clicked.connect(lambda: self.search_retail(True))
        ebay.clicked.connect(lambda: self.search_retail(False))
        row.addWidget(retail)
        row.addWidget(ebay)
        search.box.addLayout(row)
        region = QHBoxLayout()
        self.price_context = text_label("", "muted")
        region.addWidget(self.price_context, 1)
        change = QPushButton("Change country")
        change.clicked.connect(lambda: self.tabs.setCurrentWidget(self.profile_tab))
        region.addWidget(change)
        search.box.addLayout(region)
        layout.addWidget(search)
        self.api_details = Disclosure("Optional: load live eBay offers in the app")
        self.api_details.content.addWidget(text_label("Requires your own eBay application token and approved Browse API access. Separate from your AI key; the token stays in this session.", "muted"))
        token_row = QHBoxLayout()
        self.price_token = QLineEdit()
        self.price_token.setEchoMode(QLineEdit.EchoMode.Password)
        self.price_token.setMaxLength(8192)
        self.price_token.setPlaceholderText("eBay application access token")
        token_row.addWidget(self.price_token, 1)
        self.price_run = QPushButton("Load offers")
        self.price_run.clicked.connect(self.find_prices)
        token_row.addWidget(self.price_run)
        help_button = QPushButton("How to get API access")
        help_button.clicked.connect(lambda: QDesktopServices.openUrl(QUrl(prices.API_HELP)))
        token_row.addWidget(help_button)
        self.api_details.content.addLayout(token_row)
        layout.addWidget(self.api_details)
        self.offers_empty = Card("No in-app offers loaded", "Browser searches work without another API account. To display listings here, add an eBay token above and choose Load offers.")
        layout.addWidget(self.offers_empty)
        self.selected_offer = -1
        self.offer_group = QButtonGroup(self)
        self.offer_cards = [OfferCard() for _index in range(5)]
        for index, card in enumerate(self.offer_cards):
            self.offer_group.addButton(card.choose, index)
            card.selected.connect(lambda position=index: self.select_offer(position))
            card.opened.connect(lambda position=index: self.open_offer_at(position))
            card.hide()
            layout.addWidget(card)
        self.use_price = QCheckBox("Include the selected price in advice · I checked the exact model and condition")
        self.use_price.toggled.connect(self.inputs_changed)
        layout.addWidget(self.use_price)
        self.price_note = text_label("Item prices are not total upgrade costs. Check shipping, tax/import fees and availability at checkout.", "muted")
        layout.addWidget(self.price_note)
        price_details = Disclosure("What these prices include / what to check")
        self.price_source_detail = text_label("A marketplace search does not cover every seller. Check the exact model, condition, delivery restrictions and total checkout cost before buying.", "muted")
        price_details.content.addWidget(self.price_source_detail)
        layout.addWidget(price_details)
        layout.addStretch()
        self.price_query.textChanged.connect(self.clear_prices)
        self.tabs.addTab(page, "Find prices")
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
        self.compatibility_output.set_checks(checks)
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
            hardware_ready = bool(self.fields["cpu"].text() and self.fields["gpu"].text())
            history_ready = mode != "needs" or self.series.get("enough_data", False)
            targets_ready = mode != "explore" or self.workload.currentText() != "Gaming" or (self.fps.value() and self.resolution.currentText() != "Not specified")
            button.setEnabled(bool(not self.busy and configured and self.history_matches() and hardware_ready
                                   and history_ready and targets_ready and getattr(self, mode + "_consent").isChecked()))
            report = self.reports.get(mode)
            getattr(self, mode + "_copy").setEnabled(bool(report))
            context = f"{config.label} / {config.model or 'choose a model in AI settings'} · {self.range.currentText()}"
            if report:
                same = report["identity"] == adviser.identity(self.snapshot_for(mode), config)
                context = (f"Advice: {report['provider']} / {report['model']} · {report['range']} · Generated {report['created']} · "
                           + ("Matching snapshot" if same else "Older inputs/readings — run again to update")
                           + f"\nNext request: {config.label} / {config.model}")
            else:
                context += " · No advice generated for this session"
            getattr(self, mode + "_output").provenance.setText(
                f"Generated {report['created']} · {report['provider']} / {report['model']}" + (" · Earlier inputs/readings" if not same else "") if report else "")
            getattr(self, mode + "_context").setText(context)
            getattr(self, mode + "_context").setToolTip("AI destination: " + config.url)
            getattr(self, mode + "_provider").setText(f"{config.label} · {config.model or 'No model selected'}")
            badge = getattr(self, mode + "_state")
            badge.setText("Working" if self.busy else "Earlier snapshot" if report and not same else "Advice ready" if report else "Not requested")
            tone(badge, "warning" if report and not same else "quiet")
            helper = ("Set up your AI provider in Settings first." if not configured else
                      "Waiting for the selected history period." if not self.history_matches() else
                      "Add your CPU and GPU in Your system first." if not hardware_ready else
                      "More monitoring is needed before recommending a purchase." if not history_ready else
                      "Choose a resolution and native FPS target in Your system." if not targets_ready else
                      "Allow the snapshot above to enable the request." if not getattr(self, mode + "_consent").isChecked() else
                      "Ready. Uses your current system and selected history; API charges may apply.")
            getattr(self, mode + "_helper").setText(helper)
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
        game = self.series.get("statistics", {}).get("game") or {}
        gaming = game.get("sample_count", 0) >= adviser.HEAVY_LOAD_MINIMUM
        # Cards describe gameplay when there is enough of it; the technical table keeps all readings.
        card_report = adviser.pressure({**self.series, "statistics": game}) if gaming else None
        report = adviser.pressure(self.series)
        verdict = adviser.gaming_verdict(self.series)
        self.headline.setText(verdict["headline"])
        self.verdict_detail.setText(verdict["detail"])
        self.verdict_next.setText("Next step: " + verdict["next"])
        also = verdict["also"]
        self.verdict_also.setText(("Also check: " + ", ".join(also) + ".") if also else "")
        self.verdict_also.setVisible(bool(also))
        badge = {"gpu": "Graphics-limited", "cpu": "Processor-limited", "balanced": "Balanced",
                 "mixed": "Depends on the game", "headroom": "Headroom left"}.get(verdict["state"], "Needs more gaming data")
        self.verdict_badge.setText(badge)
        tone(self.verdict_badge, "warning" if verdict["state"] == "cpu" else "good" if verdict["state"] in ("gpu", "balanced", "headroom") else "quiet")
        tone(self.hero, "warning" if verdict["state"] == "cpu" or also else "accent")
        basis = (f"Based on about {verdict['game_minutes']:.0f} minutes of gameplay in this period" if verdict["source"] == "games" else
                 f"Based on about {verdict['minutes']:.0f} minutes of heavy load in this period (no game sessions detected yet)")
        self.coverage.setText(basis + ". This shows which part works hardest; it does not measure FPS.")
        self.extra_readings.setText(extra_readings(self.series.get("statistics", {})))
        self.extra_readings.setVisible(bool(self.extra_readings.text()))
        self.load_sessions()
        metrics = (game if gaming else self.series.get("statistics", {})).get("metrics", {})
        self.cards_title.setText("How often each part was near its limit while gaming" if gaming else
                                 "How often each part was near its limit")
        for row in (card_report or report)["rows"]:
            self.resource_cards[row["key"]].update_reading(row, metrics.get(row["key"], {}))
        for index, row in enumerate(report["rows"]):
            for column, key in enumerate(("label", "reading", "status", "action")):
                item = self.pressure_table.item(index, column)
                if item.text() != row[key]:
                    item.setText(row[key])
                    item.setToolTip(row[key])
        self.paired.setText(report["paired"])
        self.cooling.setText(report["cooling"])
        self.snapshot.setText(f"{self.range.currentText()} · {self.series.get('observed_seconds', 0) / 3600:.1f} hours recorded · {self.series.get('coverage', 0):.0%} coverage")
        self.last_refresh = datetime.now()
        self.update_buttons()

    def on_stats(self, _stats):
        if self.isVisible() and not self.window().isMinimized() and (datetime.now() - self.last_refresh).total_seconds() >= 30:
            if not self.analysis.series_loading:
                self.analysis.refresh()

    def showEvent(self, event):
        super().showEvent(event)
        self.sensor_banner.set_status(sensor_status())
        if not self.checks_started:
            QTimer.singleShot(0, self.run_checks)
        if not self.detected and not self.busy and getattr(self.monitoring, "_consent_granted", True):
            QTimer.singleShot(0, self.detect_hardware)
        self.update_buttons()

    def start_side_job(self, kind, function):
        if self.closed or kind in self.side_jobs:
            return
        job = Job(self.generation, kind, function)
        job.signals.finished.connect(self.side_finished)
        job.signals.failed.connect(self.side_failed)
        self.side_jobs[kind] = job
        self.side_pool.start(job)

    def side_finished(self, generation, kind, result):
        self.side_jobs.pop(kind, None)
        if generation != self.generation or self.closed:
            return
        if kind == "checks":
            self.checks.set_checks(result or [])
        elif kind == "sessions":
            self.sessions.set_sessions(result or [], adviser.session_summary)

    def side_failed(self, generation, kind, _message):
        self.side_jobs.pop(kind, None)
        if generation == self.generation and not self.closed and kind == "checks":
            self.checks.set_busy("Settings could not be checked on this PC.")

    def run_checks(self):
        self.checks_started = True
        self.checks.set_busy()
        self.start_side_job("checks", run_performance_checks)

    def load_sessions(self):
        start, end = self.series.get("period_start"), self.series.get("period_end")
        revision = (self.series.get("data_revision"), start, end)
        if not start or not end or revision == self.sessions_revision:
            if not start or not end:
                self.sessions.set_sessions([], adviser.session_summary)
            return
        self.sessions_revision = revision
        self.start_side_job("sessions", lambda: read_game_sessions(start, end))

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
            self.status.setText("Detect or enter the current CPU and GPU in Your system first.")
            return
        if mode == "needs" and not self.series.get("enough_data"):
            self.status.setText("More monitoring is needed for measured upgrade advice. Optional exploration can use hardware and goals with limited telemetry.")
            return
        if mode == "explore" and self.workload.currentText() == "Gaming" and (not self.fps.value() or self.resolution.currentText() == "Not specified"):
            self.status.setText("Set a resolution and native FPS/refresh target in Your system for a useful gaming comparison.")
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
            output.set_report(result)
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
        self.selected_offer = -1
        if not hasattr(self, "offer_cards"):
            return
        self.use_price.setChecked(False)
        self.use_price.setEnabled(False)
        self.use_price.hide()
        self.price_context.setText("Shopping in " + self.country.currentText() + " · Browser searches need no API token")
        self.offer_group.setExclusive(False)
        for card in self.offer_cards:
            card.choose.setChecked(False)
            card.title.clear()
            card.price.clear()
            card.detail.clear()
            tone(card, "quiet")
            card.hide()
        self.offer_group.setExclusive(True)
        self.offers_empty.show()
        self.offers_empty.heading.setText("No in-app offers loaded")
        self.offers_empty.caption.setText("Browser searches need no extra account. To display listings here, add an eBay token above and choose Load offers.")
        self.price_note.setText("Item prices are not total upgrade costs. Check shipping, tax/import fees and availability at checkout.")

    def lookup_candidate(self):
        candidate = self.candidate.currentText().strip()
        if not candidate or candidate == "Suggest suitable options":
            self.status.setText("Choose or enter an exact component model before looking up prices.")
            return
        self.price_query.setText(candidate)
        self.tabs.setCurrentWidget(self.prices_tab)

    def selected_price_reference(self):
        row = self.selected_offer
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
        try:
            checked = datetime.fromisoformat(result["checked_at"]).astimezone(timezone.utc)
            when = checked.strftime("Checked %d %b, %H:%M UTC")
        except (ValueError, TypeError):
            when = "Check time unavailable"
        self.price_context.setText(f"{result['country']} · {when} · {len(self.offers)} listing(s)")
        self.price_context.setToolTip(result["checked_at"])
        self.price_note.setText("Shipping and tax may be extra. Verify the exact model, condition and stock at checkout.")
        self.price_source_detail.setText(result["note"])
        for row, card in enumerate(self.offer_cards):
            card.setVisible(row < len(self.offers))
            if row < len(self.offers):
                card.set_offer(self.offers[row])
        self.offers_empty.setVisible(not self.offers)
        if not self.offers:
            self.offers_empty.heading.setText("No matching listings returned")
            self.offers_empty.caption.setText("Try a more exact model name or search retailers. One marketplace does not cover every seller.")
        self.use_price.setVisible(bool(self.offers))
        self.status.setText("Offers loaded; verify the exact model and total checkout cost." if self.offers else "No usable offers returned. Try a more exact model or retailer searches.")

    def select_offer(self, row):
        if 0 <= row < len(self.offers):
            self.selected_offer = row
            self.offer_cards[row].choose.setChecked(True)
            for index, card in enumerate(self.offer_cards):
                tone(card, "accent" if index == row else "quiet")
            self.use_price.setEnabled(True)
            self.inputs_changed()

    def open_offer_at(self, row):
        if 0 <= row < len(self.offers):
            url = prices.offer_url(self.offers[row]["url"])
            if url:
                QDesktopServices.openUrl(QUrl(url))

    def open_selected_offer(self):
        self.open_offer_at(self.selected_offer)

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
        for pool in (self.pool, self.side_pool):
            pool.clear()
            pool.waitForDone()
