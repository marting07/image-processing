"""Flujo óptico denso de Horn sobre una simulación o dos fotogramas propios."""

from math import hypot

from PyQt6.QtCore import QSignalBlocker, Qt
from PyQt6.QtGui import QPixmap
from PyQt6.QtWidgets import QFileDialog, QLabel, QPushButton

import numpy as np

from image_processing.adapters import jobs
from image_processing.adapters.images import IMAGE_FILTER, to_qimage
from image_processing.adapters.sequence import ordered
from image_processing.app.canvas import ImageCanvas
from image_processing.app.convergence import ConvergencePlot
from image_processing.app.flow_canvas import FlowCanvas
from image_processing.app.scene_dialog import SceneDialog
from image_processing.app.signal_controls import choice, number
from image_processing.lab.flow import Motion
from image_processing.lab.horn_flow import SIDE, TEXTURE, color


NAMES = {"conjugate": "Gradiente conjugado", "horn": "Iteración de Horn"}
COLORS = {"conjugate": "#65e3cc", "horn": "#ffb057"}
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


class HornDialog(SceneDialog):
    """El campo se inspecciona aquí y no se encadena."""

    title = "Visión II · Flujo óptico denso de Horn"
    brand = "Flujo de Horn 16A"
    known_label = "Escena conocida"
    preparing = "Preparando el par y sus derivadas…"
    detecting = "Resolviendo el campo…"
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

    def _controls(self):
        self.tx = number("Desplazamiento Δx en píxeles", -4, 4, 1, 0.25)
        self.ty = number("Desplazamiento Δy en píxeles", -4, 4, -0.5, 0.25)
        self.angle = number("Giro en grados", -3, 3, 0, 0.25)
        self.passes = number("Suavizado previo en pasadas", 0, 20, 2)
        self.method = choice("Método", tuple(NAMES.items()))
        self.alpha = number("Peso α de la suavidad en niveles", 0.5, 200, 10, 1.0)
        self.tolerance = choice("Tolerancia", ((1e-3, "1e-3"), (1e-2, "1e-2"), (1e-4, "1e-4")))
        self.limit = number("Máximo de iteraciones", 1, 1000, 400)
        self.arrows = number("Longitud de las flechas", 1, 20, 6)
        self.motion_labels = [QLabel(text) for text in ("Δx", "Δy", "Giro")]
        for spin in (self.tx, self.ty, self.angle, self.passes):
            spin.valueChanged.connect(self.calculate)
        for spin in (self.alpha, self.limit):
            spin.valueChanged.connect(self.detect)
        for box in (self.method, self.tolerance):
            box.currentIndexChanged.connect(self.detect)
        self.arrows.valueChanged.connect(self._draw)
        motion = zip(self.motion_labels, (self.tx, self.ty, self.angle), strict=True)
        return (self._row((*self.input_fields, *motion, ("Suavizado previo", self.passes),
                           ("Flechas ×", self.arrows))),
                self._row((("α", self.alpha), ("Método", self.method),
                           ("Tolerancia", self.tolerance), ("Máximo", self.limit))))

    def _canvas(self):
        # El primer panel lleva las flechas.
        if not hasattr(self, "canvas"):
            self.canvas = FlowCanvas()
            return self.canvas
        return ImageCanvas()

    def _fill_side(self, column):
        column.addWidget(QLabel("Residuo relativo", objectName="heading"))
        self.plot = ConvergencePlot(COLORS)
        self.plot.setFixedHeight(150)
        column.addWidget(self.plot)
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
        self.paths = ordered(paths)
        with QSignalBlocker(self.scene):
            if self.scene.findData("frames") < 0:
                self.scene.addItem("Fotogramas", "frames")
            self.scene.setCurrentIndex(self.scene.findData("frames"))
        self.calculate()

    def calculate(self):
        super().calculate()
        simulated = self.scene.currentData() != "frames"
        for widget in (self.channel_label, self.channel):
            widget.hide()
        for widget in (*self.motion_labels, self.tx, self.ty, self.angle):
            widget.setVisible(simulated)

    def _field_job(self):
        return jobs.horn_field, (
            self.image, self.scene.currentData(), self.paths, self.noise.value(),
            (self.tx.value(), self.ty.value(), self.angle.value()), self.passes.value(),
        )

    def _detection_job(self):
        return jobs.horn_flow, (self.field, self.method.currentData(), self.alpha.value(),
                                self.tolerance.currentData(), self.limit.value())

    def _views(self):
        d = self.data
        known = self.field.truth is not None
        return (("Primer fotograma y campo", self.field.plane),
                ("Campo estimado · Negro sin movimiento", d.flow_view),
                ("Campo conocido" if known else "Segundo fotograma", d.other_view),
                ("Error · Blanco desde 1 px" if known else "Cambio de brillo sin explicar ×4",
                 d.error_view))

    def _show_result(self):
        d, name = self.data, self.method.currentData()
        height, width = self.field.plane.shape
        origin = {"image": self.source, "figures": "Escena sintética"}.get(self.scene.currentData(),
                                                                           "Fotogramas propios")
        self.info.setText(f"{origin}   ·   Gris   ·   {width} × {height}")
        self.plot.set_curves({name: d.history}, self.tolerance.currentData())
        count = len(d.history) - 1
        text = f"{NAMES[name]} · {count} iteraci{'ón' if count == 1 else 'ones'}"
        if not d.converged:
            text += " sin alcanzar la tolerancia"
        text += f"   ·   Energía {d.energy.total:.4g}"
        if d.errors is not None and d.errors.total is not None:
            text += (f"\nError medio   ·   Todo el cuadro {d.errors.total:.3f} px"
                     f"   ·   Con campo nulo {d.errors.still:.3f} px")
            if d.errors.textured is not None:
                text += f"   ·   Con textura {d.errors.textured:.3f} px"
        self.summary.setText(text)
        self.status.setText("Donde no hay textura, el campo se completa desde los vecinos. "
                            "El color se satura en la rapidez máxima.")

    def _draw(self):
        if self.data is None:
            return
        height, width = self.field.plane.shape
        spots = {(x, y) for y in range(STEP // 2, height, STEP) for x in range(STEP // 2, width, STEP)}
        spots.add(self.pixel)
        self.canvas.set_field(tuple(Motion(x, y, *self.data.flow[y * width + x], "ok")
                                    for x, y in sorted(spots)), scale=self.arrows.value())

    def _inspect(self, x, y):
        self._draw()
        field, i = self.field, y * self.field.plane.shape[1] + x
        gx, gy, gt = (part[i] for part in field.derivatives[:3])
        u, v = self.data.flow[i]
        size = hypot(gx, gy)
        self.point.setText(f"Píxel   ·   ({x}, {y})")
        text = (f"Ix {gx:+.2f}   ·   Iy {gy:+.2f}   ·   It {gt:+.2f}\n"
                f"Estimado ({u:+.3f}, {v:+.3f}) px\n"
                f"Ix u + Iy v + It = {gx * u + gy * v + gt:+.3f}")
        if size >= TEXTURE:
            text += f"\nMovimiento normal al borde {-gt / size:+.3f} px"
        else:
            text += "\nPoca textura. Dominan los vecinos."
        if field.truth is not None:
            a, b = field.truth[i]
            text += f"\nConocido ({a:+.3f}, {b:+.3f}) px\nError {hypot(u - a, v - b):.3f} px"
            if not field.visible[i]:
                text += "\nSale del cuadro y no se mide."
        self.readout.setText(text)
