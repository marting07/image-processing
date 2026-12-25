"""Circunferencias por transformada de Hough, enlazadas con el acumulador de su radio."""

from math import hypot

from PyQt6.QtCore import QSignalBlocker
from PyQt6.QtWidgets import QHBoxLayout, QLabel, QListWidget

from image_processing.adapters import jobs
from image_processing.adapters.images import to_qimage
from image_processing.app.circle_canvas import CircleCanvas
from image_processing.app.corner_canvas import EXTRA, FOUND, MISSING
from image_processing.app.scene_dialog import SceneDialog
from image_processing.app.signal_controls import choice, number
from image_processing.lab.circles import slice_view
from image_processing.operations.hough_circles import MAX_RADII


SELECTED, VOTES = "#ffe05a", "#82aaff"


class CirclesDialog(SceneDialog):
    """La salida es una lista de circunferencias y no se encadena como imagen."""

    title = "Visión II · Círculos con la transformada de Hough"
    brand = "Círculos 14D"
    known_label = "Círculos conocidos"
    preparing = "Votando por centros y radios…"
    detecting = "Buscando centros en el acumulador…"
    current = None

    def _controls(self):
        self.sigma = number("σ de la derivada en píxeles", 0.6, 2.5, 1.0, 0.1)
        self.high = number("Umbral alto en niveles por píxel", 1, 200, 12)
        self.ratio = number("Umbral bajo en porcentaje del alto", 5, 100, 40, 5)
        self.ratio.setSuffix(" %")
        self.voting = choice("Centros votados", ((True, "Gradiente ± 10°"), (False, "Todo el círculo")))
        self.mode = choice("Radio", (("range", "Variable"), ("fixed", "Fijo")))
        self.first = number("Radio menor en píxeles", 5, 150, 10)
        self.last = number("Radio mayor en píxeles", 10, 73, 40)
        self.minimum = number("Apoyo mínimo en porcentaje de 2πr", 5, 100, 40, 5)
        self.arc = number("Arco mínimo en porcentaje", 0, 100, 40, 5)
        self.minimum.setSuffix(" %")
        self.arc.setSuffix(" %")
        self.separation = number("Separación en píxeles", 0, 100, 6)
        self.voting.currentIndexChanged.connect(self.calculate)
        self.mode.currentIndexChanged.connect(self.calculate)
        for spin in (self.sigma, self.high, self.ratio, self.first, self.last):
            spin.valueChanged.connect(self.calculate)
        for spin in (self.minimum, self.arc, self.separation):
            spin.valueChanged.connect(self.detect)
        return (
            self._row((*self.input_fields, ("σ", self.sigma), ("Umbral alto", self.high),
                       ("Bajo / alto", self.ratio), ("Votar", self.voting))),
            self._row((("Radio", self.mode), ("de", self.first), ("a", self.last),
                       ("Apoyo mín.", self.minimum), ("Arco mín.", self.arc),
                       ("Separación", self.separation))),
        )

    def _canvas(self):
        return CircleCanvas()

    def _fill_side(self, column):
        column.addWidget(QLabel("Circunferencias por apoyo", objectName="heading"))
        self.table = QListWidget()
        self.table.setAccessibleName("Circunferencias por apoyo")
        self.table.setFixedHeight(190)
        self.table.setStyleSheet("background:#10151d; border:1px solid #39495c; border-radius:6px;")
        self.table.currentRowChanged.connect(self._select_circle)
        column.addWidget(self.table)
        self.level = number("Radio del acumulador en píxeles", 10, 40, 10)
        self.level.valueChanged.connect(self._show_level)
        row = QHBoxLayout()
        row.addWidget(QLabel("Radio del acumulador"))
        row.addWidget(self.level)
        row.addStretch()
        column.addLayout(row)
        column.addWidget(QLabel("Amarillo · Elegida       Azul · Votos del píxel", objectName="muted"))

    def _sync_controls(self):
        """El radio mayor no baja del menor ni excede el intervalo admitido."""
        with QSignalBlocker(self.last):
            self.last.setRange(self.first.value(), self.first.value() + MAX_RADII - 1)
        self.last.setEnabled(self.mode.currentData() == "range")

    def _field_job(self):
        first = self.first.value()
        last = first if self.mode.currentData() == "fixed" else self.last.value()
        return jobs.circle_field, (
            self.image, self.channel.currentData(), self.scene.currentData(), self.noise.value(),
            self.sigma.value(), self.high.value(), self.ratio.value() / 100, first, last,
            self.voting.currentData(),
        )

    def _detection_job(self):
        return jobs.circle_points, (
            self.field, self.minimum.value() / 100, self.arc.value() / 100, self.separation.value(),
        )

    def _views(self):
        a = self.field.accumulator
        radius = self.data.circles[0][0].radius if self.data.circles else a.first
        with QSignalBlocker(self.level):
            self.level.setRange(a.first, a.first + a.votes.shape[0] - 1)
            self.level.setValue(radius)
        return (("Entrada y circunferencias", self.field.plane), ("Bordes que votan", self.field.mask),
                ("Comparación con las conocidas" if self.known else "Circunferencias sobre los bordes",
                 self.field.mask // 4),
                (self._level_title(), slice_view(a, radius)))

    def _level_title(self):
        return f"Acumulador · Centros con r = {self.level.value()} px"

    def _show_level(self):
        """Cambia el radio visto sin repetir la votación."""
        if self.data is None:
            return
        self.labels[3].setText(self._level_title())
        self.frames[3].setAccessibleName(self._level_title())
        self.frames[3].set_image(to_qimage(slice_view(self.field.accumulator, self.level.value())),
                                 reset=False)
        self._draw()

    def _show_result(self):
        d = self.data
        with QSignalBlocker(self.table):
            self.table.clear()
            self.table.addItems([
                f"{i + 1} · ({p.a}, {p.b}) · r {p.radius} · {p.votes} votos · {100 * p.support:.0f} %"
                for i, (p, _) in enumerate(d.circles)])
        text = (f"{len(self.field.points)} bordes   ·   {self.field.total} votos   ·   "
                f"{len(d.circles)} circunferencia{'' if len(d.circles) == 1 else 's'}")
        status = "Pulsa un contorno, un centro o una fila para enlazarlos."
        if d.match is not None:
            m = d.match
            errors = "" if m.center is None else (f"   ·   Error medio {m.center:.2f} px en el centro y "
                                                  f"{m.radius:.2f} px en el radio")
            text += (f"\n{len(m.found)} de {len(self.field.expected)} conocidas   ·   "
                     f"{len(m.extra)} sobrantes   ·   {len(m.missing)} faltantes{errors}")
            status += "\nComparación   ·   Verde · Acierto       Naranja · Sobra       Azul · Falta"
        self.summary.setText(text)
        self.status.setText(status)
        self.current = None

    def _draw(self):
        d = self.data
        rings = [(c.a, c.b, c.radius, FOUND, 2) for _, c in d.circles]
        chosen = []
        if self.current is not None:
            c = d.circles[self.current][1]
            rings.pop(self.current)
            chosen.append((c.a, c.b, c.radius, SELECTED, 3))
        self.frames[0].set_circles(rings + chosen)
        self.frames[1].set_circles(chosen, [(r[0], r[1], SELECTED) for r in chosen])
        if d.match is not None:
            extra = set(d.match.extra)
            rings = [(c.a, c.b, c.radius, EXTRA if i in extra else FOUND, 2)
                     for i, (_, c) in enumerate(d.circles)]
            rings.extend((*self.field.expected[j], MISSING, 2) for j in d.match.missing)
        self.frames[2].set_circles(rings if d.match is not None else rings + chosen)
        level = self.level.value()
        centers = [(p.a, p.b, SELECTED if i == self.current else FOUND)
                   for i, (p, _) in enumerate(d.circles) if p.radius == level]
        self.frames[3].set_circles([(*self.pixel, level, VOTES, 1.3)], centers)

    def _start_pixel(self, size):
        if self.data.circles:
            c = self.data.circles[0][1]
            return min(size[0] - 1, round(c.a + c.radius)), min(size[1] - 1, max(0, round(c.b)))
        return super()._start_pixel(size)

    def _inspect(self, x, y):
        """Elige la circunferencia cuyo contorno o centro queda a 6 px o menos."""
        nearest, index = (6, 0), None
        for i, (_, c) in enumerate(self.data.circles):
            distance = hypot(x - c.a, y - c.b)
            # Con centros comunes decide el radio que se está viendo.
            key = round(min(distance, abs(distance - c.radius))), abs(c.radius - self.level.value())
            if key[0] <= 6 and (index is None or key < nearest):
                nearest, index = key, i
        self._highlight(index)

    def _select_circle(self, row):
        if self.data is not None and row >= 0:
            self._highlight(row)

    def _highlight(self, index):
        self.current = index
        with QSignalBlocker(self.table):
            self.table.setCurrentRow(-1 if index is None else index)
        x, y = self.pixel
        if index is None:
            self._draw()
            self.point.setText(f"Sin circunferencia   ·   ({x}, {y})")
            self.readout.setText("El círculo azul reúne los centros a la distancia elegida del píxel."
                                 if self.data.circles else "Ninguna celda alcanza el apoyo mínimo.")
            return
        p, c = self.data.circles[index]
        if self.level.value() == p.radius:
            self._draw()
        else:
            self.level.setValue(p.radius)
        self.point.setText(f"Circunferencia {index + 1} de {len(self.data.circles)}")
        self.readout.setText(
            f"Celda ({p.a}, {p.b}) · r {p.radius} · {p.votes} votos\n"
            f"Apoyo {p.votes} / 2πr = {100 * p.support:.0f} %\n"
            f"Ajuste ({c.a:.2f}, {c.b:.2f}) · r {c.radius:.2f}\n"
            f"{c.pixels} bordes · arco cubierto {100 * c.arc:.0f} %\n"
            f"Distancia de ({x}, {y}) al centro {hypot(x - c.a, y - c.b):.2f} px")
