"""Plano de imagen con el sensor, las aristas y las correspondencias."""

from math import hypot

from PyQt6.QtCore import QPointF, QRectF, Qt, pyqtSignal
from PyQt6.QtGui import QColor, QPainter, QPen
from PyQt6.QtWidgets import QWidget

_BACKGROUND = "#111922"
_OBSERVED, _PREDICTED, _RESERVED = "#65e3cc", "#ff637d", "#ffd73d"


class CameraView(QWidget):
    """Dibuja en coordenadas de píxel y ajusta la escala a todo el contenido."""

    pointSelected = pyqtSignal(int)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumSize(420, 320)
        self.setAccessibleName("Plano de imagen")
        self.setCursor(Qt.CursorShape.CrossCursor)
        self.clear()

    def clear(self):
        self.sensor = None
        self.edges = self.observed = self.predicted = self.reserved = ()
        self.principal = None
        self.selected = -1
        self.magnify = 1
        self.update()

    def show_model(self, sensor, edges, principal):
        self.clear()
        self.sensor, self.edges, self.principal = sensor, edges, principal

    def show_pairs(self, observed, predicted, reserved, *, sensor=None, principal=None):
        self.clear()
        self.observed, self.predicted, self.reserved = observed, predicted, reserved
        self.sensor, self.principal = sensor, principal

    def _bounds(self):
        points = [p for edge in self.edges for p in edge] + list(self.observed)
        if self.sensor is not None:
            columns, rows = self.sensor
            points += [(-0.5, -0.5), (columns - 0.5, rows - 0.5)]
        if not points:
            return None
        xs, ys = zip(*points)
        return min(xs), min(ys), max(xs), max(ys)

    def to_widget(self, point):
        left, top, right, bottom = self._bounds()
        width, height = max(right - left, 1), max(bottom - top, 1)
        scale = min((self.width() - 40) / width, (self.height() - 40) / height)
        return QPointF((self.width() - scale * width) / 2 + scale * (point[0] - left),
                       (self.height() - scale * height) / 2 + scale * (point[1] - top))

    def mousePressEvent(self, event):
        if event.button() != Qt.MouseButton.LeftButton or not self.observed:
            return
        position = event.position()
        distances = [hypot(q.x() - position.x(), q.y() - position.y())
                     for q in map(self.to_widget, self.observed)]
        index = min(range(len(distances)), key=distances.__getitem__)
        if distances[index] <= 12:
            self.pointSelected.emit(index)

    def select(self, index):
        self.selected = index
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.fillRect(self.rect(), QColor(_BACKGROUND))
        if self._bounds() is None:
            return
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        if self.sensor is not None:
            columns, rows = self.sensor
            painter.setPen(QPen(QColor("#526880"), 1))
            painter.drawRect(QRectF(self.to_widget((-0.5, -0.5)),
                                    self.to_widget((columns - 0.5, rows - 0.5))))
        painter.setPen(QPen(QColor(_OBSERVED), 1.6))
        for a, b in self.edges:
            painter.drawLine(self.to_widget(a), self.to_widget(b))
        for i, (seen, guess) in enumerate(zip(self.observed, self.predicted)):
            center = self.to_widget(seen)
            color = QColor(_RESERVED if self.reserved[i] else _OBSERVED)
            painter.setPen(QPen(color, 2.6 if i == self.selected else 1.4))
            radius = 8 if i == self.selected else 4.5
            painter.drawEllipse(center, radius, radius)
            # El residuo se amplía desde el punto observado para hacerlo visible.
            end = self.to_widget(tuple(o + self.magnify * (p - o) for o, p in zip(seen, guess)))
            painter.setPen(QPen(QColor(_PREDICTED), 1.3))
            painter.drawLine(center, end)
            for dx, dy in ((3, 3), (3, -3)):
                painter.drawLine(end - QPointF(dx, dy), end + QPointF(dx, dy))
        if self.principal is not None:
            center = self.to_widget(self.principal)
            painter.setPen(QPen(QColor("#c4a0ff"), 1.6))
            for delta in (QPointF(8, 0), QPointF(0, 8)):
                painter.drawLine(center - delta, center + delta)
