"""Registro no paramétrico con la rejilla deformada y el cambio local de área."""

from math import hypot

from PyQt6.QtCore import QPointF, QRectF
from PyQt6.QtGui import QColor, QPainter, QPen
from PyQt6.QtWidgets import QLabel

from image_processing.adapters import jobs
from image_processing.app.canvas import ImageCanvas
from image_processing.app.frames_dialog import ModelsDialog
from image_processing.app.signal_controls import choice, number


NAMES = {"demons": "Demonios", "horn": "Horn multiescala", "affine": "Afín"}
KNOWN, ESTIMATED = "#65e3cc", "#ffb057"
# Separación de las líneas de la rejilla y de sus vértices en píxeles.
STEP, SEGMENT = 16, 4


class GridCanvas(ImageCanvas):
    """grids contiene (líneas, color) y cada línea, una lista de puntos (x, y)."""

    grids = marks = ()

    def set_grids(self, grids, marks=()):
        """marks contiene (x, y, color) para los puntos de control."""
        self.grids, self.marks = tuple(grids), tuple(marks)
        self.update()

    def paintEvent(self, event):
        super().paintEvent(event)
        if self._image.isNull() or not self.grids:
            return
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        origin, zoom = self._origin(), self.zoom_factor
        painter.setClipRect(QRectF(origin, self._image.size().toSizeF() * zoom))

        def place(x, y):
            return origin + QPointF(x + .5, y + .5) * zoom

        for lines, color in self.grids:
            painter.setPen(QPen(QColor(color), 1.2))
            for line in lines:
                painter.drawPolyline([place(*point) for point in line])
        for x, y, color in self.marks:
            painter.setPen(QPen(QColor(color), 1.8))
            painter.drawEllipse(place(x, y), 3, 3)


