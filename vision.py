"""Provider-specific vision requests and streaming response parsing."""

import base64
import json
import urllib.parse

from qgis.core import QgsNetworkAccessManager
from qgis.PyQt.QtCore import QObject, QTimer, QUrl, pyqtSignal
from qgis.PyQt.QtNetwork import QNetworkReply, QNetworkRequest

from .config import base_url, vision_model
from .i18n import tr
from .prompts import project_context, system_prompt

TIMEOUT_MS = 180000


class StreamError(Exception):
    pass


# --------------------------------------------------------------------------- payloads
def _data_url(png_bytes):
    return "data:image/png;base64," + base64.b64encode(png_bytes).decode("ascii")


def _openai_messages(turns, image_b64):
    messages = []
    last = len(turns) - 1
    for index, turn in enumerate(turns):
        role = turn.get("role", "user")
        text = turn.get("text", "")
        if index == last and role == "user" and image_b64:
            content = [
                {"type": "text", "text": text},
                {"type": "image_url", "image_url": {"url": _data_url(image_b64)}},
            ]
        else:
            content = text
        messages.append({"role": role, "content": content})
    return messages


def _gemini_contents(turns, image_b64):
    contents = []
    last = len(turns) - 1
    for index, turn in enumerate(turns):
        role = "model" if turn.get("role") == "assistant" else "user"
        parts = [{"text": turn.get("text", "")}]
        if index == last and role == "user" and image_b64:
            parts.append(
                {
                    "inlineData": {
                        "mimeType": "image/png",
                        "data": base64.b64encode(image_b64).decode("ascii"),
                    }
                }
            )
        contents.append({"role": role, "parts": parts})
    return contents


def _claude_messages(turns, image_b64):
    messages = []
    last = len(turns) - 1
    for index, turn in enumerate(turns):
        role = "assistant" if turn.get("role") == "assistant" else "user"
        text = turn.get("text", "")
        if index == last and role == "user" and image_b64:
            content = [
                {
                    "type": "image",
                    "source": {
                        "type": "base64",
                        "media_type": "image/png",
                        "data": base64.b64encode(image_b64).decode("ascii"),
                    },
                },
                {"type": "text", "text": text},
            ]
        else:
            content = text
        messages.append({"role": role, "content": content})
    return messages


def _ollama_messages(turns, image_b64):
    messages = []
    last = len(turns) - 1
    for index, turn in enumerate(turns):
        role = turn.get("role", "user")
        message = {"role": role, "content": turn.get("text", "")}
        if index == last and role == "user" and image_b64:
            message["images"] = [base64.b64encode(image_b64).decode("ascii")]
        messages.append(message)
    return messages


def build_request(cfg, system_prompt, turns, image_b64):
    """Return (url, headers, payload) for the configured provider."""
    provider = cfg.get("provider", "")
    key = (cfg.get("api_key") or "").strip()
    model, _auto = vision_model(provider, cfg.get("model", ""))
    if not model:
        raise StreamError(tr("no_model"))
    if not turns:
        raise StreamError(tr("no_content"))

    headers = {}
    if provider in ("OpenAI", "DeepSeek"):
        base = base_url(cfg) or ("https://api.deepseek.com" if provider == "DeepSeek" else "https://api.openai.com/v1")
        url = base + "/chat/completions"
        headers = {"Authorization": f"Bearer {key}"}
        payload = {
            "model": model,
            "messages": [{"role": "system", "content": system_prompt}]
            + _openai_messages(turns, image_b64),
            "stream": True,
        }
        return url, headers, payload

    if provider == "Google Gemini":
        model_name = model.replace("models/", "", 1)
        url = (
            "https://generativelanguage.googleapis.com/v1beta/models/"
            + urllib.parse.quote(model_name, safe="")
            + ":streamGenerateContent?alt=sse"
        )
        headers = {"x-goog-api-key": key}
        payload = {
            "systemInstruction": {"parts": [{"text": system_prompt}]},
            "contents": _gemini_contents(turns, image_b64),
            "generationConfig": {"temperature": 0.2},
        }
        return url, headers, payload

    if provider == "Claude (Anthropic)":
        url = "https://api.anthropic.com/v1/messages"
        headers = {"x-api-key": key, "anthropic-version": "2023-06-01"}
        payload = {
            "model": model,
            "max_tokens": 4096,
            "system": system_prompt,
            "messages": _claude_messages(turns, image_b64),
            "stream": True,
            "temperature": 0.2,
        }
        return url, headers, payload

    if provider == "Ollama (Local)":
        base = base_url(cfg) or "http://localhost:11434"
        url = base + "/api/chat"
        payload = {
            "model": model,
            "stream": True,
            "messages": [{"role": "system", "content": system_prompt}]
            + _ollama_messages(turns, image_b64),
        }
        return url, headers, payload

    raise StreamError(tr("unsupported_provider", provider=provider))


