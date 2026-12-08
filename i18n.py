"""Tiny runtime translation layer for the plugin UI (Chinese / English)."""

from qgis.PyQt.QtCore import QLocale
from qgis.core import QgsSettings

PREFIX = "ai_copilot_vision"
LANGUAGE_KEY = f"{PREFIX}/language"

LANGUAGES = ("auto", "zh", "en")

_STRINGS = {
    "zh": {
        "action_text": "截图问答（AI Copilot）",
        "action_tip": "框选屏幕区域，把截图和问题发送给 AI Copilot",
        "menu_name": "AI Copilot",
        "warn_title": "AI Copilot 截图问答",
        "capture_failed": "无法截取屏幕。",
        "overlay_title": "框选截图区域",
        "overlay_hint": "拖动鼠标框选要提问的区域    ·    Esc 取消",
        "dialog_title": "AI Copilot 截图问答",
        "header_title": "截图问答",
        "recapture": "重新截图",
        "settings": "设置",
        "close": "关闭",
        "section_shot": "框选截图",
        "section_answer": "回答",
        "placeholder": "针对截图提问，例如：这个报错是什么意思？帮我把图中的数字读出来…",
        "ready": "就绪",
        "not_configured_chip": "未配置",
        "not_configured_status": "尚未配置 AI，请点“设置”",
        "need_question": "请先输入问题",
        "requesting": "正在请求…",
        "stopped": "已停止",
        "receiving": "正在接收回答…",
        "failed": "请求失败",
        "done_chars": "完成 · {n} 字",
        "send": "发送",
        "stop": "停止",
        "hint_send": "Ctrl+Enter 发送",
        "no_config_error": "没有读到可用的 AI 配置。请点右上角“设置”，或在 AI Copilot 里配置好 API Key。",
        "png_error": "截图编码失败，请重新截图。",
        "you_label": "**你：**",
        "ai_label": "**AI：**",
        "vision_suffix": " · 读图",
        "vision_badge": "读图",
        "settings_title": "AI Copilot 截图问答 · 设置",
        "settings_header": "AI 服务设置",
        "settings_hint": (
            "默认直接读取 AI Copilot 面板里已经配置好的服务商、模型和 API Key。"
            "如果只想给截图问答单独配置，可以取消下面的勾选。"
        ),
        "use_copilot": "使用 AI Copilot 的配置（推荐）",
        "provider_label": "服务商",
        "model_label": "模型",
        "model_placeholder": "例如 deepseek-flash / gpt-4o",
        "key_placeholder": "粘贴 API Key",
        "show": "显示",
        "hide": "隐藏",
        "base_label": "接口地址",
        "base_placeholder": "留空使用官方地址；可填中转/本地地址",
        "auto_vision": "DeepSeek 聊天模型自动改用 deepseek-flash 读图",
        "auto_vision_tip": "deepseek-chat / deepseek-reasoner 不支持图片输入，勾选后会自动切换。",
        "source_copilot": "当前来源：AI Copilot",
        "source_own": "当前来源：本插件单独配置",
        "read_from_copilot": "从 AI Copilot 读取",
        "save": "保存",
        "cancel": "取消",
        "warn_key_title": "缺少 API Key",
        "warn_key_body": "请填写 API Key，或勾选使用 AI Copilot 的配置。",
        "warn_model_title": "缺少模型",
        "warn_model_body": "请填写模型名称，例如 deepseek-flash。",
        "copilot_missing_key": "AI Copilot 里还没有填 API Key，请先到 AI Copilot 面板 Settings 里配置。",
        "copilot_loaded": "已读取 AI Copilot 当前的服务商、模型和 Key。",
        "provider_locked_tip": "来源为 AI Copilot，修改请到 AI Copilot 面板",
        "language_label": "界面语言",
        "language_auto": "跟随系统 / Auto",
        "language_zh": "中文",
        "language_en": "English",
        "language_hint": "切换后立即生效",
        "default_model": "模型名称",
        "default_base": "留空使用官方地址",
        "no_model": "没有可用的模型，请先在 AI Copilot 或本插件设置里选择模型。",
        "no_content": "没有要发送的内容。",
        "unsupported_provider": "暂不支持的服务商：{provider}",
        "hint_400": "请求被拒绝。常见原因：模型名不对，或当前模型不支持图片输入。",
        "hint_401": "API Key 无效或已过期。请检查 AI Copilot 里的 Key。",
        "hint_402": "账户余额不足。",
        "hint_403": "没有权限访问该模型或接口。",
        "hint_404": "模型或接口地址不存在，请检查模型名。",
        "hint_413": "截图太大，请框选小一点的区域。",
        "hint_422": "请求参数不被接受，请检查模型是否支持图片。",
        "hint_429": "请求太频繁或额度用尽，请稍后再试。",
        "hint_500": "服务商内部错误，请稍后再试。",
        "hint_502": "服务商网关错误，请稍后再试。",
        "hint_503": "服务商繁忙，请稍后再试。",
        "hint_504": "服务商超时，请稍后再试。",
        "hint_default": "请求失败。",
        "hint_deepseek_image": "当前 DeepSeek 模型不支持图片。请改用 deepseek-flash（本插件会自动切换）。",
        "connect_failed": "{provider}：无法连接（{detail}）。请检查网络/QGIS 代理设置。",
        "network_error": "网络错误",
        "content_filtered": "服务商的内容安全策略拒绝了这张截图。",
        "gemini_blocked": "Gemini 拒绝了这次请求：{reason}",
        "http_error": "{provider} HTTP {status}：{hint}\n{detail}",
        "timeout": "请求超时（180 秒）。请检查网络，或换一个更快的模型。",
        "empty_response": "{provider} 返回了空响应，请重试。",
        "network_manager": "QGIS 网络管理器不可用。",
        "build_failed": "构造请求失败：{error}",
        "config_no_provider": "没有选择 AI 服务商。",
        "config_no_key": "没有读到 API Key。请先在 AI Copilot 面板的 Settings 里填好 Key，或在本插件设置里单独配置。",
        "config_no_model": "没有选择模型。请先在 AI Copilot 里选择模型。",
    },
    "en": {
        "action_text": "Screenshot Q&A (AI Copilot)",
        "action_tip": "Select a screen region and send the screenshot plus your question to AI Copilot",
        "menu_name": "AI Copilot",
        "warn_title": "AI Copilot Screenshot Q&A",
        "capture_failed": "Could not capture the screen.",
        "overlay_title": "Select screenshot area",
        "overlay_hint": "Drag to select the area to ask about    ·    Esc to cancel",
        "dialog_title": "AI Copilot Screenshot Q&A",
        "header_title": "Screenshot Q&A",
        "recapture": "Recapture",
        "settings": "Settings",
        "close": "Close",
        "section_shot": "Screenshot",
        "section_answer": "Answer",
        "placeholder": "Ask about the screenshot, e.g. What does this error mean? Read the numbers in the image…",
        "ready": "Ready",
        "not_configured_chip": "Not configured",
        "not_configured_status": "AI is not configured. Click Settings.",
        "need_question": "Please enter a question first",
        "requesting": "Requesting…",
        "stopped": "Stopped",
        "receiving": "Receiving answer…",
        "failed": "Request failed",
        "done_chars": "Done · {n} chars",
        "send": "Send",
        "stop": "Stop",
        "hint_send": "Ctrl+Enter to send",
        "no_config_error": (
            "No usable AI configuration found. Click Settings in the top-right corner, "
            "or configure an API key in AI Copilot."
        ),
        "png_error": "Could not encode the screenshot. Please recapture.",
        "you_label": "**You:**",
        "ai_label": "**AI:**",
        "vision_suffix": " · vision",
        "vision_badge": "vision",
        "settings_title": "AI Copilot Screenshot Q&A · Settings",
        "settings_header": "AI service settings",
        "settings_hint": (
            "By default this plugin reads the provider, model and API key already configured "
            "in the AI Copilot panel. Clear the checkbox below to configure it separately."
        ),
        "use_copilot": "Use AI Copilot's configuration (recommended)",
        "provider_label": "Provider",
        "model_label": "Model",
        "model_placeholder": "e.g. deepseek-flash / gpt-4o",
        "key_placeholder": "Paste API key",
        "show": "Show",
        "hide": "Hide",
        "base_label": "Base URL",
        "base_placeholder": "Leave blank for the official endpoint; proxy/local URLs are supported",
        "auto_vision": "Switch DeepSeek chat models to deepseek-flash for images",
        "auto_vision_tip": "deepseek-chat / deepseek-reasoner do not accept images; they are switched automatically.",
        "source_copilot": "Current source: AI Copilot",
        "source_own": "Current source: this plugin",
        "read_from_copilot": "Read from AI Copilot",
        "save": "Save",
        "cancel": "Cancel",
        "warn_key_title": "Missing API key",
        "warn_key_body": "Enter an API key, or enable Use AI Copilot's configuration.",
        "warn_model_title": "Missing model",
        "warn_model_body": "Enter a model name, e.g. deepseek-flash.",
        "copilot_missing_key": "AI Copilot has no API key yet. Configure it in the AI Copilot panel Settings.",
        "copilot_loaded": "Loaded the current provider, model and key from AI Copilot.",
        "provider_locked_tip": "Source is AI Copilot; edit it in the AI Copilot panel",
        "language_label": "Interface language",
        "language_auto": "Follow system / Auto",
        "language_zh": "中文",
        "language_en": "English",
        "language_hint": "Applies immediately",
        "default_model": "Model name",
        "default_base": "Leave blank for the official endpoint",
        "no_model": "No model available. Select a model in AI Copilot or in this plugin's settings.",
        "no_content": "Nothing to send.",
        "unsupported_provider": "Unsupported provider: {provider}",
        "hint_400": "Request rejected. Common causes: wrong model name, or the model does not accept images.",
        "hint_401": "Invalid or expired API key. Check the key in AI Copilot.",
        "hint_402": "Insufficient account balance.",
        "hint_403": "No permission for this model or endpoint.",
        "hint_404": "Model or endpoint not found. Check the model name.",
        "hint_413": "Screenshot too large. Select a smaller region.",
        "hint_422": "Request parameters rejected. Check whether the model supports images.",
        "hint_429": "Rate limit or quota exceeded. Try again later.",
        "hint_500": "Provider internal error. Try again later.",
        "hint_502": "Provider gateway error. Try again later.",
        "hint_503": "Provider is busy. Try again later.",
        "hint_504": "Provider timed out. Try again later.",
        "hint_default": "Request failed.",
        "hint_deepseek_image": (
            "This DeepSeek model does not support images. Use deepseek-flash "
            "(this plugin switches automatically)."
        ),
        "connect_failed": "{provider}: cannot connect ({detail}). Check the network/QGIS proxy settings.",
        "network_error": "network error",
        "content_filtered": "The provider's safety policy rejected this screenshot.",
        "gemini_blocked": "Gemini rejected the request: {reason}",
        "http_error": "{provider} HTTP {status}: {hint}\n{detail}",
        "timeout": "Request timed out (180 s). Check the network or choose a faster model.",
        "empty_response": "{provider} returned an empty response. Please retry.",
        "network_manager": "QGIS network manager is unavailable.",
        "build_failed": "Could not build the request: {error}",
        "config_no_provider": "No AI provider selected.",
        "config_no_key": (
            "No API key found. Fill it in the AI Copilot panel Settings, "
            "or configure this plugin separately."
        ),
        "config_no_model": "No model selected. Select a model in AI Copilot first.",
    },
}


