"""Lienzo para escribir dígitos con el ratón."""

import numpy as np
from PyQt6.QtCore import QPointF, Qt
from PyQt6.QtGui import QColor, QImage, QPainter, QPen
from PyQt6.QtWidgets import QDialog, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget


class Pad(QWidget):
    """Trazos blancos sobre negro. Cada trazo es una lista de puntos."""

    WIDTH, HEIGHT, PEN = 480, 220, 16

    def __init__(self):
        super().__init__()
        self.setFixedSize(self.WIDTH, self.HEIGHT)
        self.setAccessibleName("Lienzo para dibujar dígitos")
        self.setCursor(Qt.CursorShape.CrossCursor)
        self.strokes = []

    def clear(self):
        self.strokes = []
        self.update()

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.strokes.append([event.position()])
            self.update()

    def mouseMoveEvent(self, event):
        if event.buttons() & Qt.MouseButton.LeftButton and self.strokes:
            self.strokes[-1].append(event.position())
            self.update()

    def _draw(self, device):
        painter = QPainter(device)
        painter.fillRect(0, 0, self.WIDTH, self.HEIGHT, QColor("#000000"))
        painter.setPen(QPen(QColor("#ffffff"), self.PEN, Qt.PenStyle.SolidLine,
                            Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
        for points in self.strokes:
            if len(points) == 1:
                # Un clic sin arrastrar deja un punto.
                painter.drawPoint(points[0])
            else:
                painter.drawPolyline([QPointF(p) for p in points])
        painter.end()

    def paintEvent(self, event):
        self._draw(self)

    def picture(self):
        """Imagen RGB del dibujo, sin escalar por la densidad de la pantalla."""
        image = QImage(self.WIDTH, self.HEIGHT, QImage.Format.Format_Grayscale8)
        self._draw(image)
        rows = np.frombuffer(image.constBits().asstring(image.sizeInBytes()), dtype=np.uint8)
        plane = rows.reshape(self.HEIGHT, image.bytesPerLine())[:, :self.WIDTH]
        return np.repeat(plane[:, :, None], 3, axis=2)


class DrawingDialog(QDialog):
    def __init__(self, parent):
        super().__init__(parent)
        self.setWindowTitle("Dibujar dígitos")
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel("Escribe uno o varios dígitos separados, sin tocar el borde. Cada uno "
                                "debe quedar en una sola pieza.", objectName="muted", wordWrap=True))
        self.pad = Pad()
        layout.addWidget(self.pad)
        row = QHBoxLayout()
        self.erase, self.use, self.back = (QPushButton(t) for t in ("Borrar", "Reconocer", "Volver"))
        self.erase.clicked.connect(self.pad.clear)
        self.use.clicked.connect(self._use)
        self.back.clicked.connect(self.reject)
        row.addWidget(self.erase)
        row.addStretch()
        row.addWidget(self.back)
        row.addWidget(self.use)
        layout.addLayout(row)

    def _use(self):
        if self.pad.strokes:
            self.accept()
