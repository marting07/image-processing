"""Figuras desconocidas rechazadas por su distancia a las muestras."""

from PyQt6.QtWidgets import QLabel

from image_processing.adapters import jobs
from image_processing.app.circle_canvas import CircleCanvas
from image_processing.app.scene_dialog import ModelSwitch, SceneDialog
from image_processing.app.shape_plots import SHORT, WRONG, ConfusionView, ErrorCurves
from image_processing.app.signal_controls import choice, number
from image_processing.lab.segmentation import PALETTE
from image_processing.lab.shape_recognition import CELL, KINDS
from image_processing.lab.unknown_shapes import GRAY, NAMES, REJECTED


TITLES = {"neighbors": "Vecinos más cercanos", "centers": "Centro más cercano"}
LOST, TAKEN = "#ffb057", "#82aaff"


class UnknownDialog(ModelSwitch, SceneDialog):
    title = "Reconocimiento con figuras desconocidas"
    brand = "Desconocidas 19B"
    known_label = "Figuras conocidas"
    preparing = "Dibujando y midiendo las figuras…"
    detecting = "Fijando el umbral en validación…"
    linked = 2

    def _controls(self):
        self.turn = number("Giro máximo en grados", 0, 180, 45, 5)
        self.growth = number("Cambio de tamaño máximo en porcentaje", 0, 50, 30, 5)
        self.measures = choice("Medidas", (("box", "Con la caja mínima"),
                                           ("invariant", "Las tres de 19A")))
        self.count = number("Número de vecinos", 1, 9, 3)
        self.lost = number("Conocidas que se admite perder en validación", 0, 50, 5)
        self.model = choice("Método mostrado", tuple(TITLES.items()))
        for spin in (self.growth, self.lost):
            spin.setSuffix(" %")
        for spin in (self.turn, self.growth):
            spin.valueChanged.connect(self.calculate)
        for spin in (self.count, self.lost):
            spin.valueChanged.connect(self.detect)
        self.measures.currentIndexChanged.connect(self.detect)
        self.model.currentIndexChanged.connect(self._show_model)
        return (self._row((*self.input_fields, ("Giro ±", self.turn), ("Tamaño ±", self.growth))),
                self._row((("Medidas", self.measures), ("Vecinos", self.count),
                           ("Perder hasta", self.lost), ("Ver", self.model))))

    def _canvas(self):
        return CircleCanvas()

    def _fill_grid(self, grid):
        self.curves, self.confusion = ErrorCurves(), ConfusionView()
        for column, (title, widget) in enumerate((("Errores según el umbral", self.curves),
                                                  ("Clase asignada en prueba", self.confusion))):
            widget.setMinimumSize(160, 135)
            grid.addWidget(QLabel(title, objectName="heading"), 2, column)
            grid.addWidget(widget, 3, column)

    def _fill_side(self, column):
        column.addWidget(QLabel("Comparación", objectName="heading"))
        self.table = QLabel(objectName="note", wordWrap=True)
        column.addWidget(self.table)
        colors = (*PALETTE[:REJECTED], GRAY)
        names = " &nbsp; ".join(f"<span style='color:rgb{color}'>■</span>&nbsp;{name}"
                                for color, name in zip(colors, (*KINDS, "Rechazada")))
        legend = QLabel(f"{names}<br><span style='color:{LOST}'>━</span> Conocidas rechazadas<br>"
                        f"<span style='color:{TAKEN}'>━</span> Desconocidas aceptadas",
                        objectName="muted")
        legend.setWordWrap(True)
        column.addWidget(legend)

    def calculate(self):
        super().calculate()
        # El entrenamiento usa el ruido también con una imagen propia.
        for widget in (self.noise_label, self.noise):
            widget.show()

    def _field_job(self):
        return jobs.unknown_field, (self.image, self.channel.currentData(),
                                    self.scene.currentData(), self.noise.value(),
                                    self.turn.value(), self.growth.value() / 100)

    def _detection_job(self):
        return jobs.unknown_shapes, (self.field, self.measures.currentData(), self.count.value(),
                                     self.lost.value() / 100)

    def _views(self):
        return (("Conocidas arriba y desconocidas abajo" if self.known else "Entrada",
                 self.field.plane),
                (f"Clase asignada · {TITLES[self.model.currentData()]}", self.estimate.view))

    def _show_result(self):
        e, figures = self.estimate, self.field.shown.figures
        height, width = self.field.plane.shape
        total, strange = (len(self.field.sheets[p].figures) for p in ("test", "strange"))
        self.table.setText("\n".join(
            f"{title}   ·   Umbral {o.limit:.2f}\nConocidas bien nombradas {o.correct} de {total}\n"
            f"Desconocidas rechazadas {o.refused} de {strange}"
            for title, o in ((TITLES[n], self.data.estimates[n]) for n in TITLES)))
        if self.known:
            self.info.setText(f"Escena sintética   ·   {width} × {height}")
            self.summary.setText(
                f"{TITLES[self.model.currentData()]}   ·   Conocidas rechazadas: {e.lost} de {total}"
                f"   ·   Desconocidas aceptadas: {strange - e.refused} de {strange}")
            self.status.setText("Círculo rojo · Respuesta equivocada. El umbral solo usa figuras "
                                "conocidas de validación.")
            wrong = [f for f, kind in zip(figures, e.found) if kind != min(f.kind, REJECTED)]
            self.frames[1].set_circles([(f.region.x, f.region.y, CELL * .45, WRONG, 2)
                                        for f in wrong if f.region is not None])
        else:
            counts = "   ·   ".join(f"{name} {e.found.count(k)}"
                                    for k, name in enumerate((*KINDS, "Rechazadas")) if k in e.found)
            self.summary.setText(f"Figuras completas: {len(figures)}   ·   {counts}")
            self.status.setText("El umbral viene de figuras sintéticas. Se omiten las figuras que "
                                "tocan el borde.")
            self.frames[1].set_circles(())
        self.curves.show_curves(((LOST, [(t, lost) for t, lost, _ in e.rates]),
                                 (TAKEN, [(t, taken) for t, _, taken in e.rates])), e.limit)
        self.confusion.show_table(e.table, NAMES, (*SHORT, "Rech."), REJECTED)

    def _inspect(self, x, y):
        self.point.setText(f"Píxel   ·   ({x}, {y})")
        shown = self.field.shown
        if self.known:
            place = y // CELL * (self.field.plane.shape[1] // CELL) + x // CELL
        else:
            label = shown.labels[y, x]
            place = next((i for i, f in enumerate(shown.figures) if f.region.label == label), None)
        if place is None:
            self.readout.setText("Fuera de las figuras medidas")
            return
        figure, e = shown.figures[place], self.estimate
        lines = [] if figure.kind is None else [f"Verdadera · {NAMES[figure.kind]}"]
        if figure.shape is None:
            lines.append("El umbral no encontró su región")
        else:
            sign, answer = (("≤", "Aceptada") if e.distances[place] <= e.limit
                            else (">", "Rechazada"))
            lines.extend((f"La más parecida · {KINDS[e.kinds[place]]}",
                          f"Distancia {e.distances[place]:.2f} {sign} {e.limit:.2f}   ·   {answer}",
                          f"Relleno {figure.shape.fill:.3f}   ·   Caja mínima "
                          f"{figure.shape.rectangle:.3f}"))
        self.readout.setText("\n".join(lines))
