"""Screenshot question dialog: preview, instruction box, Send and streaming answer."""

import base64

from qgis.PyQt.QtCore import QBuffer, QByteArray, QIODevice, Qt, QTimer, pyqtSignal
from qgis.PyQt.QtGui import QColor, QFont, QImage, QKeySequence, QPainter, QPixmap
from qgis.PyQt.QtWidgets import (
    QDialog,
    QApplication,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPlainTextEdit,
    QPushButton,
    QShortcut,
    QSizeGrip,
    QSplitter,
    QTextBrowser,
    QVBoxLayout,
    QWidget,
)

from .config import config_ready, effective_config, vision_model
from .i18n import tr
from .vision import VisionClient

_STYLE = """
QDialog { background: #edf1f6; font-family: "Microsoft YaHei UI", "Segoe UI", sans-serif; }
QFrame#header { background: #0f2d4a; border: none; }
QLabel#title { color: white; font-size: 15px; font-weight: 600; }
QLabel#chip { color: #cfe0f5; background: rgba(255,255,255,0.10); border-radius: 10px; padding: 3px 9px; }
QLabel#chipWarn { color: #ffe2b8; background: rgba(255,160,60,0.18); border-radius: 10px; padding: 3px 9px; }
QPushButton#headerBtn { color: #e8f1fb; background: transparent; border: 1px solid rgba(255,255,255,0.28);
                        border-radius: 5px; padding: 5px 10px; }
QPushButton#headerBtn:hover { background: rgba(255,255,255,0.12); }
QFrame#card { background: white; border: 1px solid #d7e0ea; border-radius: 8px; }
QLabel#section { color: #5b6b7c; font-size: 12px; font-weight: 600; }
QTextBrowser#answer { background: white; border: none; color: #1c2b3a; }
QPlainTextEdit#instruction { background: white; border: 1px solid #c9d4e0; border-radius: 7px;
                             padding: 7px; color: #1c2b3a; }
QPushButton#send { background: #1f6feb; color: white; border: none; border-radius: 6px;
                   padding: 8px 20px; font-weight: 600; }
QPushButton#send:disabled { background: #a9c1e2; }
QPushButton#stop { background: white; color: #b3261e; border: 1px solid #e2b8b4; border-radius: 6px;
                   padding: 8px 14px; }
QLabel#status { color: #6b7c8f; }
QLabel#hint { color: #8a99aa; }
QSizeGrip { background: transparent; }
"""


def _png_bytes(pixmap):
    """Encode a QPixmap to PNG, downscaling very large screenshots."""
    image = pixmap.toImage()
    if image.isNull():
        return b""
    work = QPixmap.fromImage(image)
    longest = max(work.width(), work.height())
    if longest > 1800:
        work = work.scaled(1800, 1800, Qt.KeepAspectRatio, Qt.SmoothTransformation)
    for _ in range(4):
        data = QByteArray()
        buffer = QBuffer(data)
        buffer.open(QIODevice.WriteOnly)
        work.save(buffer, "PNG")
        buffer.close()
        if data.size() <= 3 * 1024 * 1024 or longest <= 600:
            return bytes(data)
        work = work.scaled(
            int(work.width() * 0.8), int(work.height() * 0.8), Qt.KeepAspectRatio, Qt.SmoothTransformation
        )
    return bytes(data)


class ImagePreview(QFrame):
    """Screenshot preview scaled to the available width/height (never distorted)."""

    def __init__(self, pixmap, parent=None):
        super().__init__(parent)
        self._pixmap = QPixmap(pixmap)
        self.setMinimumHeight(150)
        self.setObjectName("preview")

    def set_pixmap(self, pixmap):
        self._pixmap = QPixmap(pixmap)
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.fillRect(self.rect(), QColor("#243447"))
        if self._pixmap.isNull():
            painter.end()
            return
        area = self.rect().adjusted(8, 8, -8, -8)
        scaled = self._pixmap.scaled(area.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation)
        x = area.x() + (area.width() - scaled.width()) // 2
        y = area.y() + (area.height() - scaled.height()) // 2
        painter.setRenderHint(QPainter.SmoothPixmapTransform, True)
        painter.drawPixmap(x, y, scaled)
        painter.setPen(QColor(255, 255, 255, 35))
        painter.drawRect(x - 1, y - 1, scaled.width() + 1, scaled.height() + 1)
        painter.end()


class AnswerView(QTextBrowser):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("answer")
        self.setOpenExternalLinks(True)
        self.setReadOnly(True)
        self.document().setDefaultStyleSheet(
            "body { font-family: 'Microsoft YaHei UI', 'Segoe UI', sans-serif; } "
            "h1,h2,h3 { color:#0f2d4a; } code { background:#eef3f9; } "
            "pre { background:#0f1720; color:#e6edf3; padding:8px; } "
            "table { border-collapse: collapse; } td,th { border:1px solid #d7e0ea; padding:3px 6px; }"
        )
        font = QFont("Microsoft YaHei UI", 10)
        self.setFont(font)

    def show_markdown(self, markdown):
        bar = self.verticalScrollBar()
        at_bottom = bar.value() >= bar.maximum() - 30
        self.setMarkdown(markdown)
        if at_bottom:
            bar.setValue(bar.maximum())


