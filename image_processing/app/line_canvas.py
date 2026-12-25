"""Segmentos sobre la imagen y acumulador de distancia y ángulo."""

from math import cos, radians, sin

from PyQt6.QtCore import QLineF, QPointF, QRectF, Qt, pyqtSignal
from PyQt6.QtGui import QColor, QPainter, QPen
from PyQt6.QtWidgets import QWidget

from image_processing.adapters.images import to_qimage
from image_processing.app.canvas import ImageCanvas


class LineCanvas(ImageCanvas):
    """strokes contiene (x1, y1, x2, y2, color, grosor) en coordenadas de la matriz."""

    strokes = ()

    def set_strokes(self, strokes):
        self.strokes = tuple(strokes)
        self.update()

    def paintEvent(self, event):
        super().paintEvent(event)
        if self._image.isNull() or not self.strokes:
            return
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        origin, zoom = self._origin(), self.zoom_factor
        painter.setClipRect(QRectF(origin, self._image.size().toSizeF() * zoom))
        for x1, y1, x2, y2, color, width in self.strokes:
            line = QLineF(origin + QPointF(x1 + .5, y1 + .5) * zoom,
                          origin + QPointF(x2 + .5, y2 + .5) * zoom)
            for tone, size in (("#091620", width + 1.6), (color, width)):
                painter.setPen(QPen(QColor(tone), size))
                painter.drawLine(line)


class AccumulatorView(QWidget):
    """θ crece hacia la derecha y ρ hacia abajo. Cada recta es un círculo."""

    cellSelected = pyqtSignal(float, float)
    MARGIN = 26

    def __init__(self):
        super().__init__()
        self.setMinimumSize(160, 135)
        self.setAccessibleName("Acumulador de votos")
        self.image = None
        self.lines, self.current, self.pixel = (), None, None
        self.limit = 1.0

    def set_votes(self, view, limit, lines):
        """limit es la mayor distancia representada."""
        self.image, self.limit, self.lines = to_qimage(view), limit, tuple(lines)
        self.current = self.pixel = None
        self.update()

    def set_selection(self, current, pixel):
        self.current, self.pixel = current, pixel
        self.update()

    def _plot(self):
        return QRectF(self.rect()).adjusted(self.MARGIN + 14, 8, -8, -self.MARGIN)

    def place(self, rho, theta):
        plot = self._plot()
        return QPointF(plot.left() + theta * plot.width() / 180,
                       plot.center().y() + rho * plot.height() / (2 * self.limit))

    def mousePressEvent(self, event):
        plot, point = self._plot(), event.position()
        if self.image is None or event.button() != Qt.MouseButton.LeftButton or not plot.contains(point):
            return
        self.cellSelected.emit((point.y() - plot.center().y()) * 2 * self.limit / plot.height(),
                               (point.x() - plot.left()) * 180 / plot.width())

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.fillRect(self.rect(), QColor("#10151d"))
        if self.image is None:
            return
        plot = self._plot()
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        painter.drawImage(plot, self.image)
        painter.setPen(QColor("#aebdd1"))
        for theta in (0, 45, 90, 135, 180):
            shift = 0 if theta == 0 else (-24 if theta == 180 else -10)
            painter.drawText(QPointF(self.place(0, theta).x() + shift, self.height() - 9), f"{theta}°")
        for rho in (-self.limit, 0, self.limit):
            y = min(plot.bottom(), max(plot.top() + 10, self.place(rho, 0).y() + 4))
            painter.drawText(QRectF(0, y - 12, plot.left() - 4, 16),
                             Qt.AlignmentFlag.AlignRight, f"{rho:.0f}")
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setClipRect(plot)
        if self.pixel is not None:
            x, y = self.pixel
            painter.setPen(QPen(QColor("#82aaff"), 1.3))
            painter.drawPolyline([self.place(x * cos(radians(t)) + y * sin(radians(t)), t)
                                  for t in range(181)])
        painter.setClipping(False)
        for i, line in enumerate(self.lines):
            selected = i == self.current
            painter.setPen(QPen(QColor("#ffe05a" if selected else "#65e3cc"), 2.5 if selected else 1.5))
            size = 7 if selected else 5
            painter.drawEllipse(self.place(line.rho, line.theta), size, size)
