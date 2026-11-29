import app.pages.settings_page as settings_page_mod


class DummySignal:
    def connect(self, _fn):
        return None


class DummyButton:
    def __init__(self):
        self.clicked = DummySignal()
        self.text = ""
        self.tooltip = ""
        self.icon = None
        self.min_width = None
        self.size_policy = None

    def setText(self, value):
        self.text = value

    def setToolTip(self, value):
        self.tooltip = value

    def setIcon(self, value):
        self.icon = value

    def setMinimumWidth(self, value):
        self.min_width = value

    def setSizePolicy(self, h_policy, v_policy=None):
        if v_policy is None:
            self.size_policy = h_policy
        else:
            self.size_policy = (h_policy, v_policy)


class DummyDialogButton:
    def __init__(self):
        self.text = ""

    def setText(self, value):
        self.text = value


class DummyToggle:
    def __init__(self, checked=False):
        self._checked = checked
        self.enabled = True
        self.tooltip = ""
        self.toggled = DummySignal()

    def isChecked(self):
        return self._checked

    def setChecked(self, value):
        self._checked = value

    def setEnabled(self, value):
        self.enabled = value

    def setToolTip(self, value):
        self.tooltip = value

    def blockSignals(self, _value):
        return None


class DummyCombo:
    def __init__(self, items, current_text=""):
        self._items = list(items)
        self._index = 0
        self.currentTextChanged = DummySignal()
        self._current_text = current_text or (items[0] if items else "")

    def count(self):
        return len(self._items)

    def itemText(self, index):
        return self._items[index]

    def setCurrentIndex(self, index):
        self._index = index
        self._current_text = self._items[index]

    def currentText(self):
        return self._current_text

    def blockSignals(self, _value):
        return None


class DummySettings:
    def __init__(self, values=None, contains=False):
        self.values = dict(values or {})
        self._contains = contains

    def value(self, key, default=None):
        return self.values.get(key, default)

    def setValue(self, key, value):
        self.values[key] = value

    def contains(self, _key):
        return self._contains

    def sync(self):
        return None


class DummyMonitoringService:
    def __init__(self):
        self.units = []
        self.paused = False
        self.toggle_calls = 0
        self.delete_calls = 0
        self.has_data = True

    def set_temperature_unit(self, unit):
        self.units.append(unit)

    def is_paused(self):
        return self.paused

    def toggle_monitoring(self):
        self.toggle_calls += 1
        self.paused = not self.paused

    def delete_all_data(self):
        self.delete_calls += 1

    def has_data_to_delete(self):
        return self.has_data


class DummyUi:
    def __init__(self):
        self.display_options = DummyCombo(["Celsius", "Fahrenheit"], current_text="Celsius")
        self.auto_option = DummyToggle(True)
        self.dark_option = DummyToggle(False)
        self.light_option = DummyToggle(False)
        self.cleanup_logging = DummyToggle(False)
        self.alerts_logging = DummyToggle(False)
        self.reports_logging = DummyToggle(False)
        self.startup_option = DummyToggle(False)
        self.pause_monitoring_button = DummyButton()
        self.delete_all_data_button = DummyButton()
        self.settings_page = object()


def make_page():
    page = settings_page_mod.SettingsPage.__new__(settings_page_mod.SettingsPage)
    page.ui = DummyUi()
    page.monitoring_service = DummyMonitoringService()
    page.is_production = False
    page.settings = DummySettings()
    return page


def test_set_temp_opt_selects_matching_entry():
    page = make_page()

    page.set_temp_opt("F")
    assert page.ui.display_options.currentText() == "Fahrenheit"

    page.set_temp_opt("C")
    assert page.ui.display_options.currentText() == "Celsius"


def test_on_temp_changed_updates_service_and_settings():
    page = make_page()

    page.on_temp_changed("Use Fahrenheit")

    assert page.monitoring_service.units[-1] == "F"
    assert page.settings.values["units/temperature"] == "F"


def test_theme_mode_prefers_dark_then_light_then_auto():
    page = make_page()

    page.ui.dark_option.setChecked(True)
    page.ui.light_option.setChecked(False)
    assert page.theme_mode() == "dark"

    page.ui.dark_option.setChecked(False)
    page.ui.light_option.setChecked(True)
    assert page.theme_mode() == "light"

    page.ui.light_option.setChecked(False)
    assert page.theme_mode() == "auto"


