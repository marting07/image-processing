"""Figuras reconocidas por la clase más cercana, con su matriz de confusión."""

from PyQt6.QtCore import QPointF, QRectF, Qt
from PyQt6.QtGui import QColor, QPainter, QPen
from PyQt6.QtWidgets import QLabel, QWidget

from image_processing.adapters import jobs
from image_processing.app.circle_canvas import CircleCanvas
from image_processing.app.scene_dialog import ModelSwitch, SceneDialog
from image_processing.app.signal_controls import choice, number
from image_processing.lab.segmentation import PALETTE
from image_processing.lab.shape_recognition import BASES, CELL, KINDS, SETS


NAMES = {"invariant": "Sin efecto del giro", "box": "Área y caja", "all": "Las seis medidas"}
MEASURES = ("Área", "Proporción de la caja", "Ocupación de la caja", "Relleno de la elipse",
            "Alargamiento", "Solidez")
# Las dos medidas que se dibujan de cada conjunto.
AXES = {"invariant": (3, 4), "box": (1, 2), "all": (3, 4)}
TEXT, LINE, WRONG = "#c8d3e2", "#435368", "#ff5d73"


class MeasurePlot(QWidget):
    """Muestras de entrenamiento, figuras de prueba y centros en dos medidas."""

    def __init__(self):
        super().__init__()
        self.setAccessibleName("Medidas de las figuras")
        self.names, self.dots, self.rings, self.centers, self.active = ("", ""), (), (), (), None

    def show_samples(self, names, dots, rings, centers):
        """Cada elemento es (u, v, clase). La clase None se dibuja en gris."""
        self.names, self.dots, self.rings, self.centers = names, dots, rings, centers
        self.update()

    def mark(self, active):
        self.active = active
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        area = QRectF(self.rect()).adjusted(30, 10, -10, -24)
        painter.fillRect(area, QColor("#101722"))
        points = (*self.dots, *self.rings, *self.centers)
        if not points:
            return
        limits = []
        for axis in (0, 1):
            low, high = min(p[axis] for p in points), max(p[axis] for p in points)
            pad = .06 * (high - low) or .5
            limits.append((low - pad, high + pad))

        def place(u, v):
            (a, b), (c, d) = limits
            return QPointF(area.left() + (u - a) / (b - a) * area.width(),
                           area.bottom() - (v - c) / (d - c) * area.height())

        def color(kind):
            return QColor(*PALETTE[kind]) if kind is not None else QColor("#98a5b8")

        painter.setPen(QColor(TEXT))
        base = QRectF(area.left(), area.bottom() + 2, area.width(), 20)
        for value, side in ((limits[0][0], Qt.AlignmentFlag.AlignLeft),
                            (limits[0][1], Qt.AlignmentFlag.AlignRight)):
            painter.drawText(base, side, f"{value:.2f}")
        painter.drawText(base, Qt.AlignmentFlag.AlignHCenter, self.names[0])
        painter.save()
        painter.rotate(-90)
        painter.drawText(QRectF(-area.bottom(), 4, area.height(), 20),
                         Qt.AlignmentFlag.AlignHCenter, self.names[1])
        painter.restore()
        for u, v, kind in self.dots:
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(color(kind))
            painter.drawEllipse(place(u, v), 2, 2)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        for u, v, kind in self.rings:
            painter.setPen(QPen(color(kind), 1.4))
            painter.drawEllipse(place(u, v), 5, 5)
        for u, v, kind in self.centers:
            middle = place(u, v)
            for shade, width in ((QColor("#101722"), 5), (color(kind), 2.4)):
                painter.setPen(QPen(shade, width))
                painter.drawLine(middle - QPointF(6, 0), middle + QPointF(6, 0))
                painter.drawLine(middle - QPointF(0, 6), middle + QPointF(0, 6))
        if self.active is not None:
            painter.setPen(QPen(QColor("#ffffff"), 2))
            painter.drawEllipse(place(*self.active), 9, 9)


class ConfusionView(QWidget):
    """Filas verdaderas y columnas asignadas. Los aciertos quedan en la diagonal."""

    def __init__(self):
        super().__init__()
        self.setAccessibleName("Matriz de confusión")
        self.table = ()

    def show_table(self, table):
        self.table = table
        self.update()

    def paintEvent(self, event):
        if not self.table:
            return
        painter = QPainter(self)
        titles = [name[:4] + "." for name in KINDS] + ["Sin"]
        left, top = 84, 22
        width = (self.width() - left - 4) / len(titles)
        height = (self.height() - top - 4) / len(KINDS)
        center = Qt.AlignmentFlag.AlignCenter
        for j, title in enumerate(titles):
            painter.setPen(QColor(*PALETTE[j]) if j < len(KINDS) else QColor(TEXT))
            painter.drawText(QRectF(left + j * width, 0, width, top), center, title)
        for i, row in enumerate(self.table):
            painter.setPen(QColor(*PALETTE[i]))
            painter.drawText(QRectF(0, top + i * height, left - 6, height),
                             Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignRight, KINDS[i])
            for j, count in enumerate(row):
                cell = QRectF(left + j * width, top + i * height, width - 2, height - 2)
                shade = QColor("#2f8f7f" if i == j else WRONG)
                shade.setAlphaF(count / sum(row))
                painter.fillRect(cell, QColor("#101722"))
                painter.fillRect(cell, shade)
                painter.setPen(QColor("#ffffff" if count else LINE))
                painter.drawText(cell, center, str(count))


class ShapesDialog(ModelSwitch, SceneDialog):
    title = "Reconocimiento de figuras"
    brand = "Reconocer 19A"
    known_label = "Figuras conocidas"
    preparing = "Dibujando y midiendo las figuras…"
    detecting = "Buscando la clase más cercana…"
    linked = 2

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
        self.confusion.show_table(e.table)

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
