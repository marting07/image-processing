"""Rectas por transformada de Hough, enlazadas con su celda del acumulador."""

from math import cos, hypot, radians, sin

from PyQt6.QtCore import QSignalBlocker
from PyQt6.QtWidgets import QLabel, QListWidget

from image_processing.adapters import jobs
from image_processing.app.corner_canvas import EXTRA, FOUND, MISSING
from image_processing.app.line_canvas import AccumulatorView, LineCanvas
from image_processing.app.scene_dialog import SceneDialog
from image_processing.app.signal_controls import choice, number


SELECTED = "#ffe05a"


class LinesDialog(SceneDialog):
    """La salida es una lista de segmentos y no se encadena como imagen."""

    title = "Visión II · Rectas con la transformada de Hough"
    brand = "Rectas 14C"
    known_label = "Lados conocidos"
    preparing = "Votando desde los bordes…"
    detecting = "Buscando rectas en el acumulador…"
    linked = 3
    current = None

    def _controls(self):
        self.sigma = number("σ de la derivada en píxeles", 0.6, 2.5, 1.0, 0.1)
        self.high = number("Umbral alto en niveles por píxel", 1, 200, 12)
        self.ratio = number("Umbral bajo en porcentaje del alto", 5, 100, 40, 5)
        self.ratio.setSuffix(" %")
        self.voting = choice("Ángulos votados", ((True, "Gradiente ± 10°"), (False, "Todos los ángulos")))
        self.theta_step = choice("Paso angular", ((1.0, "1°"), (0.5, "0,5°"), (2.0, "2°"), (5.0, "5°")))
        self.rho_step = choice("Paso de distancia", ((1.0, "1 px"), (2.0, "2 px"), (4.0, "4 px")))
        self.method = choice("Duplicados", (("peel", "Retirar votos"), ("window", "Ventana")))
        self.minimum = number("Mínimo de votos", 2, 1000, 15)
        self.separation = number("Separación en distancia en píxeles", 0, 50, 8)
        self.gap = number("Hueco máximo en píxeles", 2, 100, 4)
        self.length = number("Longitud mínima en píxeles", 6, 500, 15)
        for box in (self.voting, self.theta_step, self.rho_step):
            box.currentIndexChanged.connect(self.calculate)
        for spin in (self.sigma, self.high, self.ratio):
            spin.valueChanged.connect(self.calculate)
        self.method.currentIndexChanged.connect(self.detect)
        for spin in (self.minimum, self.separation, self.gap, self.length):
            spin.valueChanged.connect(self.detect)
        return (
            self._row((*self.input_fields, ("σ", self.sigma), ("Umbral alto", self.high),
                       ("Bajo / alto", self.ratio), ("Votar", self.voting),
                       ("Δθ", self.theta_step), ("Δρ", self.rho_step))),
            self._row((("Duplicados", self.method), ("Separación ρ", self.separation),
                       ("Votos mín.", self.minimum), ("Hueco", self.gap),
                       ("Longitud mín.", self.length))),
        )

    def _canvas(self):
        return LineCanvas()

    def _fill_grid(self, grid):
        self.accumulator = AccumulatorView()
        self.accumulator.cellSelected.connect(self._select_cell)
        grid.addWidget(QLabel("Acumulador · ρ y θ", objectName="heading"), 2, 1)
        grid.addWidget(self.accumulator, 3, 1)

    def _fill_side(self, column):
        column.addWidget(QLabel("Rectas por votos", objectName="heading"))
        self.table = QListWidget()
        self.table.setAccessibleName("Rectas por votos")
        self.table.setFixedHeight(210)
        self.table.setStyleSheet("background:#10151d; border:1px solid #39495c; border-radius:6px;")
        self.table.currentRowChanged.connect(self._select_line)
        column.addWidget(self.table)
        column.addWidget(QLabel("Amarillo · Recta elegida       Azul · Votos del píxel", objectName="muted"))

    def _sync_controls(self):
        self.separation.setEnabled(self.method.currentData() == "window")

    def _field_job(self):
        return jobs.line_field, (
            self.image, self.channel.currentData(), self.scene.currentData(), self.noise.value(),
            self.sigma.value(), self.high.value(), self.ratio.value() / 100,
            self.theta_step.currentData(), self.rho_step.currentData(), self.voting.currentData(),
        )

    def _detection_job(self):
        return jobs.line_points, (
            self.field, self.method.currentData(), self.minimum.value(), self.separation.value(),
            self.gap.value(), self.length.value(),
        )

    def _views(self):
        return (("Entrada y segmentos", self.field.plane), ("Bordes que votan", self.field.mask),
                ("Comparación con los lados" if self.known else "Rectas completas", self.field.mask // 4))

    def _show_result(self):
        d, a = self.data, self.field.accumulator
        self.accumulator.set_votes(self.field.accumulator_view, (a.center + .5) * a.rho_step, d.lines)
        counts = [0] * len(d.lines)
        for index, _ in d.segments:
            counts[index] += 1
        with QSignalBlocker(self.table):
            self.table.clear()
            self.table.addItems([
                f"{i + 1} · ρ {line.rho:g} · θ {line.theta:g}° · {line.votes} votos · {n} seg."
                for i, (line, n) in enumerate(zip(d.lines, counts, strict=True))])
        text = (f"{len(self.field.points)} bordes   ·   {self.field.total} votos   ·   "
                f"{len(d.lines)} rectas   ·   {len(d.segments)} segmentos")
        status = "Pulsa un segmento, una fila o una celda del acumulador para enlazarlos."
        if d.match is not None:
            m = d.match
            errors = "" if m.turn is None else (f"   ·   Error medio {m.turn:.2f}° y "
                                                f"{m.offset:.2f} px")
            text += (f"\n{len(m.found)} de {len(self.field.sides)} lados   ·   {len(m.extra)} sobrantes"
                     f"   ·   {len(m.missing)} faltantes{errors}")
            status += "\nComparación   ·   Verde · Acierto       Naranja · Sobra       Azul · Falta"
        if len(d.lines) == 100:
            status += "\nSe muestran las 100 rectas más votadas. Sube el mínimo de votos."
        self.summary.setText(text)
        self.status.setText(status)
        self.current = None
        self._draw()

    def _draw(self):
        d = self.data
        plain = []
        chosen = []
        for index, s in d.segments:
            ends = (s.x1, s.y1, s.x2, s.y2)
            if index == self.current:
                chosen.append((*ends, SELECTED, 3))
            else:
                plain.append((*ends, FOUND, 2))
        self.frames[0].set_strokes(plain + chosen)
        self.frames[1].set_strokes(chosen)
        if d.match is not None:
            extra = set(d.match.extra)
            strokes = [(s.x1, s.y1, s.x2, s.y2, EXTRA if i in extra else FOUND, 2)
                       for i, (_, s) in enumerate(d.segments)]
            strokes.extend((*self.field.sides[j], MISSING, 2) for j in d.match.missing)
        else:
            strokes = [(*self._across(line), SELECTED if i == self.current else FOUND,
                        2.5 if i == self.current else 1) for i, line in enumerate(d.lines)]
        self.frames[2].set_strokes(strokes)

    def _across(self, line):
        """Extremos de la recta fuera del lienzo. El recorte lo hace la vista."""
        c, s = cos(radians(line.theta)), sin(radians(line.theta))
        reach = hypot(*self.field.plane.shape)
        x, y = line.rho * c, line.rho * s
        return x - reach * s, y + reach * c, x + reach * s, y - reach * c

    def _start_pixel(self, size):
        if self.data.segments:
            s = self.data.segments[0][1]
            return round((s.x1 + s.x2) / 2), round((s.y1 + s.y2) / 2)
        return super()._start_pixel(size)

    def _inspect(self, x, y):
        """Elige el segmento más próximo al píxel, hasta 6 px de distancia."""
        nearest, index = 6.0, None
        for i, s in self.data.segments:
            t = ((x - s.x1) * (s.x2 - s.x1) + (y - s.y1) * (s.y2 - s.y1)) / s.length**2
            t = min(1.0, max(0.0, t))
            distance = hypot(x - s.x1 - t * (s.x2 - s.x1), y - s.y1 - t * (s.y2 - s.y1))
            if distance < nearest:
                nearest, index = distance, i
        self._highlight(index)

    def _select_line(self, row):
        if self.data is not None and row >= 0:
            self._highlight(row)

    def _select_cell(self, rho, theta):
        """Elige la recta dibujada más cerca del punto pulsado."""
        if self.data is None or not self.data.lines:
            return
        point = self.accumulator.place(rho, theta)

        def separation(i):
            line = self.data.lines[i]
            offset = self.accumulator.place(line.rho, line.theta) - point
            return hypot(offset.x(), offset.y())

        self._highlight(min(range(len(self.data.lines)), key=separation))

    def _highlight(self, index):
        self.current = index
        with QSignalBlocker(self.table):
            self.table.setCurrentRow(-1 if index is None else index)
        self.accumulator.set_selection(index, self.pixel)
        self._draw()
        x, y = self.pixel
        if index is None:
            self.point.setText(f"Sin segmento   ·   ({x}, {y})")
            self.readout.setText("La curva azul reúne las rectas que pasan por el píxel."
                                 if self.data.lines else "Ninguna celda alcanza el mínimo de votos.")
            return
        line = self.data.lines[index]
        self.point.setText(f"Recta {index + 1} de {len(self.data.lines)}")
        text = (f"Celda ρ {line.rho:g} · θ {line.theta:g}° · {line.votes} votos\n"
                f"x cos θ + y sin θ − ρ = "
                f"{x * cos(radians(line.theta)) + y * sin(radians(line.theta)) - line.rho:.2f} "
                f"en ({x}, {y})")
        found = [s for i, s in self.data.segments if i == index]
        for s in found[:3]:
            text += (f"\nAjuste ρ {s.rho:.2f} · θ {s.theta:.2f}°\n"
                     f"({s.x1:.1f}, {s.y1:.1f}) a ({s.x2:.1f}, {s.y2:.1f}) · {s.pixels} bordes")
        if len(found) > 3:
            text += f"\ny {len(found) - 3} segmentos más"
        self.readout.setText(text if found else text + "\nNo reúne ningún segmento suficiente.")