def test_on_theme_changed_no_selected_option_skips_updates():
    page = make_page()
    page.ui.auto_option.setChecked(False)
    page.ui.dark_option.setChecked(False)
    page.ui.light_option.setChecked(False)

    called = {"apply": 0}
    page.apply_sel_theme = lambda *_args: called.__setitem__("apply", called["apply"] + 1)

    page.on_theme_changed()

    assert called["apply"] == 0
    assert "theme/mode" not in page.settings.values


def test_on_theme_changed_applies_and_saves_when_option_selected():
    page = make_page()
    page.ui.dark_option.setChecked(True)

    called = {"apply": 0}
    page.apply_sel_theme = lambda *_args: called.__setitem__("apply", called["apply"] + 1)

    page.on_theme_changed()

    assert called["apply"] == 1
    assert page.settings.values["theme/mode"] == "dark"


def test_set_startup_opt_disables_control_when_unavailable(monkeypatch):
    page = make_page()
    page.is_production = False

    monkeypatch.setattr(settings_page_mod, "can_startup", lambda: False)

    page.set_startup_opt()

    assert page.ui.startup_option.enabled is False
    assert page.ui.startup_option.isChecked() is False
    assert page.ui.startup_option.tooltip == settings_page_mod.SettingsPage.STARTUP_UNAVAILABLE_TOOLTIP


def test_set_startup_opt_initializes_when_available(monkeypatch):
    page = make_page()
    page.is_production = True
    page.settings = DummySettings(contains=False)

    monkeypatch.setattr(settings_page_mod, "can_startup", lambda: True)
    monkeypatch.setattr(settings_page_mod, "refresh_startup", lambda: None)
    monkeypatch.setattr(settings_page_mod, "startup_on", lambda: False)
    monkeypatch.setattr(settings_page_mod, "set_startup", lambda enabled: enabled)

    page.set_startup_opt()

    assert page.ui.startup_option.enabled is True
    assert page.settings.values[settings_page_mod.SettingsPage.STARTUP_INITIALIZED] is True


def test_on_startup_changed_reverts_toggle_and_warns_on_failure(monkeypatch):
    page = make_page()
    page.is_production = True

    monkeypatch.setattr(settings_page_mod, "can_startup", lambda: True)
    monkeypatch.setattr(settings_page_mod, "set_startup", lambda _enabled: False)

    warnings = []
    monkeypatch.setattr(
        settings_page_mod.QMessageBox,
        "warning",
        lambda parent, title, msg: warnings.append((parent, title, msg)),
    )

    page.on_startup_changed(True)

    assert page.ui.startup_option.isChecked() is False
    assert len(warnings) == 1


def test_apply_sel_theme_uses_auto_dark_mode(monkeypatch):
    page = make_page()
    page.is_production = True
    page.ui.auto_option.setChecked(True)
    page.ui.dark_option.setChecked(False)

    monkeypatch.setattr(settings_page_mod, "is_dark_mode", lambda: True)

    applied = {}
    monkeypatch.setattr(
        settings_page_mod,
        "set_app_theme",
        lambda app, theme_name, is_production: applied.update(
            {"app": app, "theme": theme_name, "prod": is_production}
        ),
    )

    class FakeQtApp:
        def processEvents(self):
            return None

    fake_app = FakeQtApp()
    monkeypatch.setattr(settings_page_mod.QApplication, "instance", lambda: fake_app)

    page.apply_sel_theme()

    assert applied == {"app": fake_app, "theme": "dark", "prod": True}


def test_update_pause_monitoring_button_updates_text_and_tooltip():
    page = make_page()

    page.monitoring_service.paused = False
    page.update_pause_monitoring_button()
    assert page.ui.pause_monitoring_button.text == " Pause Monitoring"
    assert "running" in page.ui.pause_monitoring_button.tooltip.lower()
    assert page.ui.pause_monitoring_button.icon is not None

    page.monitoring_service.paused = True
    page.update_pause_monitoring_button()
    assert page.ui.pause_monitoring_button.text == " Resume Monitoring"
    assert "paused" in page.ui.pause_monitoring_button.tooltip.lower()
    assert page.ui.pause_monitoring_button.icon is not None


