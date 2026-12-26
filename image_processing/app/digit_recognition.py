"""Dígitos manuscritos reconocidos por centros y por vecinos."""

from math import isqrt

import numpy as np
from PyQt6.QtCore import QRectF, QSignalBlocker, Qt
from PyQt6.QtGui import QColor, QPainter
from PyQt6.QtWidgets import QLabel, QPushButton, QWidget

from image_processing.adapters import jobs
from image_processing.adapters.images import to_qimage
from image_processing.app.canvas import ImageCanvas
from image_processing.app.drawing import DrawingDialog
from image_processing.app.scene_dialog import ModelSwitch, SceneDialog
from image_processing.app.shape_plots import TEXT, ConfusionView
from image_processing.app.signal_controls import choice, number
from image_processing.lab.digit_recognition import COLUMNS, GRID, KINDS, SIZES


NAMES = {"neighbors": "Vecinos más cercanos", "centers": "Centro más cercano"}
FIGURES = tuple(map(str, range(KINDS)))


class DigitCards(QWidget):
    """El dígito elegido a la izquierda y las muestras más parecidas a la derecha."""

    def __init__(self):
        super().__init__()
        self.setAccessibleName("Dígito elegido y sus referencias")
        self.cards = ()

    def show_cards(self, cards):
        """Cada tarjeta es (título, imagen)."""
        self.cards = tuple(cards)
        self.update()

    def paintEvent(self, event):
        if not self.cards:
            return
        painter = QPainter(self)
        height, gap, line = self.height(), 10, 20
        big = min(self.width() * .4, height - line)
        small = min((self.width() - big - 3 * gap) / 2, (height - 2 * line - gap) / 2)
        spots = [QRectF(0, line, big, big)]
        for i in range(4):
            spots.append(QRectF(big + gap + i % 2 * (small + gap),
                                line + i // 2 * (small + line + gap / 2), small, small))
        for spot, (title, image) in zip(spots, self.cards):
            painter.drawImage(spot, image)
            painter.setPen(QColor(TEXT))
            painter.drawText(QRectF(spot.left(), spot.top() - line, spot.width() + gap, line),
                             Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft, title)


def digit_picture(values):
    """Imagen cuadrada desde valores de 0 a 16."""
    side = isqrt(len(values))
    plane = np.zeros((side, side), dtype=np.uint8)
    for i, value in enumerate(values):
        plane[i // side, i % side] = int(value * 255 / 16 + .5)
    return to_qimage(plane)


class DigitsDialog(ModelSwitch, SceneDialog):
    title = "Reconocimiento de dígitos manuscritos"
    brand = "Dígitos 20A"
    known_label = "Dígitos de prueba"
    preparing = "Leyendo los dígitos…"
    detecting = "Comparando con las muestras…"
    linked = 2

    def _inputs(self):
        super()._inputs()
        self.drawn = None

    def _header(self):
        head = super()._header()
        self.draw = QPushButton("Dibujar…")
        self.draw.setAutoDefault(False)
        self.draw.clicked.connect(self._draw)
        head.insertWidget(head.count() - 3, self.draw)
        return head

    def _controls(self):
        self.size_box = choice("Muestras de entrenamiento", tuple((n, str(n)) for n in SIZES))
        self.size_box.setCurrentIndex(SIZES.index(1000))
        self.shift = number("Columnas que se desplaza la prueba", -2, 2, 0)
        self.model = choice("Método mostrado", tuple(NAMES.items()))
        self.size_box.currentIndexChanged.connect(self.detect)
        self.shift.valueChanged.connect(self.calculate)
        self.model.currentIndexChanged.connect(self._show_model)
        return (self._row((self.input_fields[0], ("Entrenar con", self.size_box),
                           ("Desplazar la prueba", self.shift), ("Ver", self.model))),)

    def _canvas(self):
        return ImageCanvas()

    def _fill_grid(self, grid):
        self.cards, self.confusion = DigitCards(), ConfusionView()
        self.cards_title = QLabel(objectName="heading")
        for column, (title, widget) in enumerate((
                (self.cards_title, self.cards),
                (QLabel("Confusión en prueba · Filas verdaderas", objectName="heading"),
                 self.confusion))):
            widget.setMinimumSize(160, 135)
            grid.addWidget(title, 2, column)
            grid.addWidget(widget, 3, column)

    def _fill_side(self, column):
        column.addWidget(QLabel("Aciertos", objectName="heading"))
        self.table = QLabel(objectName="note", wordWrap=True)
        column.addWidget(self.table)
        self.counts = QLabel(objectName="muted", wordWrap=True)
        column.addWidget(self.counts)

    def calculate(self):
        super().calculate()
        for widget in (self.noise_label, self.noise):
            widget.hide()
        if self.scene.currentData() == "drawing":
            for widget in (self.channel_label, self.channel):
                widget.hide()

    def _draw(self):
        self.study = DrawingDialog(self)
        self.study.accepted.connect(self._use_drawing)
        self.study.finished.connect(self._close_drawing)
        self.study.open()

    def _close_drawing(self):
        self.study.deleteLater()
        self.study = None

    def _use_drawing(self):
        self.drawn = self.study.pad.picture()
        with QSignalBlocker(self.scene):
            if self.scene.findData("drawing") < 0:
                self.scene.addItem("Dibujo", "drawing")
            self.scene.setCurrentIndex(self.scene.findData("drawing"))
        self.calculate()

    def _field_job(self):
        scene = self.scene.currentData()
        if scene == "drawing":
            return jobs.digit_field, (self.drawn, "gray", "image", self.shift.value())
        return jobs.digit_field, (self.image, self.channel.currentData(), scene, self.shift.value())

    def _detection_job(self):
        return jobs.digit_recognition, (self.field, self.size_box.currentData())

    @property
    def method(self):
        return NAMES[self.model.currentData()]

    def _views(self):
        title = f"Primeros {len(self.field.digits)} dígitos de prueba" if self.known else "Entrada"
        return ((title, self.field.plane),
                (f"Clase asignada · {self.method}", self.estimate.view))

    def _show_result(self):
        d = self.data
        self.table.setText("\n".join(
            f"{title}\nValidación {100 * o.validation:.1f} %   ·   Prueba {100 * o.test:.1f} %"
            for title, o in ((NAMES[n], d.estimates[n]) for n in NAMES)))
        self.counts.setText("Acierto en validación por número de vecinos, en %\n" + "   ".join(
            f"{count}: {100 * share:.1f}" for count, share in d.counts)
            + f"\nSe usan {d.count}" + (" vecinos" if d.count > 1 else " vecino"))
        self._show_reading()

    def _show_reading(self):
        """Resumen, aviso y matriz del método mostrado."""
        e = self.estimate
        height, width = self.field.plane.shape
        if self.known:
            total = len(self.field.test)
            wrong = total - sum(e.table[k][k] for k in range(KINDS))
            self.info.setText("Dígitos de UCI   ·   8 × 8")
            self.summary.setText(f"{self.method}   ·   Errores en prueba: {wrong} "
                                 f"de {total}")
            self.status.setText("Fondo rojo · Dígito equivocado. Las personas de la prueba no "
                                "escribieron ninguna muestra de entrenamiento.")
        else:
            if self.scene.currentData() == "drawing":
                self.info.setText(f"Dibujo   ·   {width} × {height}")
            self.summary.setText("Leído de izquierda a derecha   ·   "
                                 + "  ".join(str(k) for k in e.found))
            self.status.setText("Toda región completa recibe un dígito, aunque no lo sea. Un trazo "
                                "partido cuenta como dos.")
        self.confusion.show_table(e.table, FIGURES, FIGURES, KINDS)

    def _digit(self, x, y):
        if self.known:
            place = y // GRID * COLUMNS + x // GRID
            return place if place < len(self.field.digits) else None
        label = self.field.labels[y, x]
        return next((i for i, d in enumerate(self.field.digits) if d.region.label == label), None)

    def _start_pixel(self, size):
        if self.known:
            return 0, 0
        region = self.field.digits[0].region
        return next(x for x in range(region.left, region.right + 1)
                    if self.field.labels[region.top, x] == region.label), region.top

    def _inspect(self, x, y):
        place, e = self._digit(x, y), self.estimate
        self.point.setText(f"Píxel   ·   ({x}, {y})")
        method = self.model.currentData()
        self.cards_title.setText("Dígito elegido y muestras más cercanas" if method == "neighbors"
                                 else "Dígito elegido y centros más cercanos")
        if place is None:
            self.readout.setText("Fuera de los dígitos")
            self.cards.show_cards(())
            return
        digit, near = self.field.digits[place], e.references[place]
        cards = [(f"Asignado {e.found[place]}", digit_picture(digit.values))]
        for squared, index in near[:4]:
            values, kind = (self.field.train[index] if method == "neighbors"
                            else (self.data.centers[index], index))
            cards.append((f"{kind}   ·   {squared ** .5:.1f}", digit_picture(values)))
        self.cards.show_cards(cards)
        lines = [] if digit.kind is None else [f"Verdadero · {digit.kind}"]
        lines.append(f"Asignado · {e.found[place]}")
        kinds = [self.field.train[i][1] if method == "neighbors" else i for _, i in near]
        used = self.data.count if method == "neighbors" else 3
        lines.append(("Votos · " if method == "neighbors" else "Orden · ")
                     + ", ".join(map(str, kinds[:used])))
        self.readout.setText("\n".join(lines))
