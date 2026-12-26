"""Figuras reconocidas por la clase más cercana, con su matriz de confusión."""

from PyQt6.QtWidgets import QLabel, QPushButton

from image_processing.adapters import jobs
from image_processing.app.circle_canvas import CircleCanvas
from image_processing.app.scene_dialog import ModelSwitch, SceneDialog
from image_processing.app.shape_plots import SHORT, WRONG, ConfusionView, MeasurePlot
from image_processing.app.signal_controls import choice, number
from image_processing.app.unknown_shapes import UnknownDialog
from image_processing.lab.segmentation import PALETTE
from image_processing.lab.shape_recognition import BASES, CELL, KINDS, SETS


NAMES = {"invariant": "Sin efecto del giro", "box": "Área y caja", "all": "Las seis medidas"}
MEASURES = ("Área", "Proporción de la caja", "Ocupación de la caja", "Relleno de la elipse",
            "Alargamiento", "Solidez", "Caja mínima")
# Las dos medidas que se dibujan de cada conjunto.
AXES = {"invariant": (3, 4), "box": (1, 2), "all": (3, 4)}


class ShapesDialog(ModelSwitch, SceneDialog):
    title = "Reconocimiento de figuras"
    brand = "Reconocer 19A"
    known_label = "Figuras conocidas"
    preparing = "Dibujando y midiendo las figuras…"
    detecting = "Buscando la clase más cercana…"
    linked = 2

    def _header(self):
        head = super()._header()
        self.unknown = QPushButton("Desconocidas 19B…")
        self.unknown.setAutoDefault(False)
        self.unknown.clicked.connect(lambda: self._open_practice(UnknownDialog))
        # Antes de los tres botones de zoom.
        head.insertWidget(head.count() - 3, self.unknown)
        return head

    def _share(self, study):
        study.turn.setValue(self.turn.value())
        study.growth.setValue(self.growth.value())

    def _controls(self):
        self.turn = number("Giro máximo en grados", 0, 180, 45, 5)
        self.growth = number("Cambio de tamaño máximo en porcentaje", 0, 50, 30, 5)
        self.bases = number("Figuras base de entrenamiento por clase", 1, BASES, BASES)
        self.spread = choice("Unidad de cada medida", (("within", "Desviación en la clase"),
                                                      ("total", "Desviación total")))
        self.model = choice("Medidas mostradas", tuple(NAMES.items()))
        self.growth.setSuffix(" %")
        for spin in (self.turn, self.growth):
            spin.valueChanged.connect(self.calculate)
        self.bases.valueChanged.connect(self.detect)
        self.spread.currentIndexChanged.connect(self.detect)
        self.model.currentIndexChanged.connect(self._show_model)
        return (self._row((*self.input_fields, ("Giro ±", self.turn), ("Tamaño ±", self.growth),
                           ("Entrenar con", self.bases))),
                self._row((("Medidas", self.model), ("Unidad", self.spread))))

    def _canvas(self):
        return CircleCanvas()

    def _fill_grid(self, grid):
        self.plot, self.confusion = MeasurePlot(), ConfusionView()
        for column, (title, widget) in enumerate((
                (QLabel("Medidas de cada figura", objectName="heading"), self.plot),
                (QLabel("Confusión en prueba · Filas verdaderas", objectName="heading"),
                 self.confusion))):
            widget.setMinimumSize(160, 135)
            grid.addWidget(title, 2, column)
            grid.addWidget(widget, 3, column)

    def _fill_side(self, column):
        column.addWidget(QLabel("Aciertos", objectName="heading"))
        self.table = QLabel(objectName="note", wordWrap=True)
        column.addWidget(self.table)
        names = " &nbsp; ".join(f"<span style='color:rgb{PALETTE[k]}'>■</span>&nbsp;{name}"
                                for k, name in enumerate(KINDS))
        legend = QLabel(f"{names}<br>Punto · Entrenamiento &nbsp; Cruz · Centro de la clase<br>"
                        "Círculo · Figura de prueba o de la entrada", objectName="muted")
        legend.setWordWrap(True)
        column.addWidget(legend)

    def calculate(self):
        super().calculate()
        # El entrenamiento usa el ruido también con una imagen propia.
        for widget in (self.noise_label, self.noise):
            widget.show()

    def _field_job(self):
        return jobs.shape_field, (self.image, self.channel.currentData(), self.scene.currentData(),
                                  self.noise.value(), self.turn.value(), self.growth.value() / 100)

    def _detection_job(self):
        return jobs.shape_recognition, (self.field, self.bases.value(),
                                        self.spread.currentData() == "within")

    def _views(self):
        return (("Figuras de prueba" if self.known else "Entrada", self.field.plane),
                (f"Clase asignada · {NAMES[self.model.currentData()]}", self.estimate.view))

    def _show_result(self):
        d, e, figures = self.data, self.estimate, self.field.shown.figures
        height, width = self.field.plane.shape
        if self.known:
            self.info.setText(f"Escena sintética   ·   {width} × {height}")
        lines = []
        for name, title in NAMES.items():
            other = d.estimates[name]
            mark = "   ·   Elegidas" if name == d.chosen else ""
            lines.append(f"{title}{mark}\nValidación {100 * other.validation:.1f} %   ·   "
                         f"Prueba {100 * other.test:.1f} %")
        self.table.setText("\n".join(lines))
        if self.known:
            wrong = [f for f, kind in zip(figures, e.found) if kind != f.kind]
            self.summary.setText(f"{NAMES[self.model.currentData()]}   ·   Errores en prueba: "
                                 f"{len(wrong)} de {len(figures)} figuras")
            self.status.setText("Círculo rojo · Figura equivocada. Las medidas se eligen con la "
                                "validación, sin mirar la prueba.")
            size = CELL * .45
            self.frames[1].set_circles(
                [(f.region.x, f.region.y, size, WRONG, 2) for f in wrong if f.region is not None])
        else:
            counts = "   ·   ".join(f"{name} {e.found.count(k)}"
                                    for k, name in enumerate(KINDS) if k in e.found)
            self.summary.setText(f"Figuras completas: {len(figures)}   ·   {counts}")
            self.status.setText("Toda figura recibe la clase más cercana, aunque no se parezca a "
                                "ninguna. Se omiten las que tocan el borde.")
            self.frames[1].set_circles(())
        self._show_plot()
        self.confusion.show_table(e.table, KINDS, (*SHORT, "Sin"), len(KINDS))

    def _show_plot(self):
        name, e = self.model.currentData(), self.estimate
        u, v = AXES[name]
        train = [(f.shape[u], f.shape[v], f.kind) for f in self.field.sheets["train"].figures
                 if f.shape is not None and f.base < self.bases.value()]
        shown = [(f.shape[u], f.shape[v], f.kind) for f in self.field.shown.figures
                 if f.shape is not None]
        places = [SETS[name].index(i) for i in (u, v)]
        centers = [tuple(e.model.means[i] + center[i] * e.model.deviations[i] for i in places) + (k,)
                   for k, center in enumerate(e.model.centers)]
        self.plot.show_samples((MEASURES[u], MEASURES[v]), train, shown, centers)

    def _figure(self, x, y):
        """Índice de la figura en el píxel. En la hoja basta con caer en su celda."""
        if self.known:
            return y // CELL * (self.field.plane.shape[1] // CELL) + x // CELL
        label = self.field.shown.labels[y, x]
        return next((i for i, f in enumerate(self.field.shown.figures)
                     if f.region.label == label), None)

    def _start_pixel(self, size):
        region = self.field.shown.figures[0].region
        if region is None:
            return super()._start_pixel(size)
        # El centroide puede caer fuera de una figura cóncava.
        y = int(region.y)
        return next(x for x in range(region.left, region.right + 1)
                    if self.field.shown.labels[y, x] == region.label), y

    def _inspect(self, x, y):
        place, e = self._figure(x, y), self.estimate
        self.point.setText(f"Píxel   ·   ({x}, {y})")
        self.plot.mark(None)
        if place is None:
            self.readout.setText("Fuera de las figuras medidas")
            return
        figure = self.field.shown.figures[place]
        if figure.shape is None:
            self.readout.setText(f"{KINDS[figure.kind]}\nEl umbral no encontró su región")
            return
        u, v = AXES[self.model.currentData()]
        self.plot.mark((figure.shape[u], figure.shape[v]))
        values = e.distances[place]
        lines = [] if figure.kind is None else [f"Verdadera · {KINDS[figure.kind]}"]
        lines.append(f"Asignada · {KINDS[e.found[place]]}")
        order = sorted(range(len(KINDS)), key=values.__getitem__)[:3]
        lines.append("Distancias · " + ", ".join(f"{KINDS[k]} {values[k]:.2f}" for k in order))
        for i in SETS[self.model.currentData()]:
            lines.append(f"{MEASURES[i]} · {figure.shape[i]:.{3 if i else 0}f}")
        self.readout.setText("\n".join(lines))
