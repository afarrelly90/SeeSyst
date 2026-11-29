"""User-owned provider configuration and encrypted API key controls."""
from PySide6.QtCore import QObject, QRunnable, QThreadPool, Signal
from PySide6.QtWidgets import (QCheckBox, QComboBox, QFormLayout, QGroupBox, QHBoxLayout,
                               QLabel, QLineEdit, QPushButton, QVBoxLayout)

from app.services import ai_provider_service as ai


class ModelSignals(QObject):
    loaded = Signal(int, list)
    failed = Signal(int, str)


class ModelWorker(QRunnable):
    def __init__(self, generation, config, api_key):
        super().__init__()
        self.generation, self.config, self._api_key = generation, config, api_key
        self.signals = ModelSignals()

    def run(self):
        try:
            self.signals.loaded.emit(self.generation, ai.list_models(self.config, self._api_key))
        except Exception as exc:
            self.signals.failed.emit(self.generation, str(exc))
        finally:
            self._api_key = ""


class AISettingsPanel(QGroupBox):
    configuration_changed = Signal()

    def __init__(self, parent=None):
        super().__init__("AI analysis — your provider", parent)
        self.setObjectName("ai_settings_panel")
        self.pool = QThreadPool(self)
        self.pool.setMaxThreadCount(1)
        self.generation = 0
        layout = QVBoxLayout(self)
        description = QLabel("Optional: use your own API account for AI reports. Local analysis works without a key. "
                             "Requests go directly to your selected provider; any usage charges belong to your account.")
        description.setWordWrap(True)
        layout.addWidget(description)
        form = QFormLayout()
        form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)
        self.provider = QComboBox()
        for key, (label, _url, _model) in ai.PROVIDERS.items():
            self.provider.addItem(label, key)
        self.model = QComboBox()
        self.model.setEditable(True)
        self.model.lineEdit().setPlaceholderText("Enter or select a chat model ID")
        self.base_url = QLineEdit()
        self.base_url.setPlaceholderText("https://your-provider.example/v1")
        self.key = QLineEdit()
        self.key.setEchoMode(QLineEdit.EchoMode.Password)
        self.key.setAccessibleName("AI provider API key")
        self.key.setPlaceholderText("Paste your API key here")
        self.remember = QCheckBox("Remember key on this Windows account (encrypted)")
        self.remember.setChecked(True)
        form.addRow("Provider", self.provider)
        form.addRow("Chat model", self.model)
        form.addRow("API base URL", self.base_url)
        form.addRow("API key", self.key)
        form.addRow("", self.remember)
        layout.addLayout(form)
        buttons = QHBoxLayout()
        self.save_button = QPushButton("Save AI settings")
        self.check_button = QPushButton("Check key / load models")
        self.remove_button = QPushButton("Remove key")
        for button in (self.save_button, self.check_button, self.remove_button):
            buttons.addWidget(button)
        buttons.addStretch()
        layout.addLayout(buttons)
        self.status = QLabel()
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        note = QLabel("Checking a key lists available models; it does not send monitoring data. "
                      "Custom services must support OpenAI-compatible chat completions. Choose a chat model your account can access.")
        note.setWordWrap(True)
        layout.addWidget(note)
        saved = ai.load_config()
        index = self.provider.findData(saved.provider)
        self.provider.setCurrentIndex(max(0, index))
        self._select_provider()
        if saved.provider in ai.PROVIDERS:
            self.model.setEditText(saved.model)
            self.base_url.setText(saved.url)
        self.provider.currentIndexChanged.connect(self._select_provider)
        self.base_url.textChanged.connect(self._base_changed)
        self.key.textChanged.connect(self._invalidate_check)
        self.save_button.clicked.connect(self.save)
        self.remove_button.clicked.connect(self.remove_key)
        self.check_button.clicked.connect(self.check_key)

    def config(self):
        return ai.AIConfig(self.provider.currentData(), self.model.currentText().strip(), self.base_url.text().strip())

    def _invalidate_check(self, *_args):
        self.generation += 1
        self.check_button.setEnabled(True)

    def _base_changed(self, *_args):
        self._invalidate_check()
        self._key_status()

    def _select_provider(self, *_args):
        self.generation += 1
        provider = self.provider.currentData()
        _name, url, model = ai.PROVIDERS[provider]
        saved = ai.load_config()
        self.model.clear()
        self.model.setEditText(saved.model if saved.provider == provider else model)
        self.base_url.setReadOnly(provider != "custom")
        self.base_url.setText(saved.url if saved.provider == provider else url)
        self.key.clear()  # Never carry a pasted vendor key into another provider.
        self._key_status()

    def _key_status(self):
        config = self.config()
        available = ai.has_api_key(config)
        if available:
            self.remember.setChecked(ai.key_is_remembered(config))
        self.key.setPlaceholderText("Key configured; leave blank to keep it" if available else "Paste your API key here")
        self.remove_button.setEnabled(available)
        self.status.setText("Key configured for this provider. Save to apply any model changes." if available else "No key configured. Add one, or use a local loopback service without authentication.")

    def save(self):
        try:
            config = self.config().validate()
            key = self.key.text().strip()
            if key:
                ai.remember_api_key(config, key, self.remember.isChecked())
            elif not config.local and not ai.has_api_key(config):
                raise ValueError("Enter an API key for this provider.")
            elif ai.has_api_key(config):
                ai.remember_api_key(config, ai.get_api_key(config), self.remember.isChecked())
            ai.save_config(config)
            self.key.clear()
            self._key_status()
            self.status.setText("AI settings saved. " + ("The key is encrypted for this Windows account." if self.remember.isChecked() and ai.has_api_key(config) else "The key is kept for this session only." if ai.has_api_key(config) else "No API key will be sent to this local service."))
            self.configuration_changed.emit()
        except Exception as exc:
            self.status.setText(f"Could not save AI settings: {exc}")

    def remove_key(self):
        try:
            self.generation += 1
            self.check_button.setEnabled(True)
            ai.forget_api_key(self.config())
            self.key.clear()
            self._key_status()
            self.status.setText("API key removed for this provider.")
            self.configuration_changed.emit()
        except Exception:
            self.status.setText("The API key could not be removed. Check local file permissions and try again.")

    def check_key(self):
        try:
            config = self.config().validate(require_model=False)
            key = self.key.text().strip() or ai.get_api_key(config)
            if not key and not config.local:
                raise ValueError("Enter an API key first.")
            self.generation += 1
            self.pool.clear()
            self.check_button.setEnabled(False)
            self.status.setText("Checking the provider and loading models…")
            worker = ModelWorker(self.generation, config, key)
            worker.signals.loaded.connect(self._models_loaded)
            worker.signals.failed.connect(self._models_failed)
            self.pool.start(worker)
        except Exception as exc:
            self.status.setText(str(exc))

    def _models_loaded(self, generation, models):
        if generation != self.generation:
            return
        selected = self.model.currentText()
        self.model.clear()
        self.model.addItems(models)
        self.model.setEditText(selected)
        self.check_button.setEnabled(True)
        self.status.setText(f"Provider accepted the request; {len(models)} models listed. Select a chat model and save. "
                            "Model access and billing are checked when you run analysis.")

    def _models_failed(self, generation, error):
        if generation != self.generation:
            return
        self.check_button.setEnabled(True)
        self.status.setText(error + " Some custom services do not implement model listing; you can enter a model manually.")

    def shutdown(self):
        self.generation += 1
        self.pool.clear()
        self.pool.waitForDone()
