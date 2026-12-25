"""Puntos sobre la imagen y nube de gradientes de una ventana."""

from math import cos, radians, sin, sqrt

from PyQt6.QtCore import QPointF
from PyQt6.QtGui import QColor, QPainter, QPen
from PyQt6.QtWidgets import QWidget

from image_processing.app.canvas import ImageCanvas


FOUND, EXTRA, MISSING = "#65e3cc", "#ffa03c", "#6fa2ff"


class PointCanvas(ImageCanvas):
    """marks contiene (x, y, color, cruz) en coordenadas de la matriz."""

    marks = ()

    def set_marks(self, marks):
        self.marks = tuple(marks)
        self.update()

    def paintEvent(self, event):
        super().paintEvent(event)
        if self._image.isNull() or not self.marks:
            return
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        origin, zoom = self._origin(), self.zoom_factor
        for dark in (True, False):
            for x, y, color, cross in self.marks:
                center = origin + QPointF(x + .5, y + .5) * zoom
                painter.setPen(QPen(QColor("#091620" if dark else color), 3.5 if dark else 1.8))
                if cross:
                    painter.drawLine(center - QPointF(5, 5), center + QPointF(5, 5))
                    painter.drawLine(center - QPointF(5, -5), center + QPointF(5, -5))
                else:
                    painter.drawEllipse(center, 6, 6)


class GradientCloud(QWidget):
    """Gradientes de la ventana y ejes de longitud √λ en la misma escala."""

    def __init__(self):
        super().__init__()
        self.setFixedHeight(190)
        self.setAccessibleName("Nube de gradientes")
        self.samples = ()
        self.axes = None
        self.reach = 1.0

    def set_window(self, samples, major, minor, angle):
        """samples contiene (gx, gy, peso relativo). angle None indica λ₁ = λ₂."""
        self.samples = tuple(samples)
        self.axes = sqrt(major), sqrt(minor), angle or 0.0
        peak = max((max(abs(gx), abs(gy)) for gx, gy, _ in self.samples), default=0.0)
        # Una escala mínima evita ampliar el redondeo de una zona constante.
        self.reach = max(1.0, peak, self.axes[0])
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.fillRect(self.rect(), QColor("#10151d"))
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        middle = QPointF(self.width() / 2, self.height() / 2)
        scale = (min(self.width(), self.height()) / 2 - 16) / self.reach
        painter.setPen(QPen(QColor("#39495c"), 1))
        painter.drawLine(QPointF(0, middle.y()), QPointF(self.width(), middle.y()))
        painter.drawLine(QPointF(middle.x(), 0), QPointF(middle.x(), self.height()))
        painter.setPen(QColor("#aebdd1"))
        painter.drawText(QPointF(self.width() - 22, middle.y() - 5), "gx")
        painter.drawText(QPointF(middle.x() + 5, self.height() - 6), "gy")
        painter.drawText(QPointF(6, 16), f"± {self.reach:.1f} niveles/px")
        if self.axes is None:
            return
        for gx, gy, weight in self.samples:
            color = QColor("#82aaff")
            color.setAlphaF(0.25 + 0.75 * weight)
            painter.setPen(QPen(color, 4))
            painter.drawPoint(middle + QPointF(gx, gy) * scale)
        major, minor, angle = self.axes
        c, s = cos(radians(angle)), sin(radians(angle))
        for length, axis, color in ((major, QPointF(c, s), "#ffb057"), (minor, QPointF(-s, c), "#65e3cc")):
            painter.setPen(QPen(QColor(color), 2.5))
            painter.drawLine(middle - axis * (length * scale), middle + axis * (length * scale))
