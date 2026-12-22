"""Cuatro vistas de la misma posición y escala en el espacio RGB."""

from PyQt6.QtCore import pyqtSignal
from PyQt6.QtGui import QImage
from PyQt6.QtWidgets import QGridLayout, QHBoxLayout, QLabel, QVBoxLayout, QWidget

from image_processing.adapters.images import channel_image, to_qimage
from image_processing.app.canvas import ImageCanvas


class Comparison(QWidget):
    pixelSelected = pyqtSignal(int, int)

    def __init__(self):
        super().__init__()
        grid = QGridLayout(self)
        grid.setContentsMargins(0, 0, 0, 0)
        grid.setSpacing(10)
        self.canvases = []
        self.values = []
        for i, (name, tint) in enumerate((
            ("R  ·  Rojo", "#ff8989"), ("G  ·  Verde", "#69e6b6"),
            ("B  ·  Azul", "#8bb6ff"), ("RGB  ·  Recomposición", "#e4ebf5"),
        )):
            tile = QVBoxLayout()
            tile.setSpacing(6)
            header = QHBoxLayout()
            label = QLabel(name)
            label.setStyleSheet(f"color:{tint};font-weight:600")
            header.addWidget(label)
            header.addStretch()
            value = QLabel(objectName="muted")
            self.values.append(value)
            header.addWidget(value)
            tile.addLayout(header)
            canvas = ImageCanvas()
            canvas.setAccessibleName(name)
            canvas.pixelSelected.connect(self.pixelSelected)
            self.canvases.append(canvas)
            tile.addWidget(canvas, 1)
            grid.addLayout(tile, *divmod(i, 2))
        for index in (0, 1):
            grid.setColumnStretch(index, 1)
            grid.setRowStretch(index, 1)

        for source in self.canvases:
            for target in self.canvases:
                if source is not target:
                    source.viewportChanged.connect(target.sync_viewport)

    @staticmethod
    def frames(rgb, color, *, channels_only=False):
        images = [channel_image(rgb[:, :, i], i, color) for i in range(3)]
        if not channels_only:
            images.append(to_qimage(rgb))
        return images

    def display(self, images, reset=True):
        for canvas, image in zip(self.canvases, images):
            canvas.set_image(image, reset=reset)

    def clear(self):
        self.display([QImage()] * 4)

    def select(self, session):
        for canvas in self.canvases:
            canvas.select_pixel(session.x, session.y)
        pixel = tuple(map(int, session.view[session.y, session.x]))
        for label, value in zip(self.values, (*pixel, pixel)):
            label.setText(str(value))
