"""Reusable upgrade-page cards. Provider text is always displayed as plain text."""
from PySide6.QtCore import Qt, Signal, QEasingCurve, QVariantAnimation
from PySide6.QtWidgets import (
    QWidget, QFrame, QLabel, QPushButton, QToolButton, QVBoxLayout, QHBoxLayout,
    QGridLayout, QScrollArea, QRadioButton,
)

from app.pages.motion import VALUE_MS, animations_enabled
from app.services.telemetry_statistics import percentile
from app.services.upgrade_presentation import advice_model, plain, short_lead


def text_label(text="", role="body"):
    label = QLabel(text)
    label.setTextFormat(Qt.TextFormat.PlainText)
    label.setWordWrap(True)
    if role == "badge":
        label.setWordWrap(False)
    label.setProperty("upRole", role)
    label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
    return label


def tone(widget, value):
    if widget.property("tone") != value:
        widget.setProperty("tone", value)
        widget.style().unpolish(widget)
        widget.style().polish(widget)


class Card(QFrame):
    def __init__(self, title="", subtitle="", parent=None):
        super().__init__(parent)
        self.setProperty("upRole", "card")
        self.box = QVBoxLayout(self)
        self.box.setContentsMargins(14, 12, 14, 12)
        self.box.setSpacing(8)
        self.heading, self.caption = None, None
        if title:
            self.heading = text_label(title, "section")
            self.box.addWidget(self.heading)
        if subtitle:
            self.caption = text_label(subtitle, "muted")
            self.box.addWidget(self.caption)


class Disclosure(QFrame):
    def __init__(self, title, parent=None, expanded=False):
        super().__init__(parent)
        self.setProperty("upRole", "disclosure")
        box = QVBoxLayout(self)
        box.setContentsMargins(0, 0, 0, 0)
        box.setSpacing(6)
        self.toggle = QToolButton()
        self.toggle.setText(title)
        self.toggle.setCheckable(True)
        self.toggle.setChecked(expanded)
        self.toggle.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        self.toggle.setProperty("upRole", "disclosureButton")
        self.body = QWidget()
        self.body.setProperty("upRole", "canvas")
        self.content = QVBoxLayout(self.body)
        self.content.setContentsMargins(12, 4, 6, 8)
        self.content.setSpacing(10)
        box.addWidget(self.toggle)
        box.addWidget(self.body)
        self.toggle.toggled.connect(self.set_expanded)
        self.set_expanded(expanded)

    def set_expanded(self, expanded):
        self.body.setVisible(expanded)
        self.toggle.setArrowType(Qt.ArrowType.DownArrow if expanded else Qt.ArrowType.RightArrow)


