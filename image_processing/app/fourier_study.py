"""Práctica 8B de Fourier sobre el plano que ya calculó el laboratorio."""

from math import pi

from PyQt6.QtCore import QSignalBlocker, Qt
from PyQt6.QtGui import QImage
from PyQt6.QtWidgets import (
    QDialog, QHBoxLayout, QLabel, QPushButton, QSlider, QStackedWidget, QVBoxLayout, QWidget,
)

from image_processing.adapters import jobs
from image_processing.adapters.images import to_qimage
from image_processing.app.canvas import ImageCanvas
from image_processing.app.signal_controls import ProfileCanvas, choice, number
from image_processing.app.signal_plot import SignalPlot, sample_table
from image_processing.lab.fourier_study import EXAMPLES, patch, profile, series
from image_processing.operations.fourier_identities import IDENTITIES
from image_processing.operations.fourier_pairs import PAIRS
from image_processing.operations.harmonics import operation_counts

GROUPS = {
    "harmonics": "Armónicos", "fft": "Mariposas FFT", "pairs": "Pares analíticos",
    "identities": "Propiedades", "planes": "Fourier 2D", "convolution": "Convolución 2D",
}
CASES = {
    "harmonics": {"profile": "Perfil de imagen", "four": "5.2.2 · Cuatro muestras",
                  "pulse": "5.2.3 · Pulso de nueve muestras"},
    "fft": {"eight": "5.3.1 · Ocho muestras", "profile": "Perfil de imagen"},
    "pairs": PAIRS,
    "identities": IDENTITIES,
    "planes": {"patch": "Región de imagen", "matrix": "5.6.1 · Matriz de 2 × 4",
               "cosine": "5.7.1 · Coseno", "diagonal": "5.7.2 · Filas desplazadas"},
    "convolution": {"average": "Media de 3 × 3", "delay": "Impulso en (1, 1)"},
}


def _z(value):
    z = complex(value)
    return f"{z.real:z.5f} {z.imag:+z.5f}i"


def _parts(values):
    return tuple(tuple(getattr(z, part) for z in values) for part in ("real", "imag"))


