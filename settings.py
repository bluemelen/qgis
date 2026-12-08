"""Settings dialog: prefer AI Copilot's configuration, allow a standalone override."""

from qgis.PyQt.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
)

from .config import (
    DEFAULT_BASE,
    DEFAULT_MODEL,
    LOCAL_PROVIDERS,
    PROVIDERS,
    auto_vision_enabled,
    effective_config,
    read_copilot_config,
    read_own_config,
    save_own_config,
    set_auto_vision,
)
from .i18n import LANGUAGES, language_setting, set_language, tr

_STYLE = """
QDialog { background: #f7f9fc; font-family: "Microsoft YaHei UI", "Segoe UI", sans-serif; }
QLabel#title { font-size: 15px; font-weight: 600; color: #0f2d4a; }
QLabel#hint { color: #5b6b7c; }
QLineEdit, QComboBox { padding: 5px 7px; border: 1px solid #c9d4e0; border-radius: 5px; background: white; }
QPushButton { padding: 6px 14px; border-radius: 5px; border: 1px solid #c9d4e0; background: white; }
QPushButton#primary { background: #1f6feb; color: white; border: none; }
"""


class SettingsDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr("settings_title"))
        self.setMinimumWidth(540)
        self.setStyleSheet(_STYLE)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 16, 18, 14)
        layout.setSpacing(10)

        title = QLabel(tr("settings_header"))
        title.setObjectName("title")
        layout.addWidget(title)

        hint = QLabel(tr("settings_hint"))
        hint.setObjectName("hint")
        hint.setWordWrap(True)
        layout.addWidget(hint)

        language_row = QHBoxLayout()
        language_row.setSpacing(10)
        language_label = QLabel(tr("language_label"))
        self.language = QComboBox()
        self.language.addItem(tr("language_auto"), "auto")
        self.language.addItem(tr("language_zh"), "zh")
        self.language.addItem(tr("language_en"), "en")
        language_row.addWidget(language_label)
        language_row.addWidget(self.language, 1)
        language_hint = QLabel(tr("language_hint"))
        language_hint.setObjectName("hint")
        language_row.addWidget(language_hint)
        layout.addLayout(language_row)

        self.use_copilot = QCheckBox(tr("use_copilot"))
        layout.addWidget(self.use_copilot)

        form = QFormLayout()
        form.setHorizontalSpacing(12)
        form.setVerticalSpacing(8)
        self.provider = QComboBox()
        self.provider.addItems(PROVIDERS)
        form.addRow(tr("provider_label"), self.provider)

        self.model = QLineEdit()
        self.model.setPlaceholderText(tr("model_placeholder"))
        form.addRow(tr("model_label"), self.model)

        key_row = QHBoxLayout()
        self.api_key = QLineEdit()
        self.api_key.setEchoMode(QLineEdit.Password)
        self.api_key.setPlaceholderText(tr("key_placeholder"))
        self.show_key = QPushButton(tr("show"))
        self.show_key.setCheckable(True)
        self.show_key.setFixedWidth(64)
        self.show_key.toggled.connect(self._on_show_key)
        key_row.addWidget(self.api_key, 1)
        key_row.addWidget(self.show_key)
        form.addRow("API Key", key_row)

        self.base_url = QLineEdit()
        self.base_url.setPlaceholderText(tr("base_placeholder"))
        form.addRow(tr("base_label"), self.base_url)

        layout.addLayout(form)

        self.auto_vision = QCheckBox(tr("auto_vision"))
        self.auto_vision.setToolTip(tr("auto_vision_tip"))
        layout.addWidget(self.auto_vision)

        source_row = QHBoxLayout()
        self.source = QLabel("")
        self.source.setObjectName("hint")
        source_row.addWidget(self.source, 1)
        self.read_btn = QPushButton(tr("read_from_copilot"))
        source_row.addWidget(self.read_btn)
        layout.addLayout(source_row)

        self.note = QLabel("")
        self.note.setObjectName("hint")
        self.note.setWordWrap(True)
        layout.addWidget(self.note)

        buttons = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        buttons.button(QDialogButtonBox.Save).setText(tr("save"))
        buttons.button(QDialogButtonBox.Cancel).setText(tr("cancel"))
        buttons.button(QDialogButtonBox.Save).setObjectName("primary")
        buttons.accepted.connect(self._save)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

        self.use_copilot.toggled.connect(self._on_use_copilot)
        self.provider.currentTextChanged.connect(self._on_provider)
        self.read_btn.clicked.connect(self._load_copilot)
        self._load()

    # ------------------------------------------------------------------ loading
    def _load(self):
        current = effective_config()
        use_copilot = bool(current.get("use_copilot"))
        self.use_copilot.setChecked(use_copilot)
        if use_copilot:
            cfg = read_copilot_config()
            self.source.setText(tr("source_copilot"))
        else:
            cfg = read_own_config()
            self.source.setText(tr("source_own"))
        self._fill(cfg)
        self.auto_vision.setChecked(auto_vision_enabled())
        index = self.language.findData(language_setting())
        self.language.setCurrentIndex(index if index >= 0 else 0)
        self._on_use_copilot(use_copilot)

    def _fill(self, cfg):
        provider = cfg.get("provider") or "DeepSeek"
        index = self.provider.findText(provider)
        self.provider.setCurrentIndex(index if index >= 0 else 0)
        self.model.setText(cfg.get("model") or DEFAULT_MODEL.get(provider, ""))
        self.api_key.setText(cfg.get("api_key") or "")
        self.base_url.setText(cfg.get("base_url") or "")
        self._on_provider(self.provider.currentText())

    def _load_copilot(self):
        cfg = read_copilot_config()
        if not cfg.get("api_key") and cfg.get("provider") not in LOCAL_PROVIDERS:
            self.note.setText(tr("copilot_missing_key"))
        else:
            self.note.setText(tr("copilot_loaded"))
        self.use_copilot.setChecked(True)
        self._fill(cfg)

    def _on_show_key(self, visible):
        self.api_key.setEchoMode(QLineEdit.Normal if visible else QLineEdit.Password)
        self.show_key.setText(tr("hide") if visible else tr("show"))

    def _on_use_copilot(self, checked):
        for widget in (self.provider, self.model, self.api_key, self.show_key, self.base_url):
            widget.setEnabled(not checked)
        self.read_btn.setEnabled(True)
        self.source.setText(tr("source_copilot") if checked else tr("source_own"))
        self.provider.setToolTip(tr("provider_locked_tip") if checked else "")

    def _on_provider(self, provider):
        local = provider in LOCAL_PROVIDERS
        self.api_key.setEnabled(not self.use_copilot.isChecked() and not local)
        self.show_key.setEnabled(not self.use_copilot.isChecked() and not local)
        url_editable = provider in ("OpenAI", "DeepSeek", "Ollama (Local)")
        self.base_url.setEnabled(not self.use_copilot.isChecked() and url_editable)
        if not self.model.text().strip():
            self.model.setPlaceholderText(DEFAULT_MODEL.get(provider, tr("default_model")))
        if not self.base_url.text().strip():
            placeholder = DEFAULT_BASE.get(provider, tr("default_base"))
            self.base_url.setPlaceholderText(placeholder)

    # ------------------------------------------------------------------ saving
    def _save(self):
        use_copilot = self.use_copilot.isChecked()
        provider = self.provider.currentText()
        model = self.model.text().strip()
        key = self.api_key.text().strip()
        base = self.base_url.text().strip()
        if not use_copilot:
            if provider not in LOCAL_PROVIDERS and not key:
                QMessageBox.warning(self, tr("warn_key_title"), tr("warn_key_body"))
                return
            if not model:
                QMessageBox.warning(self, tr("warn_model_title"), tr("warn_model_body"))
                return
        cfg = {
            "use_copilot": use_copilot,
            "provider": provider,
            "model": model,
            "api_key": "" if use_copilot else key,
            "base_url": "" if use_copilot else base,
        }
        save_own_config(cfg)
        set_auto_vision(self.auto_vision.isChecked())
        selected = self.language.currentData()
        if selected not in LANGUAGES:
            selected = "auto"
        set_language(selected)
        self.accept()