class Meter(QFrame):
    """A thin, non-interactive bar. Fixed height so updates never shift layout."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setProperty("upRole", "meter")
        self.setFixedHeight(6)
        self.fill = QFrame(self)
        self.fill.setProperty("upRole", "meterFill")
        self.fraction = 0.0
        self.shown = 0.0
        self.animation = QVariantAnimation(self)
        self.animation.setDuration(VALUE_MS)
        self.animation.setEasingCurve(QEasingCurve.Type.OutCubic)
        self.animation.valueChanged.connect(self._show)

    def set_value(self, fraction, state="accent"):
        self.fraction = max(0.0, min(1.0, fraction or 0.0))
        tone(self.fill, state)
        self.animation.stop()
        if self.isVisible() and animations_enabled() and abs(self.fraction - self.shown) > 0.005:
            self.animation.setStartValue(self.shown)
            self.animation.setEndValue(self.fraction)
            self.animation.start()
        else:
            self._show(self.fraction)

    def _show(self, value):
        self.shown = float(value)
        self._place()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._place()

    def _place(self):
        width = int(self.width() * self.shown)
        self.fill.setGeometry(0, 0, width, self.height())
        self.fill.setVisible(width > 0)


def scroll_page():
    scroll = QScrollArea()
    scroll.setWidgetResizable(True)
    scroll.setFrameShape(QFrame.Shape.NoFrame)
    scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
    body = QWidget()
    body.setProperty("upRole", "canvas")
    box = QVBoxLayout(body)
    box.setContentsMargins(2, 14, 12, 12)
    box.setSpacing(14)
    scroll.setWidget(body)
    return scroll, box


class ResourceCard(Card):
    """How often one part was at its alert level. Quiet when there is nothing to act on."""

    actions = {"cpu_usage": "Check CPU-heavy apps while gaming", "gpu_usage": "Normal in games; lower settings for more FPS",
               "ram_usage": "Close memory-heavy apps; check RAM size", "gpu_memory_usage": "Lower texture quality and compare",
               "disk_usage": "Free up space or add storage", "disk_active_time": "Check storage during slowdowns"}

    def __init__(self, name):
        super().__init__()
        self.setFixedHeight(132)
        self.box.setSpacing(5)
        row = QHBoxLayout()
        row.addWidget(text_label(name, "section"))
        row.addStretch()
        self.badge = text_label("Waiting", "badge")
        row.addWidget(self.badge)
        self.value = text_label("Not available", "metric")
        self.detail = text_label("No valid readings", "muted")
        self.meter = Meter(self)
        self.action = text_label("", "body")
        self.box.addLayout(row)
        self.box.addWidget(self.value)
        self.box.addWidget(self.detail)
        self.box.addWidget(self.meter)
        self.box.addWidget(self.action)
        self.box.addStretch()

    def update_reading(self, row, metric):
        count = metric.get("count", 0)
        high = metric.get("high_count", 0) / count if count else None
        # A busy graphics card is the expected state in games, not a warning.
        expected = row["key"] == "gpu_usage"
        warn = row["signal"] and not expected
        state = "warning" if warn else "quiet"
        badge = ("Busy" if expected else "Watch") if row["signal"] else "No data" if not count else "Limited data" if count < 100 else "OK"
        self.badge.setText(badge)
        tone(self.badge, "warning" if warn else "accent" if row["signal"] else "good" if badge == "OK" else "quiet")
        tone(self, state)
        self.value.setText(("Rarely high" if high < .005 else f"High {high:.1%} of the time") if count else "Not available")
        typical = percentile(metric) if count else None
        self.detail.setText((f"At or above {row['threshold']}%" + (f" · usually under {min(typical, 100):.0f}%" if typical is not None else ""))
                            if count else "This sensor has no usable history.")
        self.meter.set_value(min(1.0, (high or 0) * 5), "warning" if warn else "accent")
        self.action.setText(self.actions[row["key"]] if row["signal"] else "")
        self.action.setVisible(bool(row["signal"]))
        self.setToolTip(row["reading"] + "\n" + row["action"] + "\nThe bar fills when readings reach the alert level 20% of the time or more.")


class DetailRow(Card):
    def __init__(self):
        super().__init__()
        self.title = text_label("", "section")
        self.lead = text_label()
        self.extra = Disclosure("Reason and details")
        self.full = text_label("", "muted")
        self.extra.content.addWidget(self.full)
        self.box.addWidget(self.title)
        self.box.addWidget(self.lead)
        self.box.addWidget(self.extra)

    def update_text(self, title, body, fields=(), number=None):
        self.title.setText(f"{number:02d}  {plain(title)}" if number is not None else plain(title))
        lead, rest = short_lead(plain(body))
        self.lead.setText(lead)
        self.lead.setVisible(bool(lead))
        details = []
        if rest:
            details.append(rest)
        details.extend(f"{name}: {value}" for name, value in fields)
        # Companion parts and verification stay visible when the provider
        # supplies labelled fields; longer narrative is available on demand.
        self.full.setText("\n\n".join(details))
        self.extra.toggle.setText("What else is needed / how to check" if fields else "Reason and details")
        self.extra.setVisible(bool(details))
        if fields:
            self.extra.toggle.setChecked(True)


class AdviceView(QWidget):
    def __init__(self, scroll):
        super().__init__()
        self.scroll = scroll
        self.raw = ""
        self.setProperty("upRole", "canvas")
        self.box = QVBoxLayout(self)
        self.box.setContentsMargins(0, 0, 0, 0)
        self.box.setSpacing(12)
        self.empty = Card("Your advice will appear here", "Set your goals, allow the snapshot, then request advice.")
        self.empty_message = text_label("", "muted")
        self.empty.box.addWidget(self.empty_message)
        self.box.addWidget(self.empty)
        self.content = QWidget()
        self.content.setProperty("upRole", "canvas")
        box = QVBoxLayout(self.content)
        box.setContentsMargins(0, 0, 0, 0)
        box.setSpacing(12)
        self.priority = Card("The takeaway")
        self.priority_value = text_label("", "headline")
        self.priority.box.addWidget(self.priority_value)
        self.provenance = text_label("", "muted")
        self.priority.box.addWidget(self.provenance)
        tone(self.priority, "accent")
        box.addWidget(self.priority)
        facts = QGridLayout()
        self.facts = []
        for index in range(3):
            card = Card()
            title, value = text_label("", "eyebrow"), text_label()
            card.box.addWidget(title)
            card.box.addWidget(value)
            facts.addWidget(card, 0, index)
            self.facts.append((card, title, value))
        box.addLayout(facts)
        box.addWidget(text_label("Your next steps", "section"))
        self.options = [DetailRow() for _index in range(3)]
        for card in self.options:
            box.addWidget(card)
        self.checks = Disclosure("Supporting evidence and compatibility")
        self.check_rows = [DetailRow() for _index in range(5)]
        for row in self.check_rows:
            self.checks.content.addWidget(row)
        box.addWidget(self.checks)
        self.full_response = Disclosure("Read the complete AI response")
        self.full_text = text_label("", "muted")
        self.full_response.content.addWidget(self.full_text)
        box.addWidget(self.full_response)
        self.box.addWidget(self.content)
        self.content.hide()

    def set_report(self, text):
        if self.raw == text and self.content.isVisible():
            return
        self.raw = text
        model = advice_model(text)
        self.empty.hide()
        self.content.show()
        self.priority_value.setText(model["priority"])
        titles = {"balance expectation": "Likely limit · estimate", "evidence": "What we measured", "confidence": "How certain?"}
        for index, (card, title, value) in enumerate(self.facts):
            card.setVisible(index < len(model["facts"]))
            if index < len(model["facts"]):
                name, detail = model["facts"][index]
                title.setText(titles.get(name.lower(), name))
                value.setText(detail)
        for index, card in enumerate(self.options):
            card.setVisible(index < len(model["options"]))
            if index < len(model["options"]):
                option = model["options"][index]
                card.update_text(option["title"], option["body"], option["fields"], index + 1)
        self.checks.setVisible(bool(model["checks"]))
        self.checks.toggle.setText(f"Evidence and compatibility checks ({len(model['checks'])})")
        for index, card in enumerate(self.check_rows):
            card.setVisible(index < len(model["checks"]))
            if index < len(model["checks"]):
                card.update_text(*model["checks"][index])
        self.full_text.setText(model["full_text"])

    def setPlainText(self, text):
        self.raw = text
        self.empty_message.setText(text)
        self.content.hide()
        self.empty.show()

    def toPlainText(self):
        return plain(self.raw)

    def verticalScrollBar(self):
        return self.scroll.verticalScrollBar()


class CompatibilityView(Card):
    def __init__(self):
        super().__init__()
        self.summary = text_label("Choose a part to check its requirements", "section")
        self.box.addWidget(self.summary)
        self.badges = QHBoxLayout()
        self.labels = [text_label("", "badge") for _index in range(5)]
        for label in self.labels:
            self.badges.addWidget(label)
        self.badges.addStretch()
        self.box.addLayout(self.badges)
        self.details = Disclosure("See the fit checks")
        self.rows = [text_label("", "muted") for _index in range(5)]
        for row in self.rows:
            self.details.content.addWidget(row)
        self.box.addWidget(self.details)
        self.raw = ""

    def set_checks(self, checks):
        self.raw = "\n".join(f"{title} — {state}: {detail}" for title, state, detail in checks)
        blockers = sum(state in ("Replacement required", "Below reference requirement", "Not a standard desktop-part replacement") for _name, state, _detail in checks)
        self.summary.setText(("1 fit check needs attention" if blockers == 1 else f"{blockers} fit checks need attention") if blockers else "Fit still needs verification")
        for index, widget in enumerate(self.labels):
            widget.setVisible(index < len(checks))
            self.rows[index].setVisible(index < len(checks))
            if index < len(checks):
                name, state, detail = checks[index]
                block = state in ("Replacement required", "Below reference requirement", "Not a standard desktop-part replacement")
                short = "must change" if state == "Replacement required" else "below reference" if state == "Below reference requirement" else "check first"
                widget.setText(name.split(" /")[0] + " · " + short)
                tone(widget, "warning" if block else "quiet")
                self.rows[index].setText(f"{name} — {state}\n{detail}")

    def toPlainText(self):
        return self.raw


class OfferCard(Card):
    selected = Signal()
    opened = Signal()

    def __init__(self):
        super().__init__()
        row = QHBoxLayout()
        self.title = text_label("", "section")
        self.price = text_label("", "metric")
        self.price.setWordWrap(False)
        row.addWidget(self.title, 1)
        row.addWidget(self.price)
        self.box.addLayout(row)
        self.detail = text_label("", "muted")
        self.box.addWidget(self.detail)
        actions = QHBoxLayout()
        self.choose = QRadioButton("Select price for advice")
        self.choose.clicked.connect(self.selected)
        actions.addWidget(self.choose)
        actions.addStretch()
        self.open = QPushButton("View listing")
        self.open.clicked.connect(self.opened)
        actions.addWidget(self.open)
        self.box.addLayout(actions)

    def set_offer(self, offer):
        self.title.setText(offer["title"])
        value, shipping = offer["price"], offer.get("shipping")
        self.price.setText(value["amount"] + " " + value["currency"])
        delivery = shipping["amount"] + " " + shipping["currency"] if shipping else "Not supplied"
        self.detail.setText(f"{offer['condition'] or 'Condition not supplied'} · Shipping: {delivery} · Check fees and exact model")


def sensor_status():
    try:
        from app.services import system_service
        return system_service.sensor_access_status()
    except Exception:  # A status probe must never break a page.
        return {"level": "full"}


class SensorAccessBanner(Card):
    """Explains missing sensors and offers the free PawnIO driver. Hidden when sensors are complete."""

    def __init__(self, open_url, parent=None):
        super().__init__(parent=parent)
        self.open_url = open_url
        self.url = None
        self.can_install = False
        row = QHBoxLayout()
        self.title = text_label("Some hardware readings are unavailable", "section")
        row.addWidget(self.title, 1)
        self.button = QPushButton("Get PawnIO (free)")
        self.button.setProperty("upRole", "primary")
        self.button.clicked.connect(self.on_button)
        row.addWidget(self.button)
        self.box.addLayout(row)
        self.message = text_label("", "muted")
        self.command = text_label("", "muted")
        self.box.addWidget(self.message)
        self.box.addWidget(self.command)
        tone(self, "warning")
        self.hide()

    def on_button(self):
        if self.can_install and install_pawnio(self.window()):
            return
        if self.url:
            self.open_url(self.url)

    def set_status(self, status):
        level = (status or {}).get("level", "full")
        self.setVisible(level != "full")
        if level == "full":
            return
        self.url = status.get("install_url")
        self.title.setText("Hardware sensors are unavailable" if level == "basic" else "CPU temperature and power need a free driver")
        self.message.setText(status.get("message", ""))
        self.can_install = bool(status.get("can_install"))
        command = status.get("install_command")
        if self.can_install:
            self.button.setText("Install PawnIO (free)")
            self.command.setText("SeeSyst includes the official signed installer. Windows asks for permission once.")
        else:
            self.button.setText("Get PawnIO (free)")
            self.command.setText(f"Install it from the PawnIO website, or run: {command}. Then restart SeeSyst." if command else "")
        self.command.setVisible(bool(self.command.text()))
        self.button.setVisible(self.can_install or bool(self.url))


def install_pawnio(window):
    """Run the bundled PawnIO installer through the app's own prompt. False when this build has none."""
    try:
        from app.pawnio_setup import offer
    except ImportError:
        return False
    offer(window, force=True)
    return True


