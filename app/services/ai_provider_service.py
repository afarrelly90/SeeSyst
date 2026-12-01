"""Direct, user-configured AI access. No SeeSyst relay or embedded credentials."""
import hashlib
import ipaddress
import json
import os
import socket
import urllib.error
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlsplit
from uuid import uuid4
from PySide6.QtCore import QSettings

from app.services import database_service as db
from app.services.settings_service import app_settings

PROVIDERS = {
    "groq": ("Groq", "https://api.groq.com/openai/v1", "openai/gpt-oss-120b"),
    "openai": ("OpenAI", "https://api.openai.com/v1", ""),
    "gemini": ("Google Gemini", "https://generativelanguage.googleapis.com/v1beta/openai", ""),
    "custom": ("Custom (OpenAI-compatible)", "", ""),
}
CONFIG_KEY = "ai/provider_config_v1"
SETTINGS_OK = QSettings.Status.NoError
_SESSION_KEYS = {}


@dataclass(frozen=True)
class AIConfig:
    provider: str = "groq"
    model: str = "openai/gpt-oss-120b"
    base_url: str = ""

    @property
    def url(self):
        return (self.base_url if self.provider == "custom" else PROVIDERS.get(self.provider, ("", "", ""))[1]).strip().rstrip("/")

    @property
    def local(self):
        host = urlsplit(self.url).hostname
        if host == "localhost":
            return True
        try:
            return ipaddress.ip_address(host).is_loopback
        except ValueError:
            return False

    @property
    def credential_id(self):
        return hashlib.sha256(f"{self.provider}|{self.url}".encode()).hexdigest()

    @property
    def identity(self):
        return hashlib.sha256(f"{self.provider}|{self.url}|{self.model}".encode()).hexdigest()[:24]

    @property
    def label(self):
        return PROVIDERS.get(self.provider, ("Custom",))[0]

    def validate(self, require_model=True):
        if self.provider not in PROVIDERS:
            raise ValueError("Choose an AI provider.")
        try:
            parts = urlsplit(self.url)
            _port = parts.port
            if not parts.hostname or parts.username or parts.password or parts.query or parts.fragment:
                raise ValueError()
            if parts.scheme != "https" and not (parts.scheme == "http" and self.local):
                raise ValueError()
        except ValueError:
            raise ValueError("Use an HTTPS API base URL, or HTTP for a loopback address such as localhost. Do not include credentials or query parameters.") from None
        if self.url.endswith("/chat/completions"):
            raise ValueError("Enter the API base URL without /chat/completions.")
        if require_model and (not self.model.strip() or len(self.model) > 256):
            raise ValueError("Choose a chat model supported by your provider account.")
        return self


def load_config(settings=None):
    settings = settings if settings is not None else app_settings()
    try:
        value = json.loads(settings.value(CONFIG_KEY, "{}"))
        return AIConfig(provider=str(value.get("provider", "groq")),
                        model=str(value.get("model", PROVIDERS["groq"][2])), base_url=str(value.get("base_url", "")))
    except (TypeError, ValueError, AttributeError):
        return AIConfig()


def save_config(config, settings=None):
    config.validate()
    settings = settings if settings is not None else app_settings()
    settings.setValue(CONFIG_KEY, json.dumps({"provider": config.provider, "model": config.model, "base_url": config.url if config.provider == "custom" else ""}))
    settings.sync()
    if hasattr(settings, "status") and settings.status() != SETTINGS_OK:
        raise RuntimeError("AI settings could not be saved. Check local settings permissions.")


def _key_file(config):
    return Path(db.KEY_FILE).parent / "ai_credentials" / (config.credential_id + ".bin")


def has_api_key(config):
    return bool(_SESSION_KEYS.get(config.credential_id)) or _key_file(config).is_file()


def key_is_remembered(config):
    return _key_file(config).is_file()


def validate_key(api_key):
    if len(api_key) > 8192 or not api_key.isascii() or any(char.isspace() for char in api_key):
        raise ValueError("Enter a valid API key without whitespace.")


def remember_api_key(config, api_key, remember=True):
    config.validate(require_model=False)
    api_key = api_key.strip()
    validate_key(api_key)
    if not api_key:
        raise ValueError("Enter a valid API key.")
    path = _key_file(config)
    if remember:
        # Plaintext never touches disk. Use a separate, atomic DPAPI-protected
        # file per provider/base URL so custom services cannot inherit vendor keys.
        protected = db.dpapi_protect(api_key.encode("utf-8"))
        path.parent.mkdir(parents=True, exist_ok=True)
        temporary = path.with_name(uuid4().hex + ".tmp")
        try:
            temporary.write_bytes(protected)
            os.replace(temporary, path)
        finally:
            temporary.unlink(missing_ok=True)
    else:
        path.unlink(missing_ok=True)
    _SESSION_KEYS[config.credential_id] = api_key


def forget_api_key(config):
    _key_file(config).unlink(missing_ok=True)
    _SESSION_KEYS.pop(config.credential_id, None)


def get_api_key(config):
    cached = _SESSION_KEYS.get(config.credential_id)
    if cached:
        return cached
    path = _key_file(config)
    if not path.is_file():
        return ""
    try:
        key = db.dpapi_unprotect(path.read_bytes()).decode("utf-8")
    except Exception:
        raise RuntimeError("The saved API key could not be unlocked. Enter it again in Settings > AI analysis.") from None
    _SESSION_KEYS[config.credential_id] = key
    return key