def test_on_pause_monitoring_clicked_toggles_monitoring_and_refreshes_button(monkeypatch):
    page = make_page()

    class FakeMessageBox:
        class Icon:
            Warning = object()

        class StandardButton:
            Yes = 1
            No = 2

        def __init__(self, _parent):
            self.yes_button = DummyDialogButton()

        def setWindowIcon(self, _icon):
            return None

        def setIcon(self, _icon):
            return None

        def setWindowTitle(self, _title):
            return None

        def setText(self, _text):
            return None

        def setStandardButtons(self, _buttons):
            return None

        def setDefaultButton(self, _button):
            return None

        def button(self, which):
            if which == self.StandardButton.Yes:
                return self.yes_button
            return None

        def exec(self):
            return self.StandardButton.Yes

    monkeypatch.setattr(settings_page_mod, "QMessageBox", FakeMessageBox)

    page.on_pause_monitoring_clicked()

    assert page.monitoring_service.toggle_calls == 1
    assert page.monitoring_service.paused is True
    assert page.ui.pause_monitoring_button.text == " Resume Monitoring"


def test_on_pause_monitoring_clicked_cancelled_does_not_toggle(monkeypatch):
    page = make_page()

    class FakeMessageBox:
        class Icon:
            Warning = object()

        class StandardButton:
            Yes = 1
            No = 2

        def __init__(self, _parent):
            self.yes_button = DummyDialogButton()

        def setWindowIcon(self, _icon):
            return None

        def setIcon(self, _icon):
            return None

        def setWindowTitle(self, _title):
            return None

        def setText(self, _text):
            return None

        def setStandardButtons(self, _buttons):
            return None

        def setDefaultButton(self, _button):
            return None

        def button(self, which):
            if which == self.StandardButton.Yes:
                return self.yes_button
            return None

        def exec(self):
            return self.StandardButton.No

    monkeypatch.setattr(settings_page_mod, "QMessageBox", FakeMessageBox)

    page.on_pause_monitoring_clicked()

    assert page.monitoring_service.toggle_calls == 0
    assert page.monitoring_service.paused is False


def test_on_pause_monitoring_clicked_resume_skips_confirmation(monkeypatch):
    page = make_page()
    page.monitoring_service.paused = True

    class FakeMessageBox:
        class Icon:
            Warning = object()

        class StandardButton:
            Yes = 1
            No = 2

        def __init__(self, _parent):
            raise AssertionError("Pause confirmation should not open while resuming")

    monkeypatch.setattr(settings_page_mod, "QMessageBox", FakeMessageBox)

    page.on_pause_monitoring_clicked()

    assert page.monitoring_service.toggle_calls == 1
    assert page.monitoring_service.paused is False


def test_load_settings_applies_persisted_paused_state(monkeypatch):
    page = make_page()
    page.settings.values[settings_page_mod.SettingsPage.MONITORING_PAUSED_KEY] = True
    page.monitoring_service.paused = False

    page.load_settings()

    assert page.monitoring_service.paused is True


def test_on_pause_monitoring_clicked_persists_state(monkeypatch):
    page = make_page()

    class FakeMessageBox:
        class Icon:
            Warning = object()

        class StandardButton:
            Yes = 1
            No = 2

        def __init__(self, _parent):
            self.yes_button = DummyDialogButton()

        def setWindowIcon(self, _icon):
            return None

        def setIcon(self, _icon):
            return None

        def setWindowTitle(self, _title):
            return None

        def setText(self, _text):
            return None

        def setStandardButtons(self, _buttons):
            return None

        def setDefaultButton(self, _button):
            return None

        def button(self, which):
            if which == self.StandardButton.Yes:
                return self.yes_button
            return None

        def exec(self):
            return self.StandardButton.Yes

    monkeypatch.setattr(settings_page_mod, "QMessageBox", FakeMessageBox)

    page.monitoring_service.paused = False
    page.on_pause_monitoring_clicked()
    assert page.settings.values[settings_page_mod.SettingsPage.MONITORING_PAUSED_KEY] is True

    page.on_pause_monitoring_clicked()
    assert page.settings.values[settings_page_mod.SettingsPage.MONITORING_PAUSED_KEY] is False


