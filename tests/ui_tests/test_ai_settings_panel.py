import pytest
from PySide6.QtWidgets import QLineEdit

from app.pages.ai_settings_panel import AISettingsPanel
from app.services import ai_provider_service as ai


@pytest.fixture
def panel(qtbot):
    widget = AISettingsPanel()
    qtbot.addWidget(widget)
    yield widget
    widget.shutdown()


def test_key_is_masked_saved_encrypted_and_removed(panel):
    assert panel.key.echoMode() == QLineEdit.EchoMode.Password
    panel.key.setText("test-ui-key")
    panel.save()
    config = ai.load_config()
    assert ai.get_api_key(config) == "test-ui-key"
    assert not panel.key.text()
    assert "test-ui-key" not in panel.status.text()
    assert ai.key_is_remembered(config)
    panel.remove_key()
    assert not ai.has_api_key(config)
    assert not panel.remove_button.isEnabled()


def test_switching_provider_clears_pasted_key_and_requires_model(panel):
    panel.key.setText("test-groq-key")
    panel.provider.setCurrentIndex(panel.provider.findData("openai"))
    assert not panel.key.text()
    assert panel.base_url.isReadOnly()
    panel.key.setText("test-openai-key")
    panel.save()
    assert "chat model" in panel.status.text()
    panel.model.setEditText("chosen-chat")
    panel.remember.setChecked(False)
    panel.save()
    assert ai.load_config().provider == "openai"
    assert not ai.key_is_remembered(ai.load_config())
    assert "session only" in panel.status.text()


def test_check_lists_models_without_saving_a_pasted_key(panel, qtbot, monkeypatch):
    captured = []
    monkeypatch.setattr(ai, "list_models", lambda config, key: captured.append((config, key)) or ["model-one", "model-two"])
    panel.key.setText("unsaved-test-key")
    panel.check_key()
    qtbot.waitUntil(lambda: panel.check_button.isEnabled(), timeout=5000)
    assert captured[0][1] == "unsaved-test-key"
    assert panel.model.count() == 2
    assert not ai.has_api_key(panel.config())
    assert "2 models" in panel.status.text()


def test_custom_base_change_cannot_reuse_a_vendor_key(panel):
    ai.remember_api_key(ai.AIConfig(), "vendor-test-key", remember=False)
    panel.provider.setCurrentIndex(panel.provider.findData("custom"))
    panel.base_url.setText("https://custom.example/v1")
    panel.model.setEditText("custom-chat")
    panel.save()
    assert "Enter an API key" in panel.status.text()
    panel.base_url.setText("http://localhost:1234/v1")
    panel.save()
    assert ai.load_config().local
    assert not ai.get_api_key(ai.load_config())


def test_stale_model_check_does_not_overwrite_provider_change(panel):
    generation = panel.generation
    panel.provider.setCurrentIndex(panel.provider.findData("gemini"))
    panel._models_loaded(generation, ["old-provider-model"])
    assert "old-provider-model" not in [panel.model.itemText(index) for index in range(panel.model.count())]