# --------------------------------------------------------------------------- parsing
def parse_line(provider, line):
    """Return text fragments from one SSE/NDJSON line. Raise StreamError on errors."""
    if not line:
        return []
    if line.startswith("event:") or line.startswith(":"):
        return []
    data = line
    if data.startswith("data:"):
        data = data[5:].strip()
    if not data:
        return []
    if data == "[DONE]":
        return []
    try:
        chunk = json.loads(data)
    except json.JSONDecodeError:
        return []

    if isinstance(chunk, dict) and chunk.get("error"):
        error = chunk["error"]
        if isinstance(error, dict):
            raise StreamError(str(error.get("message") or error))
        raise StreamError(str(error))

    if provider in ("OpenAI", "DeepSeek"):
        for choice in chunk.get("choices", []) or []:
            if choice.get("finish_reason") == "content_filter":
                raise StreamError(tr("content_filtered"))
            message = choice.get("message") or {}
            if message.get("content"):
                return [message["content"]]
            delta = choice.get("delta") or {}
            content = delta.get("content")
            if content:
                return [content]
        return []

    if provider == "Google Gemini":
        feedback = chunk.get("promptFeedback") or {}
        if feedback.get("blockReason"):
            raise StreamError(tr("gemini_blocked", reason=feedback["blockReason"]))
        out = []
        for candidate in chunk.get("candidates", []) or []:
            for part in (candidate.get("content") or {}).get("parts", []) or []:
                if part.get("text") and not part.get("thought"):
                    out.append(part["text"])
        return out

    if provider == "Claude (Anthropic)":
        if chunk.get("type") == "error":
            error = chunk.get("error") or {}
            raise StreamError(str(error.get("message") or error))
        if chunk.get("type") == "content_block_delta":
            delta = chunk.get("delta") or {}
            if delta.get("type") == "text_delta" and delta.get("text"):
                return [delta["text"]]
        if chunk.get("type") == "message":
            out = []
            for block in chunk.get("content", []) or []:
                if block.get("type") == "text" and block.get("text"):
                    out.append(block["text"])
            return out
        return []

    if provider == "Ollama (Local)":
        if chunk.get("error"):
            raise StreamError(str(chunk["error"]))
        content = (chunk.get("message") or {}).get("content") or chunk.get("response")
        return [content] if content else []

    return []


def friendly_error(provider, status, body, model):
    detail = ""
    try:
        parsed = json.loads(body)
        if isinstance(parsed, dict):
            error = parsed.get("error")
            if isinstance(error, dict):
                detail = str(error.get("message") or error)
            elif error:
                detail = str(error)
            detail = detail or str(parsed.get("message") or "")
    except Exception:
        detail = (body or "").strip()
    detail = detail.replace("\n", " ")[:500]

    hints = {
        400: tr("hint_400"),
        401: tr("hint_401"),
        402: tr("hint_402"),
        403: tr("hint_403"),
        404: tr("hint_404"),
        413: tr("hint_413"),
        422: tr("hint_422"),
        429: tr("hint_429"),
        500: tr("hint_500"),
        502: tr("hint_502"),
        503: tr("hint_503"),
        504: tr("hint_504"),
    }
    hint = hints.get(status, tr("hint_default"))
    if provider == "DeepSeek" and status == 400 and "image" in (detail or "").lower():
        hint = tr("hint_deepseek_image")
    if status == 0:
        return tr("connect_failed", provider=provider, detail=detail or tr("network_error"))
    return tr("http_error", provider=provider, status=status, hint=hint, detail=detail).strip()


