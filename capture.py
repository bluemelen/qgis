"""Full-screen region selection overlay for screenshots."""

from qgis.PyQt.QtCore import QPoint, QRect, Qt, pyqtSignal
from qgis.PyQt.QtGui import (
    QColor,
    QCursor,
    QFont,
    QFontMetrics,
    QPainter,
    QPen,
    QPixmap,
)
from qgis.PyQt.QtWidgets import QApplication, QWidget

from .i18n import tr

MIN_SELECTION = 6


def grab_screen(screen=None):
    """Grab the screen under the cursor (or the given screen). Returns (pixmap, geometry)."""
    if screen is None:
        screen = QApplication.screenAt(QCursor.pos()) or QApplication.primaryScreen()
    if screen is None:
        return QPixmap(), QRect()
    return screen.grabWindow(0), screen.geometry()


def crop_pixmap(source, selection, widget_size):
    """Crop a logical selection out of a possibly high-DPI screen pixmap."""
    if source is None or source.isNull() or selection is None or selection.isEmpty():
        return QPixmap()
    if widget_size.width() <= 0 or widget_size.height() <= 0:
        return QPixmap()
    sx = source.width() / float(widget_size.width())
    sy = source.height() / float(widget_size.height())
    src = QRect(
        int(round(selection.x() * sx)),
        int(round(selection.y() * sy)),
        max(1, int(round(selection.width() * sx))),
        max(1, int(round(selection.height() * sy))),
    ).intersected(source.rect())
    if src.isEmpty():
        return QPixmap()
    out = source.copy(src)
    try:
        out.setDevicePixelRatio(source.devicePixelRatio())
    except Exception:
        pass
    return out


class RegionOverlay(QWidget):
    """Frameless, always-on-top window showing a frozen screenshot and a rubber band."""

    captured = pyqtSignal(QPixmap)
    cancelled = pyqtSignal()

    def __init__(self, screen_pixmap, screen_geometry):
        super().__init__(
            None,
            Qt.Window
            | Qt.FramelessWindowHint
            | Qt.WindowStaysOnTopHint
            | Qt.NoDropShadowWindowHint,
        )
        self._pixmap = QPixmap(screen_pixmap)
        self._origin = None
        self._current = None
        self._closed = False
        self.setGeometry(screen_geometry)
        self.setCursor(Qt.CrossCursor)
        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.StrongFocus)
        self.setAttribute(Qt.WA_DeleteOnClose, True)
        self.setWindowTitle(tr("overlay_title"))

    # ------------------------------------------------------------------ events
    def showEvent(self, event):
        super().showEvent(event)
        self.raise_()
        self.activateWindow()
        self.setFocus(Qt.OtherFocusReason)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.SmoothPixmapTransform, True)
        painter.drawPixmap(self.rect(), self._pixmap)
        painter.fillRect(self.rect(), QColor(7, 17, 29, 125))

        selection = self._selection()
        if selection is not None and selection.width() > 0 and selection.height() > 0:
            source = QRect(
                int(selection.x() * self._pixmap.width() / max(1, self.width())),
                int(selection.y() * self._pixmap.height() / max(1, self.height())),
                max(1, int(selection.width() * self._pixmap.width() / max(1, self.width()))),
                max(1, int(selection.height() * self._pixmap.height() / max(1, self.height()))),
            )
            painter.drawPixmap(selection, self._pixmap, source)
            painter.setPen(QPen(QColor("#4da3ff"), 2))
            painter.setBrush(Qt.NoBrush)
            painter.drawRect(selection.adjusted(0, 0, -1, -1))
            self._draw_size_badge(painter, selection)

        self._draw_hint(painter)
        painter.end()

    def _draw_hint(self, painter):
        text = tr("overlay_hint")
        font = QFont(self.font())
        font.setPointSize(11)
        font.setBold(True)
        painter.setFont(font)
        metrics = QFontMetrics(font)
        width = metrics.horizontalAdvance(text) + 34
        rect = QRect((self.width() - width) // 2, 22, width, 42)
        painter.setPen(Qt.NoPen)
        painter.setBrush(QColor(15, 45, 74, 235))
        painter.drawRoundedRect(rect, 9, 9)
        painter.setPen(QColor("#ffffff"))
        painter.drawText(rect, Qt.AlignCenter, text)

    def _draw_size_badge(self, painter, selection):
        text = f"{int(selection.width())} × {int(selection.height())}"
        font = QFont(self.font())
        font.setPointSize(9)
        painter.setFont(font)
        metrics = QFontMetrics(font)
        width = metrics.horizontalAdvance(text) + 16
        height = metrics.height() + 8
        x = selection.right() - width
        y = selection.bottom() + 8
        if y + height > self.height():
            y = selection.bottom() - height - 8
        if x < 0:
            x = selection.left()
        rect = QRect(x, y, width, height)
        painter.setPen(Qt.NoPen)
        painter.setBrush(QColor(15, 45, 74, 235))
        painter.drawRoundedRect(rect, 5, 5)
        painter.setPen(QColor("#ffffff"))
        painter.drawText(rect, Qt.AlignCenter, text)

    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Escape:
            self.cancel()
            return
        super().keyPressEvent(event)

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self._origin = event.pos()
            self._current = event.pos()
            self.update()
        elif event.button() == Qt.RightButton:
            self.cancel()

    def mouseMoveEvent(self, event):
        if self._origin is not None:
            self._current = event.pos()
            self.update()

    def mouseReleaseEvent(self, event):
        if event.button() != Qt.LeftButton or self._origin is None:
            return
        self._current = event.pos()
        selection = self._selection()
        self._origin = None
        self._current = None
        if selection is None or selection.width() < MIN_SELECTION or selection.height() < MIN_SELECTION:
            self.cancel()
            return
        pixmap = crop_pixmap(self._pixmap, selection, self.size())
        self._closed = True
        self.hide()
        if not pixmap.isNull():
            self.captured.emit(pixmap)
        self.close()

    def cancel(self):
        if self._closed:
            return
        self._closed = True
        self.hide()
        self.cancelled.emit()
        self.close()

    def closeEvent(self, event):
        if not self._closed:
            self._closed = True
            self.cancelled.emit()
        super().closeEvent(event)

    def _selection(self):
        if self._origin is None or self._current is None:
            return None
        return QRect(self._origin, self._current).normalized().intersected(self.rect())