class FourierStudy(QDialog):
    def __init__(self, plane, x, y, channel, parent):
        super().__init__(parent)
        self.setWindowTitle("Visión I · Fourier 8B")
        self.resize(1150, 750)
        self.worker = parent.worker
        self.plane, self.x, self.y = plane, x, y
        self.data = None
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(10)
        header = QHBoxLayout()
        header.addWidget(QLabel("Fourier 8B", objectName="brand"))
        self.group = choice("Tema", GROUPS.items())
        self.case = choice("Caso", ())
        self.count = number("Coeficientes conservados", 0, 16, 16)
        self.count.setPrefix("Coeficientes  ")
        self.stage = number("Etapa radix 2", 0, 4, 3)
        self.stage.setPrefix("Etapa  ")
        self.view = choice("Representación", (("magnitude", "Magnitud"), ("phase", "Fase"),
                                             ("parts", "Real e imaginaria")))
        self.support = choice("Extensión", (("circular", "Circular"), ("linear", "Lineal con ceros")))
        for field in (self.group, self.case, self.count, self.stage, self.view, self.support):
            header.addWidget(field)
        header.addStretch()
        header.addWidget(QLabel(channel, objectName="muted"))
        layout.addLayout(header)
        body = QHBoxLayout()
        body.setSpacing(16)
        layout.addLayout(body, 1)
        side = QWidget()
        side.setMinimumWidth(304)
        side.setMaximumWidth(355)
        panel = QVBoxLayout(side)
        panel.setContentsMargins(0, 0, 0, 0)
        self.caption = QLabel(objectName="heading")
        panel.addWidget(self.caption)
        self.canvas = ProfileCanvas()
        self.canvas.setMinimumHeight(120)
        self.canvas.set_image(to_qimage(plane))
        self.canvas.pixelSelected.connect(self._point)
        panel.addWidget(self.canvas, 1)
        self.description = QLabel(objectName="muted")
        self.description.setWordWrap(True)
        panel.addWidget(self.description)
        self.info = QLabel(objectName="note")
        self.info.setWordWrap(True)
        panel.addWidget(self.info)
        self.table = QLabel()
        self.table.setStyleSheet("background:#111922; border-radius:6px; padding:4px")
        panel.addWidget(self.table)
        body.addWidget(side, 1)
        right = QVBoxLayout()
        body.addLayout(right, 2)
        self.titles, self.plots, self.images, self.stacks = [], [], [], []
        for i in range(2):
            label = QLabel(objectName="heading")
            right.addWidget(label)
            stack = QStackedWidget()
            chart, image = SignalPlot(), ImageCanvas()
            chart.sampleSelected.connect(self._select)
            image.pixelSelected.connect(self._cell)
            stack.addWidget(chart)
            stack.addWidget(image)
            right.addWidget(stack, 1)
            self.titles.append(label)
            self.plots.append(chart)
            self.images.append(image)
            self.stacks.append(stack)
        self.slider = QSlider(Qt.Orientation.Horizontal)
        self.slider.setAccessibleName("Índice de la muestra")
        self.slider.valueChanged.connect(self._select)
        right.addWidget(self.slider)
        self.readout = QLabel(objectName="note")
        self.readout.setWordWrap(True)
        right.addWidget(self.readout)
        bottom = QHBoxLayout()
        self.status = QLabel(objectName="muted")
        self.status.setWordWrap(True)
        bottom.addWidget(self.status, 1)
        back = QPushButton("Volver a Fourier")
        back.clicked.connect(self.reject)
        bottom.addWidget(back)
        layout.addLayout(bottom)
        self.group.currentIndexChanged.connect(self._group)
        self.case.currentIndexChanged.connect(self._case)
        self.support.currentIndexChanged.connect(self._refresh)
        self.count.valueChanged.connect(self._refresh)
        self.stage.valueChanged.connect(self._refresh)
        self.view.currentIndexChanged.connect(self._refresh)
        self._group()

    def _group(self):
        group = self.group.currentData()
        with QSignalBlocker(self.case):
            self.case.clear()
            for key, name in CASES[group].items():
                self.case.addItem(name, key)
        self.count.setVisible(group == "harmonics")
        self.stage.setVisible(group == "fft")
        self.view.setVisible(group == "pairs")
        self.support.setVisible(group == "convolution")
        self._case()

    def _case(self):
        size = len(EXAMPLES.get(self.case.currentData(), range(16)))
        with QSignalBlocker(self.count), QSignalBlocker(self.stage):
            self.count.setMaximum(size)
            self.count.setValue(size)
            self.stage.setMaximum(size.bit_length() - 1)
            self.stage.setValue(self.stage.maximum())
        self._refresh()

    def _point(self, x, y):
        self.x, self.y = x, y
        self._refresh()

    def clear(self, message):
        self.worker.discard()
        self.data = None
        for image in self.images:
            image.set_image(QImage())
        for label in (*self.titles, self.readout, self.info, self.table):
            label.clear()
        self.status.setText(message)

    def _refresh(self):
        group, key = self.group.currentData(), self.case.currentData()
        maps = group in ("planes", "convolution")
        self.clear("Calculando las dos rutas…")
        for stack in self.stacks:
            stack.setCurrentIndex(int(maps))
        self.slider.setVisible(not maps)
        real = key in ("profile", "patch") or group in ("identities", "convolution")
        self.canvas.setVisible(real)
        self.canvas.segment = None
        self.canvas.set_window_size(0)
        self.canvas.select_pixel(self.x, self.y)
        self.caption.setText(self.case.currentText() if not real else f"Plano activo · ({self.x}, {self.y})")
        self.description.setText("")
        if maps:
            linear = self.support.currentData() == "linear" if group == "convolution" else None
            region = patch(self.plane, self.x, self.y)
            if real:
                h, w = region.shape
                self.description.setText(f"Recorte de {w} × {h} junto al píxel. Pulsa para moverlo.")
            self.worker.submit(jobs.fourier_study, (key, region, linear), self._receive)
            return
        first, samples = profile(self.plane, self.x, self.y)
        if real:
            last = min(self.plane.shape[1] - 1, first + 15)
            self.canvas.segment = ((first, self.y), (last, self.y))
            suffix = " · Repetición periódica" if last-first < 15 else ""
            self.description.setText(f"Fila {self.y} · Columnas {first} a {last}{suffix}")
        self.data = series(group, key, samples, self.count.value())
        self._charts(group)

    def _charts(self, group):
        d = self.data
        size = len(d.left)
        top, bottom = d.source, d.left
        title, lower = "Entrada x[n]", "Síntesis parcial"
        self.info.setText(f"N = {len(top)}\nError máximo    {d.error:.3e}")
        self.status.setText("Turquesa · parte real. Ámbar · parte imaginaria. Pulsa una muestra para inspeccionarla.")
        if group == "harmonics":
            self.description.setText(self.description.text() + "\nSe suman los primeros coeficientes en orden natural. "
                                     "Una suma parcial puede ser compleja.")
        if group == "fft":
            steps = d.stages
            level = self.stage.value()
            top, bottom = steps[max(0, level-1)], steps[level]
            if not level:
                top = d.source
            title = "Entrada original" if not level else f"Antes de la etapa {level}"
            lower = "Orden de bits invertido" if not level else f"Bloques de {2**level} muestras"
            products, butterflies = operation_counts(size)
            self.info.setText(f"N = {size}   ·   DFT    {products} productos\n"
                              f"FFT    {butterflies} mariposas\nError final frente a DFT    {d.error:.3e}")
        if group == "pairs":
            lower = self.view.currentText() + " · X[k]"
            self.description.setText("La directa usa signo negativo. La fase se expresa en radianes "
                                     "y se omite si |X| ≤ 10⁻¹² del máximo.")
            self.info.setText(f"N = {size}\nError frente al par analítico    {d.error:.3e}")
        if group == "identities":
            top, bottom = d.left, d.right
            title, lower = "Lado izquierdo", "Lado derecho"
            self.description.setText(self.description.text() + "\n" + self.case.currentText())
        self.titles[0].setText(title)
        self.titles[1].setText(lower)
        self.bottom = bottom
        self.plots[0].set_series(tuple(range(len(top))), _parts(top),
                                 "índice" if group in ("identities", "fft") else "n", stems=True)
        traces, omitted, extent = _parts(bottom), (), 0
        if group == "pairs" and self.view.currentData() == "magnitude":
            traces = (tuple(abs(z) for z in bottom),)
        if group == "pairs" and self.view.currentData() == "phase":
            traces = (tuple(v or 0 for v in d.phases),)
            omitted = tuple(i for i, v in enumerate(d.phases) if v is None)
            extent = pi
        self.plots[1].set_series(tuple(range(size)), traces, "n" if group == "harmonics" else "k",
                                 stems=True, omitted=omitted, extent=extent)
        with QSignalBlocker(self.slider):
            self.slider.setRange(0, size-1)
        self._select(min(self.slider.value(), size-1))

    def _select(self, i):
        d = self.data
        if d is None:
            return
        with QSignalBlocker(self.slider):
            self.slider.setValue(i)
        for plot in self.plots:
            plot.set_selected(i)
        group = self.group.currentData()
        values = d.spectrum or self.bottom
        headers = ("k", "Re X[k]", "Im X[k]") if d.spectrum else ("Índice", "Real", "Imaginaria")
        start = max(0, min(i-3, len(values)-7))
        rows = [(j, f"{z.real:z.6g}", f"{z.imag:z.6g}")
                for j, z in enumerate(values) if start <= j < start+7]
        self.table.setText(sample_table(headers, rows, i))
        if group == "pairs":
            phi = d.phases[i]
            text = "indefinida" if phi is None else f"{phi:.6g} rad"
            message = (f"k = {i}    ·    X = {_z(d.left[i])}    ·    |X| = {abs(d.left[i]):.6g}"
                       f"    ·    Fase {text}\nPredicción    {_z(d.right[i])}")
        elif group == "fft":
            level = self.stage.value()
            message = f"Índice {i}    ·    {_z(self.bottom[i])}"
            if level:
                half = 2**(level-1)
                a = i - (i % (2*half) >= half) * half
                sign = "−" if i != a else "+"
                message += f"\nMariposa ({a}, {a+half})    ·    a {sign} W({2*half})^{i%half} b"
                self.plots[0].mark_samples((a, a+half))
        else:
            message = (f"Índice {i}    ·    {_z(d.left[i])}    frente a    {_z(d.right[i])}"
                       f"\nDiferencia absoluta    {abs(d.left[i]-d.right[i]):.3e}")
            if d.spectrum:
                message += f"    ·    X[{i}] = {_z(d.spectrum[i])}"
        self.readout.setText(message)

    def _receive(self, data):
        self.data = data
        key = self.case.currentData()
        convolution = data.intermediate is None
        h, w = data.result.shape
        self.titles[0].setText(f"Entrada   ·   {data.source.shape[1]} × {data.source.shape[0]}")
        self.titles[1].setText(("Convolución" if convolution else "Magnitud log · origen arriba a la izquierda")
                               + f"   ·   {w} × {h}")
        for image, view in zip(self.images, data.views):
            image.set_image(to_qimage(view))
        comparison = "Suma espacial y producto espectral" if convolution else "Motor 2D y dos pasadas directas"
        self.info.setText(f"{comparison}\nError máximo    {data.error:.3e}")
        self.status.setText("Selecciona una celda. La tabla indica fila y columna en orden natural.")
        hints = {
            "cosine": "Picos esperados en [10, 20] y [118, 108]. Cada uno mide 8192.",
            "diagonal": "Filas desplazadas un píxel a la derecha. El soporte cumple (v + u) módulo 64 = 0.",
            "matrix": "Ejemplo 5.6.1 · La segunda fila de la tabla muestra el paso intermedio por renglones.",
            "average": "Nueve pesos 1/9, origen superior izquierdo.",
            "delay": "El impulso en [1, 1] desplaza la entrada un píxel hacia la derecha y abajo.",
        }
        self.description.setText((self.description.text() + "\n" + hints.get(key, "")).strip())
        x, y = (20, 10) if key == "cosine" else (0, 0)
        self._cell(x, y)

    def _cell(self, x, y):
        d = self.data
        if d is None:
            return
        rows = []
        inside = y < d.source.shape[0] and x < d.source.shape[1]
        self.images[0].mark_source((x, y) if inside else None)
        self.images[1].select_pixel(x, y)
        if inside:
            rows.append(("Entrada", _z(d.source[y, x])))
        if d.intermediate is not None:
            rows.append(("Filas", _z(d.intermediate[y, x])))
            rows.append(("Columnas", _z(d.reference[y, x])))
        else:
            rows.append(("Directa", _z(d.reference[y, x])))
        rows.append(("Resultado", _z(d.result[y, x])))
        self.table.setText(sample_table(("Paso", "Valor complejo"), rows))
        self.readout.setText(f"[{y}, {x}]    ·    {_z(d.result[y, x])}\n"
                             f"Diferencia absoluta    {abs(d.result[y, x]-d.reference[y, x]):.3e}")