class NoRedirects(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise RuntimeError("The AI service redirected the request. Check the API base URL in Settings; no credentials were forwarded.")


def open_request(request, timeout):
    return urllib.request.build_opener(NoRedirects()).open(request, timeout=timeout)


def request_json(config, api_key, path, payload=None, timeout=30):
    config.validate(require_model=payload is not None)
    validate_key(api_key)
    if not api_key and not config.local:
        raise ValueError("Add your API key in Settings > AI analysis.")
    headers = {"Content-Type": "application/json", "User-Agent": "SeeSyst/1.0"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"
    request = urllib.request.Request(config.url + "/" + path, headers=headers,
                                     data=json.dumps(payload, allow_nan=False).encode("utf-8") if payload is not None else None,
                                     method="POST" if payload is not None else "GET")
    try:
        with open_request(request, timeout) as response:
            body = response.read(4 * 1024 * 1024 + 1)
        if len(body) > 4 * 1024 * 1024:
            raise RuntimeError("The AI service response was too large.")
        return json.loads(body.decode("utf-8"))
    except urllib.error.HTTPError as exc:
        # Never echo provider bodies or exception URLs; they can contain secrets.
        exc.close()
        messages = {401: "The API key was rejected. Check the key in Settings.",
                    403: "Access was denied. Check API key permissions and model access.",
                    404: "The model or API route was not found. Check the model and base URL.",
                    429: "The provider's rate limit or quota was reached. Check your account usage and billing before retrying."}
        raise RuntimeError(f"AI service error (HTTP {exc.code}). " + messages.get(exc.code, "The provider could not process the request. Check model compatibility or try again later.")) from None
    except (socket.timeout, TimeoutError):
        raise RuntimeError("Could not get an AI response: request timed out. Try again later.") from None
    except urllib.error.URLError:
        raise RuntimeError("Could not get an AI response. Check your connection and API base URL.") from None
    except (UnicodeError, json.JSONDecodeError):
        raise RuntimeError("The AI service did not return a valid JSON response.") from None


def list_models(config, api_key, timeout=15):
    result = request_json(config, api_key, "models", timeout=timeout)
    if not isinstance(result, dict):
        raise RuntimeError("The provider returned an unexpected model-list response.")
    return sorted({item["id"] for item in result.get("data", []) if isinstance(item, dict) and isinstance(item.get("id"), str)})


def analyse(config, api_key, telemetry, timeout=30):
    instructions = (
        "You are a PC telemetry analyst. Analyse only the provided observations. Temperatures in numeric telemetry fields are Celsius. "
        "Respect missing sensors, observation coverage, sampling estimates, and historic average-only data. "
        "High utilisation may be expected for the workload. Do not claim confirmed throttling, hardware failure, process attribution, "
        "or causes that were not measured. Separate evidence, plausible explanations, and uncertainty. Compare previous periods only when available. "
        "Write for a PC owner, using short, direct sentences and familiar language. Lead with what needs attention, not a description of the report. "
        "Return exactly three sections with SUMMARY:, ISSUES:, and RECOMMENDATIONS: headings. Use Markdown bold labels and lists, never HTML or tables. "
        "SUMMARY: at most 90 words in four short labelled lines: **Main finding:** the most important measured signal and one supporting number; "
        "**Change:** one meaningful change versus the previous week, or say comparison is unavailable/too limited; "
        "**Next step:** the single most useful action; **Coverage:** observed hours/coverage and the main limitation. "
        "ISSUES: at most three bullets, highest priority first. Each must have **a short title:** a concrete reading/frequency and why it matters, "
        "at most 45 words each. Say 'No additional concern established from the available readings' if appropriate; do not fill the list with minor peaks. "
        "RECOMMENDATIONS: at most three numbered steps, at most 40 words each. Use **an action title:** what to do and what reading/symptom to check afterward. "
        "Avoid repeating the summary or listing every metric. Do not invent configurable sampling controls, app history, workload context, or hardware limits. "
        "Low coverage means unobserved time, not necessarily a sampling problem; suggest keeping monitoring on during normal use rather than increasing frequency. "
        "App names and matches describe observed top-app appearances, not confirmed causes or whole-period usage. "
        "No measured fault does not establish safety or rule out hardware problems. If data is insufficient, say so instead of calling the system healthy."
    )
    return complete(config, api_key, instructions, telemetry, timeout)


def complete(config, api_key, instructions, data, timeout=30, max_tokens=4096, extra=None):
    """Shared authenticated transport for explicit, user-requested AI features."""
    payload = {"model": config.model, "messages": [{"role": "system", "content": instructions},
               {"role": "user", "content": "Analyse this system snapshot:\n" + json.dumps(data, allow_nan=False)}]}
    payload["max_completion_tokens" if config.provider in ("openai", "groq") else "max_tokens"] = max_tokens
    payload.update(extra or {})
    if config.provider == "openai":
        payload["store"] = False
    response = request_json(config, api_key, "chat/completions", payload, timeout)
    try:
        message = response["choices"][0]["message"]["content"]
        if isinstance(message, list):
            message = "\n".join(item["text"] for item in message if isinstance(item, dict) and isinstance(item.get("text"), str))
        if not isinstance(message, str) or not message.strip():
            raise ValueError()
        return message.strip().replace(api_key, "[redacted API key]") if api_key else message.strip()
    except (KeyError, IndexError, TypeError, ValueError):
        raise RuntimeError("The provider did not return analysis text. Check that the selected model supports chat completions.") from None
