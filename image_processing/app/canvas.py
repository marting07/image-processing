"""Vista de una imagen con selección en coordenadas de su matriz."""

from math import ceil, floor

from PyQt6.QtCore import QPointF, QRectF, Qt, pyqtSignal, pyqtSlot
from PyQt6.QtGui import QColor, QImage, QPainter, QPen
from PyQt6.QtWidgets import QApplication, QLabel, QWidget


class ImageCanvas(QWidget):
    pixelSelected = pyqtSignal(int, int)
    zoomChanged = pyqtSignal(float)
    viewportChanged = pyqtSignal(float, QPointF, bool)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_OpaquePaintEvent)
        self._image = QImage()
        self._zoom = 1.0
        self._fit = True
        self._center = QPointF()
        self._window_size = 0
        self._selected = None
        self._press = None
        self._dragging = False

    def set_image(self, image: QImage, reset: bool = True):
        reset = reset or self._image.isNull() or image.isNull()
        self._image = QImage(image)
        if self._image.isNull():
            self._selected = self._press = None
            self._dragging = False
            self.unsetCursor()
            self._fit = True
            self._zoom = 1.0
            self._center = QPointF()
            self.update()
            return
        self._image.setDevicePixelRatio(1.0)
        if reset:
            self._selected = None
            self.fit_image()
        elif self._selected is not None and not self._image.valid(
            floor(self._selected.x()), floor(self._selected.y())
        ):
            self._selected = None
        self.update()

    @property
    def zoom_factor(self):
        return self._zoom

    def _middle(self):
        return QPointF(self.width() / 2, self.height() / 2)

    def _origin(self):
        origin = self._middle() - self._center * self._zoom
        # Alinear la imagen y el muestreo a la misma cuadrícula física a escala 1:1.
        if self._zoom == 1.0:
            ratio = self.devicePixelRatioF()
            return QPointF(round(origin.x() * ratio) / ratio, round(origin.y() * ratio) / ratio)
        return origin

    def _image_position(self, point):
        return (point - self._origin()) / self._zoom

    def _publish_viewport(self):
        self.viewportChanged.emit(self._zoom, self._center, self._fit)
        self.update()

    def _fit_to_area(self):
        self._fit = True
        if self._image.isNull() or not self.width() or not self.height():
            return False
        w, h = self._image.width(), self._image.height()
        self._center = QPointF(w / 2, h / 2)
        self._zoom = min(self.width() / w, self.height() / h)
        return True

    @pyqtSlot(float, QPointF, bool)
    def sync_viewport(self, zoom, center, fit):
        """Adopta la vista de otro panel sin propagar el cambio."""
        if self._image.isNull() or zoom <= 0:
            return
        old_zoom = self._zoom
        if fit:
            self._fit_to_area()
        else:
            self._fit = False
            self._center = QPointF(center)
            self._zoom = zoom
        if self._zoom != old_zoom:
            self.zoomChanged.emit(self._zoom)
        self.update()

    def fit_image(self):
        if self._fit_to_area():
            self.zoomChanged.emit(self._zoom)
            self._publish_viewport()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if self._fit:
            self.fit_image()

    def _set_zoom(self, factor, anchor):
        if self._image.isNull():
            return
        self._fit = False
        point = self._image_position(anchor)
        self._zoom = max(1 / 1024, min(16384.0, factor))
        self._center = point - (anchor - self._middle()) / self._zoom
        self.zoomChanged.emit(self._zoom)
        self._publish_viewport()

    def zoom_in(self):
        self._set_zoom(self._zoom * 2, self._middle())

    def zoom_out(self):
        self._set_zoom(self._zoom / 2, self._middle())

    def actual_size(self):
        self._set_zoom(1.0, self._middle())

    def _sample_center(self, position):
        # Muestrear en el centro del píxel físico, también en pantallas HiDPI.
        ratio = self.devicePixelRatioF()
        return QPointF(
            (floor(position.x() * ratio) + 0.5) / ratio,
            (floor(position.y() * ratio) + 0.5) / ratio,
        )

    def wheelEvent(self, event):
        delta = event.angleDelta().y() or event.pixelDelta().y()
        if not delta or self._image.isNull():
            event.ignore()
            return
        scale = 1.25 if delta > 0 else 0.8
        self._set_zoom(self._zoom * scale, self._sample_center(event.position()))
        event.accept()

    def mark_source(self, position):
        """Señala un origen fraccionario sin mover el visor de destino."""
        self._selected = None if position is None else QPointF(position[0] + 0.5, position[1] + 0.5)
        self.update()

    def select_pixel(self, x: int, y: int):
        if not self._image.valid(x, y):
            return
        self._selected = QPointF(x + 0.5, y + 0.5)
        marker = self._origin() + self._selected * self._zoom
        if not (0 <= marker.x() < self.width() and 0 <= marker.y() < self.height()):
            self._center = self._selected
            self._fit = False
            self._publish_viewport()
        else:
            self.update()

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton and not self._image.isNull():
            self._press = event.position()
            self._dragging = False
            self._start_center = self._center

    def mouseMoveEvent(self, event):
        if self._press is None:
            return
        delta = event.position() - self._press
        if not self._dragging and delta.manhattanLength() < QApplication.startDragDistance():
            return
        self._dragging = True
        self._fit = False
        self.setCursor(Qt.CursorShape.ClosedHandCursor)
        self._center = self._start_center - delta / self._zoom
        self._publish_viewport()

    def mouseReleaseEvent(self, event):
        if event.button() != Qt.MouseButton.LeftButton or self._press is None:
            return
        self._press = None
        self.unsetCursor()
        if self._dragging:
            return
        point = self._image_position(self._sample_center(event.position()))
        # El rasterizador de Qt desempata hacia el índice menor al reducir.
        x, y = ceil(point.x()) - 1, ceil(point.y()) - 1
        if self._image.valid(x, y):
            self.select_pixel(x, y)
            self.pixelSelected.emit(x, y)

    def set_window_size(self, size):
        """Marca la región de entrada cuando su lado permite distinguir el centro."""
        self._window_size = size
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.fillRect(self.rect(), QColor("#10151d"))
        if self._image.isNull():
            return
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, False)
        origin = self._origin()
        target = QRectF(origin, self._image.size().toSizeF() * self._zoom)
        painter.drawImage(target, self._image)
        if self._selected is not None:
            self._draw_selection(painter, origin)

    def _draw_selection(self, painter, origin):
        marker = origin + self._selected * self._zoom
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        side = self._window_size * self._zoom
        if side >= 14:
            bounds = QRectF(0, 0, side, side)
            bounds.moveCenter(marker)
            for color, width in ((Qt.GlobalColor.black, 3), (QColor("#65e3cc"), 1.5)):
                painter.setPen(QPen(color, width))
                painter.drawRect(bounds)
        for color, width in ((Qt.GlobalColor.black, 3), (Qt.GlobalColor.white, 1)):
            painter.setPen(QPen(color, width))
            painter.drawEllipse(marker, 5.0, 5.0)


def canvas_pair(grid, column, first, second, select):
    canvases = []
    for i, name in enumerate((first, second)):
        view = ImageCanvas()
        label = name if isinstance(name, QLabel) else QLabel(name, objectName="heading")
        view.setAccessibleName(label.text())
        view.setMinimumSize(160, 135)
        view.pixelSelected.connect(select)
        grid.addWidget(label, 2 * i, column)
        grid.addWidget(view, 2 * i + 1, column)
        grid.setRowStretch(2 * i + 1, 1)
        canvases.append(view)
    a, b = canvases
    a.viewportChanged.connect(b.sync_viewport)
    b.viewportChanged.connect(a.sync_viewport)
    return a, b
