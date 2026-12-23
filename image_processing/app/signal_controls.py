"""Fuentes y parámetros del laboratorio de señales."""

from math import pi

from PyQt6.QtCore import QPointF, QSignalBlocker, pyqtSignal
from PyQt6.QtGui import QColor, QPainter, QPen
from PyQt6.QtWidgets import (
    QComboBox, QDoubleSpinBox, QFormLayout, QHBoxLayout, QLabel, QPushButton,
    QSpinBox, QVBoxLayout, QWidget,
)

from image_processing.adapters.images import to_qimage
from image_processing.app.canvas import ImageCanvas
from image_processing.lab.signal_study import probe, transform, wave
from image_processing.operations.profile import profile


def choice(name, items):
    box = QComboBox()
    box.setAccessibleName(name)
    for key, text in items:
        box.addItem(text, key)
    return box


def number(name, low, high, initial, step=1):
    control = QSpinBox() if isinstance(step, int) else QDoubleSpinBox()
    control.setAccessibleName(name)
    control.setRange(low, high)
    control.setSingleStep(step)
    control.setValue(initial)
    control.setKeyboardTracking(False)
    return control


class ProfileCanvas(ImageCanvas):
    segment = None

    def paintEvent(self, event):
        super().paintEvent(event)
        if self.segment is None:
            return
        painter = QPainter(self)
        ends = [self._origin() + QPointF(x + .5, y + .5) * self.zoom_factor for x, y in self.segment]
        for color, width in (("#111922", 3), ("#65e3cc", 1.5)):
            painter.setPen(QPen(QColor(color), width))
            painter.drawLine(*ends)