class SnapshotDialog(QDialog):
    settingsRequested = pyqtSignal()
    recaptureRequested = pyqtSignal()

    def __init__(self, iface, pixmap, parent=None):
        super().__init__(parent)
        self.iface = iface
        self._pixmap = QPixmap(pixmap)
        self._png = _png_bytes(self._pixmap)
        self._client = None
        self._busy = False
        self._turns = []          # successful conversation: [{"role","text"}]
        self._parts = []          # displayed transcript: [(kind, text)]
        self._render_timer = QTimer(self)
        self._render_timer.setSingleShot(True)
        self._render_timer.setInterval(80)
        self._render_timer.timeout.connect(self._render)

        self.setWindowTitle(tr("dialog_title"))
        self.setStyleSheet(_STYLE)
        self.setMinimumSize(680, 560)
        width, height = 960, 820
        screen = QApplication.primaryScreen()
        if screen is not None:
            area = screen.availableGeometry()
            width = min(width, max(680, int(area.width() * 0.90)))
            height = min(height, max(560, int(area.height() * 0.90)))
        self.resize(width, height)
        self.setSizeGripEnabled(True)
        self._build_ui()
        self.refresh_config()
        self.input.setFocus()

    # ------------------------------------------------------------------ UI
    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        header = QFrame()
        header.setObjectName("header")
        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(16, 10, 12, 10)
        header_layout.setSpacing(10)
        self.title_label = QLabel(tr("header_title"))
        self.title_label.setObjectName("title")
        header_layout.addWidget(self.title_label)
        self.chip = QLabel("")
        self.chip.setObjectName("chip")
        header_layout.addWidget(self.chip)
        header_layout.addStretch(1)
        self.recapture_btn = QPushButton(tr("recapture"))
        self.recapture_btn.setObjectName("headerBtn")
        self.recapture_btn.clicked.connect(self.recaptureRequested.emit)
        self.settings_btn = QPushButton(tr("settings"))
        self.settings_btn.setObjectName("headerBtn")
        self.settings_btn.clicked.connect(self.settingsRequested.emit)
        self.close_btn = QPushButton(tr("close"))
        self.close_btn.setObjectName("headerBtn")
        self.close_btn.clicked.connect(self.close)
        header_layout.addWidget(self.recapture_btn)
        header_layout.addWidget(self.settings_btn)
        header_layout.addWidget(self.close_btn)
        layout.addWidget(header)

        self.splitter = QSplitter(Qt.Vertical)
        self.splitter.setChildrenCollapsible(False)

        preview_card = QFrame()
        preview_card.setObjectName("card")
        preview_layout = QVBoxLayout(preview_card)
        preview_layout.setContentsMargins(10, 8, 10, 10)
        preview_layout.setSpacing(6)
        self.preview_title = QLabel(tr("section_shot"))
        self.preview_title.setObjectName("section")
        preview_layout.addWidget(self.preview_title)
        self.preview = ImagePreview(self._pixmap)
        preview_layout.addWidget(self.preview, 1)
        self.splitter.addWidget(preview_card)

        answer_card = QFrame()
        answer_card.setObjectName("card")
        answer_layout = QVBoxLayout(answer_card)
        answer_layout.setContentsMargins(12, 8, 12, 10)
        answer_layout.setSpacing(6)
        self.answer_title = QLabel(tr("section_answer"))
        self.answer_title.setObjectName("section")
        answer_layout.addWidget(self.answer_title)
        self.answer = AnswerView()
        answer_layout.addWidget(self.answer, 1)
        self.splitter.addWidget(answer_card)
        self.splitter.setSizes([360, 310])
        layout.addWidget(self.splitter, 1)

        composer = QFrame()
        composer_layout = QVBoxLayout(composer)
        composer_layout.setContentsMargins(12, 10, 12, 8)
        composer_layout.setSpacing(7)
        self.input = QPlainTextEdit()
        self.input.setObjectName("instruction")
        self.input.setPlaceholderText(tr("placeholder"))
        self.input.setFixedHeight(86)
        self.input.document().setDocumentMargin(8)
        composer_layout.addWidget(self.input)

        row = QHBoxLayout()
        row.setSpacing(8)
        self.status = QLabel(tr("ready"))
        self.status.setObjectName("status")
        row.addWidget(self.status)
        row.addStretch(1)
        self.hint_label = QLabel(tr("hint_send"))
        self.hint_label.setObjectName("hint")
        row.addWidget(self.hint_label)
        self.stop_btn = QPushButton(tr("stop"))
        self.stop_btn.setObjectName("stop")
        self.stop_btn.clicked.connect(self.stop)
        self.stop_btn.setVisible(False)
        row.addWidget(self.stop_btn)
        self.send_btn = QPushButton(tr("send"))
        self.send_btn.setObjectName("send")
        self.send_btn.clicked.connect(self.send)
        row.addWidget(self.send_btn)
        composer_layout.addLayout(row)
        layout.addWidget(composer)

        for sequence in ("Ctrl+Return", "Ctrl+Enter"):
            shortcut = QShortcut(QKeySequence(sequence), self.input)
            shortcut.activated.connect(self.send)

    # ------------------------------------------------------------------ config
    def refresh_config(self):
        self._cfg = effective_config()
        provider = self._cfg.get("provider") or tr("not_configured_chip")
        model, auto = vision_model(provider, self._cfg.get("model", ""))
        ok, _message = config_ready(self._cfg)
        text = f"{provider} · {model}" if model else provider
        if auto:
            text += tr("vision_suffix")
        self.chip.setText(text)
        self.chip.setObjectName("chip" if ok else "chipWarn")
        self.chip.style().unpolish(self.chip)
        self.chip.style().polish(self.chip)
        if not ok:
            self.status.setText(tr("not_configured_status"))
        elif not self._busy:
            self.status.setText(tr("ready"))
        return ok

    def retranslate(self):
        """Apply a language change to the already-open dialog without losing state."""
        self.setWindowTitle(tr("dialog_title"))
        self.title_label.setText(tr("header_title"))
        self.recapture_btn.setText(tr("recapture"))
        self.settings_btn.setText(tr("settings"))
        self.close_btn.setText(tr("close"))
        self.preview_title.setText(tr("section_shot"))
        self.answer_title.setText(tr("section_answer"))
        self.input.setPlaceholderText(tr("placeholder"))
        self.hint_label.setText(tr("hint_send"))
        self.send_btn.setText(tr("send"))
        self.stop_btn.setText(tr("stop"))
        if self._busy:
            self.status.setText(tr("requesting"))
        self.refresh_config()
        self._render()

    # ------------------------------------------------------------------ sending
    def send(self):
        if self._busy:
            return
        prompt = self.input.toPlainText().strip()
        if not prompt:
            self.input.setFocus()
            self.status.setText(tr("need_question"))
            return
        if not self.refresh_config():
            self._append_error(tr("no_config_error"))
            return
        if not self._png:
            self._append_error(tr("png_error"))
            return

        self._parts.append(("user", prompt))
        pending = list(self._turns) + [{"role": "user", "text": prompt}]
        self._pending_turns = pending
        self._pending_prompt = prompt
        self.input.clear()
        self._set_busy(True, tr("requesting"))

        self._client = self._make_client()
        self._client.chunk.connect(self._on_chunk)
        self._client.failed.connect(self._on_failed)
        self._client.completed.connect(self._on_completed)
        self._client.start(self._cfg, self._png, pending, self.iface)

    def _make_client(self):
        return VisionClient(self)

    def stop(self):
        if self._client is not None:
            self._client.cancel()
        self._set_busy(False, tr("stopped"))

    def _on_chunk(self, text):
        if not text:
            return
        if self._parts and self._parts[-1][0] == "assistant":
            self._parts[-1] = ("assistant", self._parts[-1][1] + text)
        else:
            self._parts.append(("assistant", text))
        if not self._render_timer.isActive():
            self._render_timer.start()
        self.status.setText(tr("receiving"))

    def _on_failed(self, message):
        self._append_error(message)
        self._set_busy(False, tr("failed"))
        self._client = None

    def _on_completed(self, full_text):
        if not any(kind == "assistant" for kind, _text in self._parts):
            self._parts.append(("assistant", full_text))
        self._turns = self._pending_turns
        if full_text.strip():
            self._turns.append({"role": "assistant", "text": full_text})
        self._set_busy(False, tr("done_chars", n=len(full_text)))
        self._render()
        self._client = None

    def _append_error(self, message):
        self._parts.append(("error", message))
        self._render()

    def _set_busy(self, busy, status):
        self._busy = busy
        self.send_btn.setEnabled(not busy)
        self.input.setEnabled(not busy)
        self.stop_btn.setVisible(busy)
        self.status.setText(status)
        if not busy:
            self.input.setFocus()

    # ------------------------------------------------------------------ rendering
    def _render(self):
        blocks = []
        for kind, text in self._parts:
            if kind == "user":
                blocks.append(f"{tr('you_label')} {text}")
            elif kind == "assistant":
                blocks.append(f"{tr('ai_label')}\n\n{text}")
            else:
                blocks.append(f"> ⚠️ {text}")
        self.answer.show_markdown("\n\n---\n\n".join(blocks))

    # ------------------------------------------------------------------ lifecycle
    def closeEvent(self, event):
        if self._client is not None:
            self._client.cancel()
            self._client = None
        super().closeEvent(event)

    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Escape:
            self.close()
            return
        super().keyPressEvent(event)
