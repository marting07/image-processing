"""Superposición independiente de las imágenes que se pueden encadenar."""

from PyQt6.QtCore import QPointF, QRectF, Qt
from PyQt6.QtGui import QColor, QImage, QPainter, QPen, qRgba

from image_processing.app.canvas import ImageCanvas


class MapCanvas(ImageCanvas):
    def __init__(self):
        super().__init__()
        self.mask = QImage()
        self.numbers = None
        self.points = ()
        self.active = -1

    def show_mask(self, mask):
        self.mask = QImage()
        if mask is not None:
            h, w = mask.shape
            layer = QImage(mask.tobytes(), w, h, w, QImage.Format.Format_Indexed8).copy()
            layer.setColorTable([0, qRgba(255, 99, 125, 230), qRgba(255, 215, 61, 235),
                                 qRgba(73, 100, 131, 170)])
            self.mask = layer
        self.update()

    def annotate(self, points=(), active=-1, numbers=None):
        self.points, self.active, self.numbers = points, active, numbers
        self.update()

    @property
    def _show_numbers(self):
        return self.numbers is not None and self.zoom_factor >= 24

    def _draw_selection(self, painter, origin):
        # En la matriz numérica el borde de la celda reemplaza el círculo central.
        if not self._show_numbers:
            super()._draw_selection(painter, origin)

    def paintEvent(self, event):
        super().paintEvent(event)
        if self._image.isNull():
            return
        painter = QPainter(self)
        origin, zoom = self._origin(), self.zoom_factor
        rect = QRectF(origin, self._image.size().toSizeF() * zoom)
        painter.setClipRect(rect)
        if not self.mask.isNull():
            painter.drawImage(rect, self.mask)
        if self._show_numbers:
            font = painter.font()
            font.setPixelSize(min(19, int(zoom/2)))
            painter.setFont(font)
            for y, row in enumerate(self.numbers):
                for x, value in enumerate(row):
                    cell = QRectF(origin.x() + x*zoom, origin.y() + y*zoom, zoom, zoom)
                    if self._selected == QPointF(x + 0.5, y + 0.5):
                        painter.setPen(QPen(QColor("#68e4cd"), 3))
                        painter.drawRect(cell.adjusted(2, 2, -2, -2))
                    painter.setPen(QColor("#435368"))
                    painter.drawRect(cell)
                    painter.setPen(QColor("#ffffff"))
                    painter.drawText(cell, Qt.AlignmentFlag.AlignCenter, str(value))
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        for i, (x, y, reserved) in enumerate(self.points):
            center = origin + QPointF(x + 0.5, y + 0.5) * zoom
            color = "#ffd269" if reserved else "#62ecd5"
            painter.setBrush(QColor(color))
            painter.setPen(QPen(QColor("#111924"), 1.5))
            painter.drawEllipse(center, 10, 10)
            painter.drawText(QRectF(center.x()-10, center.y()-10, 20, 20),
                             Qt.AlignmentFlag.AlignCenter, str(i+1))
            if self.active == i:
                painter.setBrush(Qt.BrushStyle.NoBrush)
                painter.setPen(QPen(QColor("#ffffff"), 2))
                painter.drawEllipse(center, 13, 13)
