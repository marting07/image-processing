"""Registro de traslación, afín y proyectivo con puntos de control reservados."""

from math import hypot

from PyQt6.QtWidgets import QLabel

from image_processing.adapters import jobs
from image_processing.adapters.images import to_qimage
from image_processing.app.circle_canvas import CircleCanvas
from image_processing.app.frames_dialog import FramesDialog
from image_processing.app.signal_controls import choice, number
from image_processing.operations.matrix import project
from image_processing.operations.parametric_registration import MODELS


NAMES = {"projective": "Proyectivo", "affine": "Afín", "translation": "Traslación"}
KNOWN, ESTIMATED = "#65e3cc", "#ffb057"


class ParametricDialog(FramesDialog):
    """Los tres modelos se ajustan a la vez. El modelo elegido solo cambia la vista."""

    title = "Visión II · Registro afín y proyectivo"
    brand = "Registro 17A"
    preparing = "Preparando el par…"
    detecting = "Ajustando los tres modelos…"

    def _controls(self):
        self.tx = number("Desplazamiento Δx en píxeles", -12, 12, 6, 0.5)
        self.ty = number("Desplazamiento Δy en píxeles", -12, 12, -4, 0.5)
        self.angle = number("Giro en grados", -8, 8, 3, 0.5)
        self.scale = number("Escala en porcentaje", 90, 110, 100)
        self.horizontal = number("Perspectiva horizontal en porcentaje", -20, 20, 10)
        self.vertical = number("Perspectiva vertical en porcentaje", -20, 20, 5)
        for spin in (self.scale, self.horizontal, self.vertical):
            spin.setSuffix(" %")
        self.model = choice("Modelo mostrado", tuple(NAMES.items()))
        self.levels = number("Niveles de la pirámide", 1, 4, 3)
        self.limit = number("Máximo de iteraciones por nivel", 1, 100, 30)
        spins = (self.tx, self.ty, self.angle, self.scale, self.horizontal, self.vertical)
        names = "Δx", "Δy", "Giro", "Escala", "Perspectiva x", "y"
        fields = tuple(zip([QLabel(text) for text in names], spins, strict=True))
        self.simulation = tuple(widget for pair in fields for widget in pair)
        for spin in spins:
            spin.valueChanged.connect(self.calculate)
        for spin in (self.levels, self.limit):
            spin.valueChanged.connect(self.detect)
        self.model.currentIndexChanged.connect(self._show_model)
        return (self._row((*self.input_fields, *fields)),
                self._row((("Ver modelo", self.model), ("Niveles", self.levels),
                           ("Iteraciones por nivel", self.limit))))

    def _canvas(self):
        return CircleCanvas()

    def _fill_side(self, column):
        column.addWidget(QLabel("Comparación de modelos", objectName="heading"))
        self.table = QLabel(objectName="note", wordWrap=True)
        column.addWidget(self.table)
        self.legend = QLabel("Verde · Destino conocido\nNaranja · Destino estimado",
                             objectName="muted")
        column.addWidget(self.legend)
        self.matrix_title = QLabel(objectName="heading")
        column.addWidget(self.matrix_title)
        self.matrix = QLabel(objectName="note")
        column.addWidget(self.matrix)

    def _field_job(self):
        motion = (self.tx.value(), self.ty.value(), self.angle.value(), self.scale.value() / 100,
                  self.horizontal.value() / 100, self.vertical.value() / 100)
        return jobs.parametric_field, (self.image, self.scene.currentData(), self.paths,
                                       self.noise.value(), motion)

    def _detection_job(self):
        return jobs.parametric_registration, (self.field, self.levels.value(), self.limit.value())

    @property
    def estimate(self):
        return self.data.estimates[self.model.currentData()]

    def _views(self):
        name = NAMES[self.model.currentData()]
        return (("Referencia", self.field.plane), ("Móvil", self.field.second),
                ("Diferencia inicial ×4", self.data.initial.difference),
                (f"Diferencia con el modelo · {name} ×4", self.estimate.difference))

    def _show_model(self):
        if self.data is None:
            return
        for frame, label, (title, array) in zip(self.frames, self.labels, self._views(), strict=True):
            label.setText(title)
            frame.setAccessibleName(title)
            frame.set_image(to_qimage(array), reset=False)
        self._show_result()
        self._inspect(*self.pixel)

    def _show_result(self):
        self._describe()
        d, field, known = self.data, self.field, self.field.truth is not None
        lines = []
        for name in reversed(NAMES):
            e = d.estimates[name]
            text = f"{NAMES[name]} · {len(MODELS[name])} par.   ·   RMSE {e.rmse:.2f}"
            if e.mean is not None:
                text += f"\nControl {e.mean:.3f} px   ·   Máximo {e.worst:.3f} px"
            if not e.fit.converged:
                text += "\nLlegó al máximo de iteraciones"
            lines.append(text)
        self.table.setText("\n".join(lines))
        self.legend.setVisible(known)
        name, e = self.model.currentData(), self.estimate
        text = f"{NAMES[name]}   ·   RMSE {d.initial.rmse:.2f} → {e.rmse:.2f} niveles"
        if e.mean is not None:
            text += (f"\n{len(field.controls)} puntos de control   ·   Error medio "
                     f"{d.initial.mean:.3f} → {e.mean:.3f} px")
        self.summary.setText(text)
        self.status.setText(
            "Entró el exterior negro en la móvil. Reduce el movimiento para comparar bien."
            if field.filled else
            "Los puntos de control se reservan para medir. El método solo recibe las dos imágenes."
            if known else "Sin un movimiento conocido solo se compara el brillo.")
        self.matrix_title.setText(f"Matriz · {NAMES[name]}")
        self.matrix.setText("\n".join("   ".join(f"{value:+.5g}" for value in row)
                                      for row in e.fit.matrix))
        self.frames[0].set_circles([(x, y, 3, KNOWN, 1.6) for x, y in field.controls])
        targets = [project(field.truth, x, y) for x, y in field.controls]
        found = [project(e.fit.matrix, x, y) for x, y in field.controls]
        self.frames[1].set_circles([(*p, 3, KNOWN, 1.6) for p in targets],
                                   [(*p, ESTIMATED) for p in found if p is not None])

    def _inspect(self, x, y):
        field, e = self.field, self.estimate
        self.point.setText(f"Píxel   ·   ({x}, {y})")
        p = project(e.fit.matrix, x, y)
        text = f"Destino estimado ({p[0]:.2f}, {p[1]:.2f})" if p is not None else "Sin destino"
        if field.truth is not None:
            q = project(field.truth, x, y)
            text += f"\nDestino conocido ({q[0]:.2f}, {q[1]:.2f})"
            if p is not None:
                text += f"\nError {hypot(p[0] - q[0], p[1] - q[1]):.3f} px"
        height, width = field.plane.shape
        if p is not None and 0 <= p[0] <= width - 1 and 0 <= p[1] <= height - 1:
            text += f"\nReferencia {field.plane[y, x]}   ·   Alineada {e.aligned[y, x]}"
        else:
            text += "\nEl destino sale de la móvil."
        self.readout.setText(text)