def system_language():
    """Resolve QGIS/OS locale without importing QgsApplication (cheap and safe)."""
    locale = ""
    try:
        from qgis.core import QgsApplication

        locale = str(QgsApplication.locale() or "")
    except Exception:
        locale = ""
    if not locale:
        try:
            locale = QLocale.system().name()
        except Exception:
            locale = ""
    return "zh" if locale.lower().startswith("zh") else "en"


def language_setting():
    try:
        value = str(QgsSettings().value(LANGUAGE_KEY, "auto") or "auto")
    except Exception:
        value = "auto"
    return value if value in LANGUAGES else "auto"


def current_language():
    setting = language_setting()
    return system_language() if setting == "auto" else setting


def set_language(value):
    value = value if value in LANGUAGES else "auto"
    try:
        settings = QgsSettings()
        settings.setValue(LANGUAGE_KEY, value)
        settings.sync()
    except Exception:
        pass
    return value


def tr(key, **kwargs):
    """Translate a UI string. Unknown keys fall back to English, then the key."""
    language = current_language()
    text = _STRINGS.get(language, {}).get(key)
    if text is None:
        text = _STRINGS["en"].get(key, key)
    if kwargs:
        try:
            return text.format(**kwargs)
        except (KeyError, IndexError, ValueError):
            return text
    return text
