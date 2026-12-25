"""Circunferencias y centros sobre una vista enlazada."""

from PyQt6.QtCore import QPointF, QRectF
from PyQt6.QtGui import QColor, QPainter, QPen

from image_processing.app.canvas import ImageCanvas


class CircleCanvas(ImageCanvas):
    """rings contiene (x, y, radio, color, grosor) y centers, (x, y, color)."""

    rings = centers = ()

    def set_circles(self, rings, centers=()):
        self.rings, self.centers = tuple(rings), tuple(centers)
        self.update()

    def paintEvent(self, event):
        super().paintEvent(event)
        if self._image.isNull() or not (self.rings or self.centers):
            return
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        origin, zoom = self._origin(), self.zoom_factor
        painter.setClipRect(QRectF(origin, self._image.size().toSizeF() * zoom))
        for dark in (True, False):
            for x, y, radius, color, width in self.rings:
                painter.setPen(QPen(QColor("#091620" if dark else color), width + 1.6 * dark))
                painter.drawEllipse(origin + QPointF(x + .5, y + .5) * zoom,
                                    radius * zoom, radius * zoom)
            for x, y, color in self.centers:
                middle = origin + QPointF(x + .5, y + .5) * zoom
                painter.setPen(QPen(QColor("#091620" if dark else color), 3.4 if dark else 1.8))
                painter.drawLine(middle - QPointF(5, 0), middle + QPointF(5, 0))
                painter.drawLine(middle - QPointF(0, 5), middle + QPointF(0, 5))
