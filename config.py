"""Configuration: reuse the AI Copilot plugin's provider/model/key when possible."""

from qgis.core import QgsSettings

from .i18n import tr

PREFIX = "ai_copilot_vision"
COPILOT_PREFIX = "ai_copilot"

PROVIDERS = ["DeepSeek", "OpenAI", "Google Gemini", "Claude (Anthropic)", "Ollama (Local)"]
LOCAL_PROVIDERS = {"Ollama (Local)"}

DEFAULT_BASE = {
    "DeepSeek": "https://api.deepseek.com",
    "OpenAI": "https://api.openai.com/v1",
    "Ollama (Local)": "http://localhost:11434",
}

DEFAULT_MODEL = {
    "DeepSeek": "deepseek-flash",
    "OpenAI": "gpt-4o",
    "Google Gemini": "gemini-2.5-flash",
    "Claude (Anthropic)": "claude-sonnet-4-5",
    "Ollama (Local)": "",
}

def _s():
    return QgsSettings()


def _as_bool(value, default=False):
    if value is None:
        return default
    if isinstance(value, bool):
        return value
    return str(value).strip().lower() in ("1", "true", "yes", "on")


def _clean_key(value):
    """AI Copilot may store a pasted key with quotes, line breaks or invisible characters."""
    text = str(value or "")
    for ch in ("\u200b", "\u200c", "\u200d", "\u2060", "\ufeff"):
        text = text.replace(ch, "")
    text = "".join(text.split())
    return text.strip("\"'")


def read_copilot_config():
    """Read what the user configured in the AI Copilot plugin (live)."""
    s = _s()
    provider = str(s.value(f"{COPILOT_PREFIX}/last_provider", "DeepSeek") or "DeepSeek")
    model = str(s.value(f"{COPILOT_PREFIX}/{provider}_last_model", "") or "")
    key = _clean_key(s.value(f"{COPILOT_PREFIX}/{provider}_api_key", ""))
    return {
        "provider": provider,
        "model": model,
        "api_key": key,
        "base_url": "",
        "source": "AI Copilot",
        "use_copilot": True,
    }


def read_own_config():
    s = _s()
    provider = str(s.value(f"{PREFIX}/provider", "DeepSeek") or "DeepSeek")
    return {
        "provider": provider,
        "model": str(s.value(f"{PREFIX}/model", "") or ""),
        "api_key": _clean_key(s.value(f"{PREFIX}/api_key", "")),
        "base_url": str(s.value(f"{PREFIX}/base_url", "") or ""),
        "source": "本插件",
        "use_copilot": False,
    }


def effective_config():
    """AI Copilot config first (when enabled and usable), otherwise this plugin's own config."""
    s = _s()
    use_copilot = _as_bool(s.value(f"{PREFIX}/use_copilot", True), True)
    if use_copilot:
        cfg = read_copilot_config()
        if cfg["api_key"] or cfg["provider"] in LOCAL_PROVIDERS:
            return cfg
        # AI Copilot is installed but not configured yet: still show its provider/model
        own = read_own_config()
        if own["api_key"]:
            return own
        return cfg
    return read_own_config()


def save_own_config(cfg):
    s = _s()
    s.setValue(f"{PREFIX}/use_copilot", bool(cfg.get("use_copilot", False)))
    s.setValue(f"{PREFIX}/provider", cfg.get("provider", "DeepSeek"))
    s.setValue(f"{PREFIX}/model", cfg.get("model", ""))
    s.setValue(f"{PREFIX}/api_key", cfg.get("api_key", ""))
    s.setValue(f"{PREFIX}/base_url", cfg.get("base_url", ""))
    s.sync()


def auto_vision_enabled():
    return _as_bool(_s().value(f"{PREFIX}/auto_vision", True), True)


def set_auto_vision(value):
    s = _s()
    s.setValue(f"{PREFIX}/auto_vision", bool(value))
    s.sync()


def base_url(cfg):
    return (cfg.get("base_url") or DEFAULT_BASE.get(cfg.get("provider"), "")).rstrip("/")


def vision_model(provider, model):
    """DeepSeek chat/reasoner cannot read images; deepseek-flash can."""
    model = (model or "").strip()
    if provider == "DeepSeek" and auto_vision_enabled():
        low = model.lower()
        if not model or ("flash" not in low and "vision" not in low and "vl" not in low):
            return "deepseek-flash", True
    if not model:
        return DEFAULT_MODEL.get(provider, ""), False
    return model, False


def config_ready(cfg):
    if not cfg.get("provider"):
        return False, tr("config_no_provider")
    if cfg.get("provider") not in LOCAL_PROVIDERS and not cfg.get("api_key"):
        return False, tr("config_no_key")
    if not (cfg.get("model") or "").strip():
        return False, tr("config_no_model")
    return True, ""