class ProfileControls(QWidget):
    changed = pyqtSignal()

    def __init__(self, image, source, x, y, channel):
        super().__init__()
        self.image = image
        h, w = image.shape[:2]
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        top = QHBoxLayout()
        top.addWidget(QLabel(f"{source}   ·   {w} × {h}", objectName="heading"), 1)
        self.canvas = ProfileCanvas()
        self.frame = to_qimage(image)
        self.canvas.set_image(self.frame)
        self.canvas.setMinimumHeight(125)
        fit = QPushButton("Ajustar")
        fit.clicked.connect(self.canvas.fit_image)
        top.addWidget(fit)
        layout.addLayout(top)
        layout.addWidget(self.canvas, 1)
        self.x = number("Columna X", 0, w - 1, x)
        self.y = number("Fila Y", 0, h - 1, y)
        row = QHBoxLayout()
        for name, control in (("X", self.x), ("Y", self.y)):
            row.addWidget(QLabel(name))
            row.addWidget(control, 1)
            control.valueChanged.connect(self.changed)
        layout.addLayout(row)
        self.axis = choice("Dirección", (("row", "Fila"), ("column", "Columna")))
        channels = [("gray", "Gris")]
        if image.ndim == 3:
            channels.extend((("r", "Rojo"), ("g", "Verde"), ("b", "Azul")))
        self.channel = choice("Canal del perfil", channels)
        self.channel.setCurrentIndex(max(0, self.channel.findData(channel)))
        row = QHBoxLayout()
        row.addWidget(self.axis, 1)
        row.addWidget(self.channel, 1)
        layout.addLayout(row)
        self.span = choice("Muestras del tramo", [(n, f"Hasta {n} px") for n in (33, 129, 513, 2049)])
        self.span.setCurrentIndex(2)
        self.method = choice("Operador", (
            ("difference", "Primera diferencia"), ("mean", "Media causal"),
            ("parity", "Partes par e impar"), ("recurrence", "Recurrencia"),
            ("threshold", "Umbral"),
        ))
        form = QFormLayout()
        form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)
        form.addRow("Tramo", self.span)
        form.addRow("Operador", self.method)
        layout.addLayout(form)
        for box in (self.axis, self.channel, self.span, self.method):
            box.currentIndexChanged.connect(self.changed)
        self.canvas.pixelSelected.connect(self._move)

    def _set_pixel(self, x, y):
        with QSignalBlocker(self.x), QSignalBlocker(self.y):
            self.x.setValue(x)
            self.y.setValue(y)
        self.canvas.select_pixel(x, y)

    def _move(self, x, y):
        self._set_pixel(x, y)
        self.changed.emit()

    def point(self, i):
        return (i, self.y.value()) if self.axis.currentData() == "row" else (self.x.value(), i)

    def select(self, index):
        self._set_pixel(*self.point(self.start + index))

    def build(self):
        row = self.axis.currentData() == "row"
        along, across = (self.x, self.y) if row else (self.y, self.x)
        size = along.maximum() + 1
        length = min(size, self.span.currentData())
        # La reflexión se centra en un píxel entero y conserva el píxel seleccionado.
        if self.method.currentData() == "parity" and length % 2 == 0:
            length -= 1
        self.start = min(max(0, along.value() - length // 2), size - length)
        last = self.start + length - 1
        self.canvas.segment = (self.point(self.start), self.point(last))
        self.canvas.update()
        values = profile(self.image, self.axis.currentData(), across.value(), self.start,
                         length, self.channel.currentData())
        self.title = f"{self.axis.currentText()} {across.value()} · {'X' if row else 'Y'} {self.start}–{last}"
        return transform(values, self.method.currentData()), along.value() - self.start


class WaveControls(QWidget):
    changed = pyqtSignal()
    title = "Función de tiempo continuo"

    def __init__(self):
        super().__init__()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(QLabel("Señal de referencia", objectName="heading"))
        self.kind = choice("Señal de referencia", (
            ("cos", "Sinusoide"), ("complex", "Exponencial compleja"),
            ("impulse", "Impulso unitario"), ("step", "Escalón unitario"),
            ("period", "Periodo discreto · 2.3.2"),
        ))
        layout.addWidget(self.kind)
        form = QFormLayout()
        form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)
        self.interval = choice("Periodo de muestreo", [(t, f"{t} ms") for t in (25, 50, 100, 200, 300)])
        self.interval.setCurrentIndex(2)
        self.amplitude = number("Amplitud", 0.25, 10, 1, 0.25)
        self.frequency = number("Frecuencia en Hz", 0.1, 5, 1, 0.1)
        self.phase = choice("Fase en radianes", [(0, "0"), (-1, "−π/2"), (1, "π/2"), (2, "π")])
        for text, control in (("Amplitud", self.amplitude), ("Frecuencia · Hz", self.frequency),
                              ("Fase · rad", self.phase), ("Paso Δt", self.interval)):
            form.addRow(text, control)
        self.form = form
        layout.addLayout(form)
        self.info = QLabel(objectName="note")
        self.info.setWordWrap(True)
        layout.addWidget(self.info)
        layout.addStretch()
        for control in (self.kind, self.phase, self.interval):
            control.currentIndexChanged.connect(self.changed)
        for control in (self.amplitude, self.frequency):
            control.valueChanged.connect(self.changed)

    def build(self):
        kind = self.kind.currentData()
        for control in (self.amplitude, self.phase):
            self.form.setRowVisible(control, kind == "cos")
        self.form.setRowVisible(self.frequency, kind in ("cos", "complex"))
        for i in (0, 1):
            self.interval.model().item(i).setEnabled(kind != "period")
        if kind == "period" and self.interval.currentIndex() < 2:
            with QSignalBlocker(self.interval):
                self.interval.setCurrentIndex(2)
        ms = self.interval.currentData()
        self.info.setText(f"x[n] = x(n Δt)\nΔt = {ms / 1000:g} s   ·   {1000 / ms:.5g} muestras/s"
                          if kind != "impulse" else f"Ancho · {ms} ms\nAltura · {1000 / ms:.5g} s⁻¹")
        data = wave(kind, ms, self.amplitude.value(), self.frequency.value(),
                    self.phase.currentData() * pi / 2)
        self.title = "Pulso rectangular de área 1" if kind == "impulse" else "Función de tiempo continuo"
        return data, len(data.result.axis) // 2


class SystemControls(QWidget):
    changed = pyqtSignal()
    title = "Entrada"

    def __init__(self):
        super().__init__()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(QLabel("Prueba y contraejemplo", objectName="heading"))
        self.case = choice("Propiedad del sistema", (
            ("difference", "Retardo · Diferencia"), ("moving", "Retardo · Suma móvil"),
            ("fixed", "Retardo · Límite fijo"), ("series", "Recurrencia y serie"),
            ("matrix", "Matriz · Diferencia"), ("repeat", "Matriz · Repetición"),
            ("gain", "Inversión · Ganancia"), ("clip", "Inversión · Saturación"),
            ("delay", "Causalidad · Retardo"), ("advance", "Causalidad · Anticipo"),
            ("stability", "Estabilidad · Acumulador"), ("linear", "Linealidad · Diferencia"),
            ("nonlinear", "Linealidad · Umbral"),
        ))
        layout.addWidget(self.case)
        self.length = number("Longitud", 6, 64, 12)
        self.count = QLabel("Muestras")
        row = QHBoxLayout()
        row.addWidget(self.count)
        row.addWidget(self.length, 1)
        layout.addLayout(row)
        info = QLabel("El índice inicial es 0. Se usa reposo inicial y extensión por cero. "
                      "Las trazas coincidentes se superponen. Compara los valores al mover el cursor.",
                      objectName="note")
        info.setWordWrap(True)
        layout.addWidget(info)
        layout.addStretch()
        self.case.currentIndexChanged.connect(self.changed)
        self.length.valueChanged.connect(self.changed)

    def build(self):
        case = self.case.currentData()
        small = case in ("matrix", "repeat")
        self.count.setText("Matriz de 3 × 3" if small else "Muestras")
        self.length.setVisible(not small)
        data = probe(case, self.length.value())
        return data, len(data.result.axis) // 2 if case in ("advance", "delay") else 1