def test_on_delete_all_data_clicked_confirms_then_deletes(monkeypatch):
    page = make_page()
    infos = []
    cleared = {"monitoring": 0, "analysis": 0}
    page.clear_monitoring_cache = lambda: cleared.__setitem__("monitoring", cleared["monitoring"] + 1)
    page.clear_analysis_cache = lambda: cleared.__setitem__("analysis", cleared["analysis"] + 1)

    class FakeMessageBox:
        class _Button:
            def __init__(self):
                self.text = ""

            def setText(self, value):
                self.text = value

        class Icon:
            Warning = object()

        class StandardButton:
            Yes = 1
            No = 2
            Cancel = 4

        def __init__(self, _parent):
            self.standard_buttons = None
            self.yes_button = self._Button()

        def setIcon(self, _icon):
            return None

        def setWindowIcon(self, _icon):
            return None

        def setWindowTitle(self, _title):
            return None

        def setText(self, _text):
            return None

        def setInformativeText(self, _text):
            return None

        def setStandardButtons(self, buttons):
            self.standard_buttons = buttons

        def setDefaultButton(self, _button):
            return None

        def button(self, which):
            if which == self.StandardButton.Yes:
                return self.yes_button
            return None

        def exec(self):
            return self.StandardButton.Yes

        @staticmethod
        def information(parent, title, msg):
            infos.append((parent, title, msg))

    monkeypatch.setattr(settings_page_mod, "QMessageBox", FakeMessageBox)

    page.on_delete_all_data_clicked()

    assert page.monitoring_service.delete_calls == 1
    assert cleared["monitoring"] == 1
    assert cleared["analysis"] == 1
    assert infos == []
    assert page.last_data_status == "All saved monitoring and history data has been deleted."


def test_on_delete_all_data_clicked_aborts_when_not_confirmed(monkeypatch):
    page = make_page()

    class FakeMessageBox:
        class _Button:
            def __init__(self):
                self.text = ""

            def setText(self, value):
                self.text = value

        class Icon:
            Warning = object()

        class StandardButton:
            Yes = 1
            No = 2
            Cancel = 4

        def __init__(self, _parent):
            self.yes_button = self._Button()

        def setIcon(self, _icon):
            return None

        def setWindowIcon(self, _icon):
            return None

        def setWindowTitle(self, _title):
            return None

        def setText(self, _text):
            return None

        def setInformativeText(self, _text):
            return None

        def setStandardButtons(self, _buttons):
            return None

        def setDefaultButton(self, _button):
            return None

        def button(self, which):
            if which == self.StandardButton.Yes:
                return self.yes_button
            return None

        def exec(self):
            return self.StandardButton.No

    monkeypatch.setattr(settings_page_mod, "QMessageBox", FakeMessageBox)

    page.on_delete_all_data_clicked()

    assert page.monitoring_service.delete_calls == 0


def test_on_delete_all_data_clicked_shows_inline_info_when_no_data(monkeypatch):
    page = make_page()
    page.monitoring_service.has_data = False
    infos = []

    class FakeMessageBox:
        class Icon:
            Warning = object()

        class StandardButton:
            Yes = 1
            No = 2
            Cancel = 4

        def __init__(self, _parent):
            raise AssertionError("Confirmation should not open when no data exists")

        @staticmethod
        def information(parent, title, msg):
            infos.append((parent, title, msg))

    monkeypatch.setattr(settings_page_mod, "QMessageBox", FakeMessageBox)

    page.on_delete_all_data_clicked()

    assert page.monitoring_service.delete_calls == 0
    assert infos == []
    assert "no saved data" in page.last_data_status.lower()


def test_load_settings_defaults_logging_toggles_to_enabled():
    page = make_page()

    page.load_settings()

    assert page.ui.cleanup_logging.isChecked() is True
    assert page.ui.alerts_logging.isChecked() is True
    assert page.ui.reports_logging.isChecked() is True


def test_on_logging_toggled_persists_setting_value():
    page = make_page()

    page.on_logging_toggled("logging/custom_flag", False)
    page.on_logging_toggled("logging/custom_flag", True)

    assert page.settings.values["logging/custom_flag"] is True
