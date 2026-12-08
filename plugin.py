# -*- coding: utf-8 -*-
"""Toolbar action, screen capture flow and dialog lifecycle."""

import os

from qgis.PyQt.QtCore import QTimer
from qgis.PyQt.QtGui import QIcon
from qgis.PyQt.QtWidgets import QAction, QApplication, QMessageBox

from .capture import RegionOverlay, grab_screen
from .dialog import SnapshotDialog
from .i18n import tr
from .settings import SettingsDialog

PLUGIN_DIR = os.path.dirname(__file__)
# Keep the menu title stable so QGIS can remove it again after a language switch.
MENU_NAME = "AI Copilot"


class CopyVisionPlugin:
    """Small add-on: capture a screen region and ask the AI Copilot model about it."""

    def __init__(self, iface):
        self.iface = iface
        self.action = None
        self.dialog = None
        self.overlay = None
        self._capture_pending = False
        self._hidden_dialog = None

    # ------------------------------------------------------------------ QGIS API
    def initGui(self):
        icon_path = os.path.join(PLUGIN_DIR, "icon.png")
        icon = QIcon(icon_path) if os.path.exists(icon_path) else QIcon()
        self.action = QAction(icon, tr("action_text"), self.iface.mainWindow())
        self.action.setObjectName("copyVisionAction")
        self.action.setToolTip(tr("action_tip"))
        self.action.triggered.connect(self.start_capture)
        self.iface.addToolBarIcon(self.action)
        self.iface.addPluginToMenu(MENU_NAME, self.action)

    def unload(self):
        if self.overlay is not None:
            try:
                self.overlay.cancel()
            except Exception:
                pass
            self.overlay = None
        if self.dialog is not None:
            try:
                self.dialog.close()
            except Exception:
                pass
            self.dialog = None
        if self.action is not None:
            self.iface.removePluginMenu(MENU_NAME, self.action)
            self.iface.removeToolBarIcon(self.action)
            self.action = None

    # ------------------------------------------------------------------ capture
    def start_capture(self):
        if self._capture_pending:
            return
        source = self.dialog if (self.dialog is not None and self.dialog.isVisible()) else None
        if source is not None:
            self._hidden_dialog = source
            source.hide()
        self._capture_pending = True
        # Let the toolbar button release and the dialog hide before freezing the screen.
        QTimer.singleShot(220, self._do_capture)

    def _do_capture(self):
        self._capture_pending = False
        pixmap, geometry = grab_screen()
        if pixmap.isNull() or not geometry.isValid():
            self._restore_hidden_dialog()
            self._warn(tr("capture_failed"))
            return
        overlay = RegionOverlay(pixmap, geometry)
        self.overlay = overlay
        overlay.captured.connect(self._on_captured)
        overlay.cancelled.connect(self._on_cancelled)
        overlay.destroyed.connect(self._on_overlay_destroyed)
        overlay.show()
        overlay.raise_()
        overlay.activateWindow()

    def _on_captured(self, pixmap):
        self.overlay = None
        old = self._hidden_dialog
        self._hidden_dialog = None
        if old is not None:
            old.close()
            old.deleteLater()
        if self.dialog is not None:
            try:
                self.dialog.close()
            except Exception:
                pass
        self._open_dialog(pixmap)

    def _on_cancelled(self):
        self.overlay = None
        self._restore_hidden_dialog()

    def _restore_hidden_dialog(self):
        dialog = self._hidden_dialog
        self._hidden_dialog = None
        if dialog is not None and self.dialog is dialog:
            dialog.show()
            dialog.raise_()
            dialog.activateWindow()

    def _on_overlay_destroyed(self, *_args):
        self.overlay = None

    # ------------------------------------------------------------------ dialog
    def _open_dialog(self, pixmap):
        parent = self.iface.mainWindow() if self.iface is not None else None
        dialog = SnapshotDialog(self.iface, pixmap, parent)
        dialog.settingsRequested.connect(self._open_settings)
        dialog.recaptureRequested.connect(self._on_recapture)
        dialog.finished.connect(lambda _result, d=dialog: self._on_dialog_finished(d))
        self.dialog = dialog
        self._center_on_parent(dialog)
        dialog.show()
        dialog.raise_()
        dialog.activateWindow()

    def _on_dialog_finished(self, dialog):
        if self.dialog is dialog:
            self.dialog = None
        dialog.deleteLater()

    def _on_recapture(self):
        if self.overlay is not None:
            return
        self.start_capture()

    def _center_on_parent(self, dialog):
        parent = dialog.parentWidget()
        if parent is None:
            screen = QApplication.primaryScreen()
            if screen is not None:
                area = screen.availableGeometry()
                dialog.move(
                    area.x() + (area.width() - dialog.width()) // 2,
                    area.y() + (area.height() - dialog.height()) // 2,
                )
            return
        frame = parent.frameGeometry()
        dialog.move(
            frame.x() + (frame.width() - dialog.width()) // 2,
            frame.y() + (frame.height() - dialog.height()) // 2,
        )

    def _open_settings(self):
        parent = self.iface.mainWindow() if self.iface is not None else None
        dialog = SettingsDialog(parent)
        accepted = bool(dialog.exec_())
        # Language may have changed even when the user only saved other settings.
        self.apply_language()
        if accepted and self.dialog is not None:
            self.dialog.refresh_config()

    def apply_language(self):
        """Refresh texts that live outside the dialog after a language switch."""
        if self.action is not None:
            self.action.setText(tr("action_text"))
            self.action.setToolTip(tr("action_tip"))
        if self.dialog is not None:
            self.dialog.retranslate()

    def _warn(self, message):
        parent = self.iface.mainWindow() if self.iface is not None else None
        QMessageBox.warning(parent, tr("warn_title"), message)
