"""Región inclusiva de la entrada y lecturas de la imagen integral."""

from PyQt6.QtCore import QPointF, QRectF, Qt
from PyQt6.QtGui import QColor, QPainter, QPen, qGray

from image_processing.app.canvas import ImageCanvas


_ADD = QColor("#65e3cc")
_SUBTRACT = QColor("#ff986e")


class IntegralCanvas(ImageCanvas):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._region = None
        self._prefix = False
        self._numbers = None
        self._contribution = None

    def set_region(self, rect, *, prefix=False, numbers=None):
        """Los índices y el plano numérico excluyen la fila y columna de ceros."""
        self._region = rect
        self._prefix = prefix
        self._numbers = numbers
        self.update()

    def show_contribution(self, point=None, *, add=True):
        """Tiñe desde el origen hasta el prefijo elegido sin cambiar las muestras."""
        self._contribution = None if point is None else (point, add)
        self.update()

    @property
    def _show_numbers(self):
        return (self._numbers is not None and self.zoom_factor >= 24
                and self._numbers.shape == (self._image.height(), self._image.width()))

    def _draw_selection(self, painter, origin):
        if not self._show_numbers:
            super()._draw_selection(painter, origin)
        elif self._region is None:
            side = self.zoom_factor
            cell = QRectF(0, 0, side, side)
            cell.moveCenter(origin + self._selected * side)
            self._outline(painter, cell, _ADD)

    @staticmethod
    def _outline(painter, bounds, color):
        for ink, width in ((Qt.GlobalColor.black, 4), (color, 2)):
            painter.setPen(QPen(ink, width))
            painter.drawRect(bounds)

    def _draw_numbers(self, painter, origin, side):
        font = painter.font()
        font.setPixelSize(min(19, int(side / 2)))
        painter.setFont(font)
        metrics = painter.fontMetrics()
        for y, row in enumerate(self._numbers):
            for x, value in enumerate(row):
                cell = QRectF(origin.x() + x * side, origin.y() + y * side, side, side)
                painter.setPen(QColor("#566473"))
                painter.drawRect(cell)
                gray = qGray(self._image.pixel(x, y))
                painter.setPen(Qt.GlobalColor.black if gray >= 118 else Qt.GlobalColor.white)
                text = str(value)
                # Ajustar también los prefijos de cuatro cifras en celdas de 24 px.
                scale = min(1.0, (side - 6) / max(1, metrics.horizontalAdvance(text)))
                painter.save()
                painter.translate(cell.center())
                painter.scale(scale, scale)
                area = QRectF(-side, -side, 2 * side, 2 * side)
                painter.drawText(area, Qt.AlignmentFlag.AlignCenter, text)
                painter.restore()

    def paintEvent(self, event):
        super().paintEvent(event)
        if self._image.isNull():
            return
        painter = QPainter(self)
        origin, side = self._origin(), self.zoom_factor
        if self._contribution is not None:
            (x, y), add = self._contribution
            if self._image.valid(x, y):
                tint = QColor(_ADD if add else _SUBTRACT)
                tint.setAlpha(90)
                end = origin + QPointF(x + 1, y + 1) * side
                painter.fillRect(QRectF(origin, end), tint)
        if self._show_numbers:
            self._draw_numbers(painter, origin, side)
        if self._region is None:
            return
        x0, y0, x1, y1 = self._region
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        if not self._prefix:
            start = origin + QPointF(x0, y0) * side
            end = origin + QPointF(x1 + 1, y1 + 1) * side
            self._outline(painter, QRectF(start, end), _ADD)
            return
        font = painter.font()
        font.setPixelSize(12)
        font.setBold(True)
        painter.setFont(font)
        for x, y, label, color in (
            (x1, y1, "A", _ADD), (x1, y0 - 1, "B", _SUBTRACT),
            (x0 - 1, y1, "C", _SUBTRACT), (x0 - 1, y0 - 1, "D", _ADD),
        ):
            if not self._image.valid(x, y):
                continue
            cell = QRectF(origin.x() + x * side, origin.y() + y * side, side, side)
            if side < 12:
                painter.setPen(QPen(Qt.GlobalColor.black, 1.5))
                painter.setBrush(color)
                painter.drawEllipse(cell.center(), 4, 4)
                continue
            self._outline(painter, cell.adjusted(2, 2, -2, -2), color)
            if side >= (54 if self._show_numbers else 32):
                badge = QRectF(cell.left() + 3, cell.top() + 3, 16, 16)
                painter.fillRect(badge, color)
                painter.setPen(Qt.GlobalColor.black)
                painter.drawText(badge, Qt.AlignmentFlag.AlignCenter, label)