# --------------------------------------------------------------------------- client
class VisionClient(QObject):
    """Async streaming client using QGIS' network manager (proxy and SSL aware)."""

    chunk = pyqtSignal(str)
    failed = pyqtSignal(str)
    completed = pyqtSignal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._reply = None
        self._buffer = b""
        self._raw = b""
        self._parts = []
        self._done = False
        self._cancelled = False
        self._provider = ""
        self._model = ""
        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.timeout.connect(self._on_timeout)
        self.model_used = ""
        self.auto_switched = False

    def start(self, cfg, image_png, turns, iface=None):
        self._provider = cfg.get("provider", "")
        model, auto = vision_model(self._provider, cfg.get("model", ""))
        self._model = model
        self.model_used = model
        self.auto_switched = auto
        system = system_prompt()
        context = project_context(iface)
        if context:
            system = system + "\n\n" + context

        try:
            url, headers, payload = build_request(cfg, system, turns, image_png)
        except StreamError as exc:
            QTimer.singleShot(0, lambda: self._fail(str(exc)))
            return
        except Exception as exc:
            QTimer.singleShot(0, lambda e=exc: self._fail(tr("build_failed", error=e)))
            return

        request = QNetworkRequest(QUrl(url))
        request.setHeader(QNetworkRequest.ContentTypeHeader, "application/json")
        request.setRawHeader(b"Accept", b"text/event-stream")
        request.setAttribute(QNetworkRequest.FollowRedirectsAttribute, True)
        for name, value in headers.items():
            request.setRawHeader(name.encode("utf-8"), str(value).encode("utf-8"))

        manager = QgsNetworkAccessManager.instance()
        if manager is None:
            self._fail(tr("network_manager"))
            return
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self._reply = manager.post(request, body)
        self._reply.readyRead.connect(self._on_ready_read)
        self._reply.finished.connect(self._on_finished)
        self._timer.start(TIMEOUT_MS)

    def cancel(self):
        if self._done:
            return
        self._cancelled = True
        self._done = True
        self._timer.stop()
        if self._reply is not None:
            self._reply.abort()
        self.completed.emit("".join(self._parts))

    def _on_ready_read(self):
        if self._reply is None or self._done:
            return
        data = bytes(self._reply.readAll())
        if not data:
            return
        self._raw += data
        self._buffer += data
        while b"\n" in self._buffer:
            raw, self._buffer = self._buffer.split(b"\n", 1)
            self._consume(raw)
            if self._done:
                return

    def _consume(self, raw):
        line = raw.decode("utf-8", "replace").strip()
        try:
            fragments = parse_line(self._provider, line)
        except StreamError as exc:
            self._fail(str(exc))
            return
        except Exception:
            return
        for fragment in fragments:
            self._parts.append(fragment)
            self.chunk.emit(fragment)

    def _on_finished(self):
        if self._done:
            self._cleanup()
            return
        if self._reply is None:
            return
        try:
            remaining = bytes(self._reply.readAll())
            if remaining:
                self._raw += remaining
                self._buffer += remaining
        except Exception:
            pass

        status = self._reply.attribute(QNetworkRequest.HttpStatusCodeAttribute) or 0
        error = self._reply.error()
        body = self._raw.decode("utf-8", "replace")

        if error != QNetworkReply.NoError or (status and int(status) >= 400):
            self._fail(friendly_error(self._provider, int(status), body, self._model))
            self._cleanup()
            return

        for raw in self._buffer.split(b"\n"):
            self._consume(raw)
            if self._done:
                break
        if self._done:
            self._cleanup()
            return
        if not self._parts:
            # Some proxies return a normal (non-streamed) JSON body instead of SSE.
            # Try the whole body once, which also covers pretty-printed JSON.
            text = self._raw.strip()
            if text:
                candidates = [text]
                if "\n" in text:
                    candidates.append(text.split("\n")[-1].strip())
                for candidate in candidates:
                    try:
                        json.loads(candidate)
                    except ValueError:
                        continue
                    try:
                        fragments = parse_line(self._provider, candidate)
                    except StreamError as exc:
                        self._fail(str(exc))
                        self._cleanup()
                        return
                    except Exception:
                        fragments = []
                    for fragment in fragments:
                        self._parts.append(fragment)
                    if self._parts:
                        break
        if not self._parts:
            self._fail(tr("empty_response", provider=self._provider))
        else:
            self._done = True
            self._timer.stop()
            self.completed.emit("".join(self._parts))
        self._cleanup()

    def _on_timeout(self):
        if self._done:
            return
        self._fail(tr("timeout"))
        if self._reply is not None:
            self._reply.abort()
        self._cleanup()

    def _fail(self, message):
        if self._done:
            return
        self._done = True
        self._timer.stop()
        self.failed.emit(message)
        self._cleanup()

    def _cleanup(self):
        if self._reply is not None:
            try:
                self._reply.deleteLater()
            except Exception:
                pass
            self._reply = None
