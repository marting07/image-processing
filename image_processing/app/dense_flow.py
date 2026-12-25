"""Base de las prácticas de flujo denso. Simula el movimiento o abre dos fotogramas."""

from math import hypot

from PyQt6.QtCore import QSignalBlocker, Qt
from PyQt6.QtGui import QPixmap
from PyQt6.QtWidgets import QFileDialog, QLabel, QPushButton

import numpy as np

from image_processing.adapters.images import IMAGE_FILTER, to_qimage
from image_processing.adapters.sequence import ordered
from image_processing.app.canvas import ImageCanvas
from image_processing.app.flow_canvas import FlowCanvas
from image_processing.app.scene_dialog import SceneDialog
from image_processing.app.signal_controls import number
from image_processing.lab.flow import Motion
from image_processing.lab.horn_flow import SIDE, color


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


class DenseFlowDialog(SceneDialog):
    """El campo se inspecciona aquí y no se encadena."""

    known_label = "Escena conocida"
    largest = SIDE

    def _inputs(self):
        super()._inputs()
        self.paths = ()
        self.noise.setValue(0)

    def _header(self):
        head = super()._header()
        self.open_frames = QPushButton("Abrir dos fotogramas…")
        self.open_frames.setAutoDefault(False)
        self.open_frames.clicked.connect(self._open)
        head.insertWidget(head.count() - 3, self.open_frames)
        return head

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
        self.motion_labels = [QLabel(text) for text in ("Δx", "Δy", "Giro")]
        return tuple(zip(self.motion_labels, (self.tx, self.ty, self.angle), strict=True))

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

    def _open(self):
        paths, _ = QFileDialog.getOpenFileNames(self, "Dos fotogramas", "", IMAGE_FILTER)
        if paths:
            self.set_files(paths)

    def set_files(self, paths):
        """Los dos archivos se ordenan por nombre y se añaden como una escena más."""
        if len(paths) != 2:
            self.status.setText("Elige exactamente dos fotogramas.")
            return
        self._use_frames(ordered(paths))
        self.calculate()

    def _use_frames(self, paths):
        self.paths = paths
        with QSignalBlocker(self.scene):
            if self.scene.findData("frames") < 0:
                self.scene.addItem("Fotogramas", "frames")
            self.scene.setCurrentIndex(self.scene.findData("frames"))

    def _share(self, study):
        # La otra práctica nace sin la escena de los archivos.
        if self.scene.currentData() == "frames":
            study._use_frames(self.paths)

    def calculate(self):
        super().calculate()
        simulated = self.scene.currentData() != "frames"
        for widget in (self.channel_label, self.channel):
            widget.hide()
        for widget in (*self.motion_labels, self.tx, self.ty, self.angle):
            widget.setVisible(simulated)

    def _describe(self):
        height, width = self.field.plane.shape
        origin = {"image": self.source, "figures": "Escena sintética"}.get(self.scene.currentData(),
                                                                           "Fotogramas propios")
        self.info.setText(f"{origin}   ·   Gris   ·   {width} × {height}")

    def _draw(self):
        if self.data is None:
            return
        height, width = self.field.plane.shape
        spots = {(x, y) for y in range(STEP // 2, height, STEP) for x in range(STEP // 2, width, STEP)}
        spots.add(self.pixel)
        self.canvas.set_field(tuple(Motion(x, y, *self.data.flow[y * width + x], "ok")
                                    for x, y in sorted(spots)), scale=self.arrows.value())