class CheckRow(QWidget):
    def __init__(self):
        super().__init__()
        self.setProperty("upRole", "canvas")
        box = QVBoxLayout(self)
        box.setContentsMargins(0, 4, 0, 4)
        box.setSpacing(2)
        row = QHBoxLayout()
        self.title = text_label("", "section")
        self.badge = text_label("", "badge")
        row.addWidget(self.title, 1)
        row.addWidget(self.badge, 0, Qt.AlignmentFlag.AlignTop)
        box.addLayout(row)
        self.detail = text_label("", "muted")
        self.action = text_label("")
        box.addWidget(self.detail)
        box.addWidget(self.action)

    def set_check(self, check):
        status = check.get("status", "unknown")
        self.title.setText(check.get("title", ""))
        self.badge.setText({"check": "Fix this", "ok": "OK"}.get(status, "Couldn't check"))
        tone(self.badge, {"check": "warning", "ok": "good"}.get(status, "quiet"))
        self.detail.setText(check.get("detail", ""))
        action = check.get("action", "") if status == "check" else ""
        self.action.setText(action)
        self.action.setVisible(bool(action))


class PerformanceChecks(Card):
    """Free fixes first; checks that passed or could not be read are folded away."""
    slots = 10

    def __init__(self, parent=None):
        super().__init__("Free performance fixes", "Common Windows and hardware settings that cost FPS and cost nothing to fix.", parent)
        self.status = text_label("Checking your settings…", "muted")
        self.box.addWidget(self.status)
        self.rows = [CheckRow() for _index in range(self.slots)]
        for row in self.rows:
            row.hide()
            self.box.addWidget(row)
        self.rest = Disclosure("Settings that look fine")
        self.rest_rows = [CheckRow() for _index in range(self.slots)]
        for row in self.rest_rows:
            row.hide()
            self.rest.content.addWidget(row)
        self.box.addWidget(self.rest)
        actions = QHBoxLayout()
        self.refresh = QPushButton("Check again")
        actions.addWidget(self.refresh)
        actions.addStretch()
        self.box.addLayout(actions)
        self.rest.hide()

    def set_checks(self, checks):
        fixes = [check for check in checks if check.get("status") == "check"]
        rest = [check for check in checks if check.get("status") != "check"]
        rest.sort(key=lambda check: check.get("status") != "ok")
        for rows, items in ((self.rows, fixes), (self.rest_rows, rest)):
            for index, row in enumerate(rows):
                if index < len(items):
                    row.set_check(items[index])
                row.setVisible(index < len(items))
        passed = sum(check.get("status") == "ok" for check in checks)
        self.status.setText(f"{len(fixes)} setting{'s' if len(fixes) != 1 else ''} worth changing." if fixes else
                            "No free fixes found. Your settings look good." if checks else "No checks could run on this PC.")
        tone(self, "warning" if fixes else "good" if checks else "")
        self.rest.setVisible(bool(rest))
        self.rest.toggle.setText(f"Settings that look fine or couldn't be read ({passed} fine, {len(rest) - passed} unknown)")

    def set_busy(self, text="Checking your settings…"):
        self.status.setText(text)


