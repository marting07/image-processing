"""Base de las prácticas de flujo denso. Simula el movimiento o abre dos fotogramas."""

from math import hypot

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QPixmap
from PyQt6.QtWidgets import QLabel

import numpy as np

from image_processing.adapters.images import to_qimage
from image_processing.app.canvas import ImageCanvas
from image_processing.app.flow_canvas import FlowCanvas
from image_processing.app.frames_dialog import FramesDialog
from image_processing.app.signal_controls import number
from image_processing.lab.flow import Motion
from image_processing.lab.horn_flow import color


# Separación de las flechas en píxeles.
STEP = 12


def _wheel(radius=34):
    """Disco que relaciona cada color con su dirección y rapidez."""
    side = 2 * radius + 1
    array = np.empty((side, side, 3), dtype=np.uint8)
    for y in range(side):
        for x in range(side):
            u, v = x - radius, y - radius
            array[y, x] = color(u, v, radius) if hypot(u, v) <= radius else (22, 32, 43)
    return QPixmap.fromImage(to_qimage(array))


class DenseFlowDialog(FramesDialog):
    """El campo se inspecciona aquí y no se encadena."""

    def _motion(self, initial, limit):
        """Controles del movimiento simulado y longitud de las flechas."""
        self.tx = number("Desplazamiento Δx en píxeles", -limit, limit, initial[0], 0.25)
        self.ty = number("Desplazamiento Δy en píxeles", -limit, limit, initial[1], 0.25)
        self.angle = number("Giro en grados", -3, 3, initial[2], 0.25)
        for spin in (self.tx, self.ty, self.angle):
            spin.valueChanged.connect(self.calculate)
        # Las flechas iniciales miden unos seis píxeles de imagen.
        length = max(1, round(6 / max(1, hypot(*initial[:2]))))
        self.arrows = number("Longitud de las flechas", 1, 20, length)
        self.arrows.valueChanged.connect(self._draw)
        fields = tuple(zip([QLabel(text) for text in ("Δx", "Δy", "Giro")],
                           (self.tx, self.ty, self.angle), strict=True))
        self.simulation = tuple(widget for pair in fields for widget in pair)
        return fields

    def motion_values(self):
        return self.tx.value(), self.ty.value(), self.angle.value()

    def _canvas(self):
        # El primer panel lleva las flechas.
        if not hasattr(self, "canvas"):
            self.canvas = FlowCanvas()
            return self.canvas
        return ImageCanvas()

    def _add_wheel(self, column):
        column.addWidget(QLabel("Color según la dirección", objectName="heading"))
        self.wheel = QLabel()
        self.wheel.setPixmap(_wheel())
        self.wheel.setAccessibleName(
            "Rojo a la derecha, verde claro abajo, cian a la izquierda y violeta arriba")
        column.addWidget(self.wheel, alignment=Qt.AlignmentFlag.AlignLeft)

    def _draw(self):
        if self.data is None:
            return
        height, width = self.field.plane.shape
        spots = {(x, y) for y in range(STEP // 2, height, STEP) for x in range(STEP // 2, width, STEP)}
        spots.add(self.pixel)
        self.canvas.set_field(tuple(Motion(x, y, *self.data.flow[y * width + x], "ok")
                                    for x, y in sorted(spots)), scale=self.arrows.value())
