"""Flujo óptico denso de Horn sobre una simulación o dos fotogramas propios."""

from math import hypot

from PyQt6.QtWidgets import QLabel, QPushButton

from image_processing.adapters import jobs
from image_processing.app.convergence import ConvergencePlot
from image_processing.app.dense_flow import DenseFlowDialog
from image_processing.app.multiscale_flow import MultiscaleDialog
from image_processing.app.signal_controls import choice, number
from image_processing.lab.horn_flow import TEXTURE


NAMES = {"conjugate": "Gradiente conjugado", "horn": "Iteración de Horn"}
COLORS = {"conjugate": "#65e3cc", "horn": "#ffb057"}


class HornDialog(DenseFlowDialog):
    title = "Visión II · Flujo óptico denso de Horn"
    brand = "Flujo de Horn 16A"
    preparing = "Preparando el par y sus derivadas…"
    detecting = "Resolviendo el campo…"

    def _header(self):
        head = super()._header()
        self.multiscale = QPushButton("Multiescala 16B…")
        self.multiscale.setAutoDefault(False)
        self.multiscale.clicked.connect(lambda: self._open_practice(MultiscaleDialog))
        # Antes de los tres botones de zoom.
        head.insertWidget(head.count() - 3, self.multiscale)
        return head

    def _controls(self):
        motion = self._motion((1, -0.5, 0), 4)
        self.passes = number("Suavizado previo en pasadas", 0, 20, 2)
        self.method = choice("Método", tuple(NAMES.items()))
        self.alpha = number("Peso α de la suavidad en niveles", 0.5, 200, 10, 1.0)
        self.tolerance = choice("Tolerancia", ((1e-3, "1e-3"), (1e-2, "1e-2"), (1e-4, "1e-4")))
        self.limit = number("Máximo de iteraciones", 1, 1000, 400)
        self.passes.valueChanged.connect(self.calculate)
        for spin in (self.alpha, self.limit):
            spin.valueChanged.connect(self.detect)
        for box in (self.method, self.tolerance):
            box.currentIndexChanged.connect(self.detect)
        return (self._row((*self.input_fields, *motion, ("Suavizado previo", self.passes),
                           ("Flechas ×", self.arrows))),
                self._row((("α", self.alpha), ("Método", self.method),
                           ("Tolerancia", self.tolerance), ("Máximo", self.limit))))

    def _fill_side(self, column):
        column.addWidget(QLabel("Residuo relativo", objectName="heading"))
        self.plot = ConvergencePlot(COLORS)
        self.plot.setFixedHeight(150)
        column.addWidget(self.plot)
        self._add_wheel(column)

    def _field_job(self):
        return jobs.horn_field, (
            self.image, self.scene.currentData(), self.paths, self.whole, self.noise.value(),
            self.motion_values(), self.passes.value(),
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
        self._describe()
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