def grid_lines(shape, flow=None):
    """Rejilla regular de la referencia o su imagen p + w(p) en la móvil."""
    height, width = shape
    half = height * width

    def move(x, y):
        i = y * width + x
        return (x, y) if flow is None else (x + flow[i], y + flow[half + i])

    def steps(length):
        return [*range(0, length - 1, SEGMENT), length - 1]

    return ([[move(x, y) for x in steps(width)] for y in range(STEP // 2, height, STEP)]
            + [[move(x, y) for y in steps(height)] for x in range(STEP // 2, width, STEP)])


class DeformableDialog(ModelsDialog):
    title = "Visión II · Registro no paramétrico"
    brand = "No paramétrico 17B"
    preparing = "Deformando la imagen…"
    detecting = "Ajustando los tres modelos…"

    @property
    def known(self):
        return self.scene.currentData() in ("figures", "texture")

    def _inputs(self):
        super()._inputs()
        self.scene.addItem("Textura conocida", "texture")

    def _controls(self):
        self.amplitude = number("Amplitud de la deformación en píxeles", 0, 12, 6, 0.5)
        self.cycles = number("Ondas por lado", 1, 4, 2)
        self.model = choice("Modelo mostrado", tuple(NAMES.items()))
        self.levels = number("Niveles de la pirámide", 1, 4, 3)
        self.limit = number("Máximo de iteraciones por nivel", 1, 200, 60)
        self.passes = number("Suavizado del campo en pasadas", 0, 10, 4)
        self.alpha = number("Peso α de Horn en niveles", 0.5, 200, 10, 1.0)
        fields = ((QLabel("Amplitud"), self.amplitude), (QLabel("Ondas"), self.cycles))
        self.simulation = tuple(widget for pair in fields for widget in pair)
        for spin in (self.amplitude, self.cycles):
            spin.valueChanged.connect(self.calculate)
        for spin in (self.levels, self.limit, self.passes, self.alpha):
            spin.valueChanged.connect(self.detect)
        self.model.currentIndexChanged.connect(self._show_model)
        return (self._row((*self.input_fields, *fields, ("Ver modelo", self.model))),
                self._row((("Niveles", self.levels), ("Demonios · Iteraciones", self.limit),
                           ("Suavizado", self.passes), ("Horn · α", self.alpha))))

    def _canvas(self):
        return GridCanvas()

    def _fill_side(self, column):
        column.addWidget(QLabel("Comparación de modelos", objectName="heading"))
        self.table = QLabel(objectName="note", wordWrap=True)
        column.addWidget(self.table)
        self.legend = QLabel(objectName="muted", wordWrap=True)
        column.addWidget(self.legend)

    def _field_job(self):
        return jobs.deformable_field, (self.image, self.scene.currentData(), self.paths, self.whole,
                                       self.noise.value(), self.amplitude.value(),
                                       self.cycles.value())

    def _detection_job(self):
        return jobs.deformable_registration, (self.field, self.levels.value(), self.limit.value(),
                                              self.passes.value(), self.alpha.value())

    def _views(self):
        name, e = NAMES[self.model.currentData()], self.estimate
        return (("Referencia", self.field.plane), (f"Móvil y rejilla · {name}", self.field.second),
                ("Diferencia tras alinear ×4", e.difference),
                ("Cambio de área · Rojo si se pliega", e.area_view))

    def _show_result(self):
        self._describe()
        d, field, known = self.data, self.field, self.field.truth is not None
        lines = []
        for name, title in NAMES.items():
            e = d.estimates[name]
            text = f"{title}   ·   RMSE {e.rmse:.2f}"
            if e.mean is not None:
                text += f"\nControl {e.mean:.3f} px   ·   Máximo {e.worst:.3f} px"
            if e.folded:
                text += f"\nSe pliega en {e.folded} píxeles"
            lines.append(text)
        self.table.setText("\n".join(lines))
        self.legend.setText(("Verde · Rejilla y puntos conocidos\nNaranja · Rejilla estimada\n"
                             if known else "Naranja · Rejilla estimada\n")
                            + "Área · Azul si se reduce, naranja si crece")
        e = self.estimate
        text = (f"{NAMES[self.model.currentData()]}   ·   {e.iterations} iteraciones   ·   "
                f"RMSE {d.initial:.2f} → {e.rmse:.2f} niveles")
        if e.mean is not None:
            text += (f"\n{len(field.controls)} puntos de control   ·   Error medio "
                     f"{d.still:.3f} → {e.mean:.3f} px")
        self.summary.setText(text)
        self.status.setText("Un RMSE pequeño no asegura la correspondencia. En las zonas lisas "
                            "muchos campos dejan el mismo brillo.")
        shape = field.plane.shape
        half, width = shape[0] * shape[1], shape[1]
        self.frames[0].set_grids([(grid_lines(shape), "#6f8299")],
                                 [(x, y, KNOWN) for x, y in field.controls])
        grids = [(grid_lines(shape, e.flow), ESTIMATED)]
        marks = []
        if known:
            grids.insert(0, (grid_lines(shape, field.truth), KNOWN))
            marks = [(x + field.truth[i], y + field.truth[half + i], KNOWN)
                     for x, y, i in ((x, y, y * width + x) for x, y in field.controls)]
        self.frames[1].set_grids(grids, marks)

    def _inspect(self, x, y):
        field, e = self.field, self.estimate
        width = field.plane.shape[1]
        i, half = y * width + x, len(e.flow) // 2
        u, v = e.flow[i], e.flow[half + i]
        self.point.setText(f"Píxel   ·   ({x}, {y})")
        text = f"Estimado ({u:+.3f}, {v:+.3f}) px"
        if field.truth is not None:
            a, b = field.truth[i], field.truth[half + i]
            text += f"\nConocido ({a:+.3f}, {b:+.3f}) px\nError {hypot(u - a, v - b):.3f} px"
        text += (f"\nReferencia {field.plane[y, x]}\nCambio de área {e.determinant[i]:.3f}"
                 f"\nMenor cambio de área {e.smallest:.3f}")
        self.readout.setText(text)
