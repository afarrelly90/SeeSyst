import json
import socket
import urllib.error

import pytest

from app.services import ai_provider_service as ai
from app.services import database_service as db


class Response:
    def __init__(self, payload):
        self.body = json.dumps(payload).encode()
    def __enter__(self):
        return self
    def __exit__(self, *_args):
        return False
    def read(self, _limit):
        return self.body


@pytest.mark.parametrize("provider", ["groq", "openai", "gemini"])
def test_direct_request_authenticates_without_putting_key_in_telemetry(monkeypatch, provider):
    captured = []
    def send(request, timeout):
        captured.append(request)
        return Response({"choices": [{"message": {"content": "SUMMARY: Evidence-based result"}}]})
    monkeypatch.setattr(ai, "open_request", send)
    config = ai.AIConfig(provider, "test-chat-model")
    result = ai.analyse(config, "test-private-key", {"cpu": 25, "coverage_fraction": .1})
    request = captured[0]
    assert request.full_url == config.url + "/chat/completions"
    assert request.headers["Authorization"] == "Bearer test-private-key"
    assert b"test-private-key" not in request.data
    body = json.loads(request.data)
    assert body["model"] == "test-chat-model"
    assert "coverage" in body["messages"][0]["content"]
    assert "confirmed throttling" in body["messages"][0]["content"]
    assert "at most 90 words" in body["messages"][0]["content"]
    assert "**Main finding:**" in body["messages"][0]["content"]
    assert "rather than increasing frequency" in body["messages"][0]["content"]
    assert "SUMMARY" in result


def test_encrypted_remembered_key_round_trips_and_can_be_removed():
    config = ai.AIConfig()
    ai.remember_api_key(config, "test-secret-that-must-not-be-plaintext")
    path = ai._key_file(config)
    assert path.exists()
    assert b"test-secret-that-must-not-be-plaintext" not in path.read_bytes()
    ai._SESSION_KEYS.clear()
    assert ai.get_api_key(config) == "test-secret-that-must-not-be-plaintext"
    assert ai.has_api_key(config)
    ai.forget_api_key(config)
    assert not ai.has_api_key(config)
    assert not path.exists()


def test_session_key_does_not_remain_on_disk_after_remember_is_disabled():
    config = ai.AIConfig()
    ai.remember_api_key(config, "old-test-key")
    ai.remember_api_key(config, "new-test-key", remember=False)
    assert not ai._key_file(config).exists()
    assert ai.get_api_key(config) == "new-test-key"
    ai._SESSION_KEYS.clear()
    assert ai.get_api_key(config) == ""


def test_vendor_and_custom_credentials_are_isolated():
    vendor = ai.AIConfig("openai", "test-chat")
    one = ai.AIConfig("custom", "test-chat", "https://one.example/v1")
    two = ai.AIConfig("custom", "test-chat", "https://two.example/v1")
    ai.remember_api_key(vendor, "vendor-test-key", remember=False)
    ai.remember_api_key(one, "custom-test-key", remember=False)
    assert not ai.get_api_key(two)
    assert vendor.credential_id != one.credential_id
    assert ai.AIConfig("openai", "another-model").credential_id == vendor.credential_id
    assert ai.AIConfig("openai", "another-model").identity != vendor.identity


@pytest.mark.parametrize("url", ["http://remote.example/v1", "https://user:secret@example.com/v1", "https://example.com/v1?key=secret", "https://example.com/v1#fragment", "file:///private", "http://localhost.evil.example/v1", "https://example.com:bad/v1", "https://example.com/v1/chat/completions"])
def test_unsafe_or_ambiguous_base_urls_are_rejected(url):
    with pytest.raises(ValueError):
        ai.AIConfig("custom", "test-chat", url).validate()


