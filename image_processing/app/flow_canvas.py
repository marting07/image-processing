"""Campo de desplazamientos en coordenadas del primer fotograma."""

from math import hypot

from PyQt6.QtCore import QLineF, QRectF, Qt
from PyQt6.QtGui import QColor, QPainter, QPen

from image_processing.app.canvas import ImageCanvas


def _arrow(lines, x, y, dx, dy):
    length = hypot(dx, dy)
    if not length:
        lines.append(QLineF(x - 0.5, y, x + 0.5, y))
        return
    tip_x, tip_y = x + dx, y + dy
    # La punta se mide en unidades de pantalla y no rebasa el origen.
    head = min(6.0, length * 0.48)
    a, b = dx * head / length, dy * head / length
    lines.append(QLineF(x, y, tip_x, tip_y))
    lines.append(QLineF(tip_x - a - b * 0.6, tip_y - b + a * 0.6, tip_x, tip_y))
    lines.append(QLineF(tip_x - a + b * 0.6, tip_y - b - a * 0.6, tip_x, tip_y))


def _stroke(painter, lines, color, width):
    if not lines:
        return
    for tone, size in (("#091620", width + 1.6), (color, width)):
        pen = QPen(QColor(tone), size)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        painter.setPen(pen)
        painter.drawLines(lines)


class FlowCanvas(ImageCanvas):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.set_field(())

    def set_field(self, vectors, *, scale=3.0, background=True, rejected=False):
        """Cambia la representación sin alterar el fotograma ni la navegación."""
        self._vectors = vectors
        self._scale = scale
        self._background = background
        self._rejected = rejected
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.fillRect(self.rect(), QColor("#10151d"))
        if self._image.isNull():
            return
        origin = self._origin()
        zoom = self.zoom_factor
        target = QRectF(origin, self._image.size().toSizeF() * zoom)
        if self._background:
            painter.drawImage(target, self._image)
        else:
            painter.fillRect(target, QColor("#172532"))
        painter.setClipRect(target)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        # Agrupar los trazos por color y dibujar la selección al final.
        arrows, crosses, highlight = [], [], []
        selected = None
        if self._selected is not None:
            selected = (self._selected.x() - 0.5, self._selected.y() - 0.5)
        factor = self._scale * zoom
        for vector in self._vectors:
            x = origin.x() + (vector.x + 0.5) * zoom
            y = origin.y() + (vector.y + 0.5) * zoom
            if vector.status != "ok":
                if self._rejected:
                    crosses.append(QLineF(x - 2, y - 2, x + 2, y + 2))
                    crosses.append(QLineF(x + 2, y - 2, x - 2, y + 2))
                continue
            lines = highlight if selected == (vector.x, vector.y) else arrows
            _arrow(lines, x, y, vector.u * factor, vector.v * factor)

        _stroke(painter, crosses, "#ff897b", 1.2)
        _stroke(painter, arrows, "#42ffe0", 1.5)
        _stroke(painter, highlight, "#ffe05a", 2.5)