class SessionList(Card):
    """The most recent game sessions in the period and which part set the pace in each."""
    slots = 5

    def __init__(self, parent=None):
        super().__init__("Recent game sessions", "Games are detected when they run in the foreground. Each session shows which part worked hardest.", parent)
        self.empty = text_label("No game sessions recorded in this period yet. Sessions appear after you play for at least two minutes with monitoring on.", "muted")
        self.box.addWidget(self.empty)
        self.rows = []
        for _index in range(self.slots):
            row = QHBoxLayout()
            name, when, badge = text_label("", "section"), text_label("", "muted"), text_label("", "badge")
            when.setWordWrap(False)
            row.addWidget(name, 1)
            row.addWidget(when)
            row.addWidget(badge)
            holder = QWidget()
            holder.setProperty("upRole", "canvas")
            holder.setLayout(row)
            row.setContentsMargins(0, 2, 0, 2)
            holder.hide()
            self.box.addWidget(holder)
            self.rows.append((holder, name, when, badge))

    def set_sessions(self, sessions, describe):
        from datetime import datetime
        for index, (holder, name, when, badge) in enumerate(self.rows):
            if index < len(sessions):
                session = sessions[index]
                name.setText(session.get("app") or "Unknown game")
                start = datetime.fromtimestamp(session.get("start_ts", 0))
                when.setText(f"{start:%d %b %H:%M} · {session.get('minutes', 0):.0f} min")
                text, state = describe(session.get("headline") or {})
                badge.setText(text)
                tone(badge, state)
                head = session.get("headline") or {}
                tips = []
                if head.get("busiest_core_maxed_share") is not None:
                    tips.append(f"Busiest core maxed {head['busiest_core_maxed_share']:.0%} of the time")
                if head.get("gpu_busy_share") is not None:
                    tips.append(f"graphics card at 95%+ {head['gpu_busy_share']:.0%} of the time")
                if head.get("vram_peak") is not None:
                    tips.append(f"graphics memory peak {min(head['vram_peak'], 100):.0f}%")
                holder.setToolTip("; ".join(tips))
            holder.setVisible(index < len(sessions))
        self.empty.setVisible(not sessions)