@pytest.mark.parametrize("url", ["http://localhost:11434/v1", "http://127.0.0.1:1234/v1", "http://[::1]:8080/v1"])
def test_local_services_can_run_without_authentication(monkeypatch, url):
    captured = []
    monkeypatch.setattr(ai, "open_request", lambda request, timeout: captured.append(request) or Response({"choices": [{"message": {"content": "local analysis"}}]}))
    assert ai.analyse(ai.AIConfig("custom", "local-model", url), "", {}) == "local analysis"
    assert "Authorization" not in captured[0].headers


@pytest.mark.parametrize("code", [400, 401, 403, 404, 429, 500])
def test_provider_errors_never_echo_credentials_or_response_bodies(monkeypatch, code):
    def fail(*_args):
        raise urllib.error.HTTPError("https://service.example/secret-test-key", code, "secret-test-key", {}, None)
    monkeypatch.setattr(ai, "open_request", fail)
    with pytest.raises(RuntimeError) as exc:
        ai.analyse(ai.AIConfig(), "secret-test-key", {})
    assert f"HTTP {code}" in str(exc.value)
    assert "secret-test-key" not in str(exc.value)


@pytest.mark.parametrize("error", [socket.timeout(), urllib.error.URLError("secret-test-key")])
def test_network_errors_are_actionable_without_echoing_secrets(monkeypatch, error):
    monkeypatch.setattr(ai, "open_request", lambda *_args: (_ for _ in ()).throw(error))
    with pytest.raises(RuntimeError) as exc:
        ai.analyse(ai.AIConfig(), "secret-test-key", {})
    assert "secret-test-key" not in str(exc.value)
    assert "Could not get an AI response" in str(exc.value)


def test_model_check_is_a_get_without_telemetry(monkeypatch):
    captured = []
    monkeypatch.setattr(ai, "open_request", lambda request, timeout: captured.append(request) or Response({"data": [{"id": "chat-b"}, {"id": "chat-a"}]}))
    assert ai.list_models(ai.AIConfig("openai", ""), "test-key") == ["chat-a", "chat-b"]
    assert captured[0].get_method() == "GET"
    assert captured[0].data is None


def test_fresh_groq_default_uses_current_model_but_preserves_user_model_choices():
    assert ai.load_config().model == "openai/gpt-oss-120b"
    config = ai.AIConfig("groq", "user-chosen-model")
    ai.save_config(config)
    assert ai.load_config().model == "user-chosen-model"


def test_missing_key_fails_before_network_and_redirects_are_refused(monkeypatch):
    monkeypatch.setattr(ai, "open_request", lambda *_: pytest.fail("network must not run"))
    with pytest.raises(ValueError, match="API key"):
        ai.analyse(ai.AIConfig(), "", {})
    with pytest.raises(RuntimeError, match="redirected"):
        ai.NoRedirects().redirect_request(None, None, 302, "", {}, "https://another.example")


def test_invalid_response_and_saved_key_fail_cleanly(monkeypatch):
    monkeypatch.setattr(ai, "open_request", lambda *_: Response({"choices": []}))
    with pytest.raises(RuntimeError, match="did not return analysis text"):
        ai.analyse(ai.AIConfig(), "test-key", {})
    config = ai.AIConfig()
    ai._key_file(config).parent.mkdir(parents=True, exist_ok=True)
    ai._key_file(config).write_bytes(b"broken-ciphertext")
    with pytest.raises(RuntimeError, match="could not be unlocked"):
        ai.get_api_key(config)


def test_settings_contain_configuration_but_no_key():
    config = ai.AIConfig("custom", "chosen-chat", "https://chosen.example/v1")
    ai.remember_api_key(config, "private-test-key")
    ai.save_config(config)
    assert ai.load_config() == config
    settings = ai.app_settings()
    assert "private-test-key" not in str([settings.value(key) for key in settings.allKeys()])


def test_reflected_secret_is_redacted_from_generated_text(monkeypatch):
    monkeypatch.setattr(ai, "open_request", lambda *_: Response({"choices": [{"message": {"content": "Do not store reflected-test-key in reports."}}]}))
    text = ai.analyse(ai.AIConfig(), "reflected-test-key", {})
    assert "reflected-test-key" not in text
    assert "[redacted API key]" in text
