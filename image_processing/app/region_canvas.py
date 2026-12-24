"""Lienzo con la caja y el centroide de una región, compartido por 13A y 13B."""

from PyQt6.QtCore import QPointF, QRectF
from PyQt6.QtGui import QColor, QPainter, QPen

from image_processing.app.canvas import ImageCanvas


class RegionCanvas(ImageCanvas):
    region = None

    def paintEvent(self, event):
        super().paintEvent(event)
        if self.region is None:
            return
        r, zoom = self.region, self.zoom_factor
        box = QRectF(self._origin() + QPointF(r.left, r.top) * zoom,
                     self._origin() + QPointF(r.right + 1, r.bottom + 1) * zoom)
        center = self._origin() + QPointF(r.x + .5, r.y + .5) * zoom
        painter = QPainter(self)
        for color, width in (("#111922", 3), ("#ffffff", 1.5)):
            painter.setPen(QPen(QColor(color), width))
            painter.drawRect(box)
            painter.drawLine(center - QPointF(6, 0), center + QPointF(6, 0))
            painter.drawLine(center - QPointF(0, 6), center + QPointF(0, 6))


def linked_grid(grid, labels, frames):
    """Coloca cuatro vistas en dos columnas con zoom y desplazamiento comunes."""
    for i, (label, frame) in enumerate(zip(labels, frames, strict=True)):
        frame.setMinimumSize(160, 135)
        frame.setAccessibleName(label.text())
        grid.addWidget(label, 2 * (i // 2), i % 2)
        grid.addWidget(frame, 2 * (i // 2) + 1, i % 2)
        for other in frames:
            if other is not frame:
                frame.viewportChanged.connect(other.sync_viewport)
    for i in (0, 1):
        grid.setColumnStretch(i, 1)
        grid.setRowStretch(2 * i + 1, 1)
