"""Práctica 8C sobre el canal y la región calculados en Fourier."""

from functools import partial
from math import pi

from PyQt6.QtCore import QSignalBlocker
from PyQt6.QtGui import QImage
from PyQt6.QtWidgets import (
    QDialog, QFormLayout, QGridLayout, QHBoxLayout, QLabel, QPushButton,
    QStackedWidget, QVBoxLayout, QWidget,
)

from image_processing.adapters import jobs
from image_processing.adapters.images import to_qimage
from image_processing.app.canvas import ImageCanvas
from image_processing.app.signal_controls import ProfileCanvas, choice, number
from image_processing.app.signal_plot import SignalPlot, legend_text
from image_processing.lab import sampling_study as study


TOPICS = (
    ("image", "Diezmado de imagen"), ("profile", "Espectro de la fila"),
    ("rebuild", "Reconstrucción de la fila"), ("nyquist", "Nyquist y fase"),
    ("comb", "Tren discreto"), ("lines", "Líneas y peine continuo"),
    ("copies", "Réplicas y solapamiento"), ("sinc", "Interpolación sinc"),
)
IMAGE_TOPICS = ("image", "profile", "rebuild")


class SamplingDialog(QDialog):
    def __init__(self, plane, x, y, channel, parent):
        super().__init__(parent)
        self.setWindowTitle("Visión I · Muestreo y aliasing")
        self.resize(1160, 775)
        self.plane, self.x, self.y = plane, x, y
        self.worker = parent.worker
        self.data = None
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 14, 16, 14)
        header = QHBoxLayout()
        header.addWidget(QLabel("Muestreo 8C", objectName="brand"))
        side = min(plane.shape)
        sizes = [n for n in (512, 256, 128, 64, 32, 16) if n <= side]
        self.topic = choice("Práctica", TOPICS if sizes else TOPICS[3:])
        header.addWidget(self.topic)
        header.addStretch()
        label = f"{channel}   ·   {plane.shape[1]} × {plane.shape[0]} px"
        if not sizes:
            label += "   ·   Las prácticas de imagen requieren al menos 16 × 16"
        header.addWidget(QLabel(label, objectName="muted"))
        layout.addLayout(header)
        body = QHBoxLayout()
        body.setSpacing(16)
        layout.addLayout(body, 1)
        body.addWidget(self._controls(sizes))
        self.stack = QStackedWidget()
        self.stack.addWidget(self._maps())
        self.stack.addWidget(self._charts())
        self.stack.addWidget(QWidget())
        body.addWidget(self.stack, 1)
        bottom = QHBoxLayout()
        self.status = QLabel(objectName="muted", wordWrap=True)
        bottom.addWidget(self.status, 1)
        back = QPushButton("Volver a Fourier")
        back.clicked.connect(self.reject)
        bottom.addWidget(back)
        layout.addLayout(bottom)
        self.topic.currentIndexChanged.connect(self._change)
        self._change()

    def _controls(self, sizes):
        panel = QWidget()
        panel.setFixedWidth(320)
        box = QVBoxLayout(panel)
        box.setContentsMargins(0, 6, 0, 0)
        self.caption = QLabel(objectName="heading", wordWrap=True)
        box.addWidget(self.caption)
        self.canvas = ProfileCanvas()
        self.canvas.set_image(to_qimage(self.plane))
        self.canvas.setMinimumHeight(130)
        self.canvas.pixelSelected.connect(self._move)
        box.addWidget(self.canvas, 1)
        self.form = QFormLayout()
        self.form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)
        box.addLayout(self.form)
        self.size = choice("Recorte", [(n, f"{n} × {n}") for n in sizes])
        self.factor = choice("Factor", [(n, f"Cada {n} muestras") for n in (2, 4, 8)])
        self.offset = number("Fase de la rejilla", 0, 1, 0)
        self.radius = choice("Radio", [(n, f"{n} muestras") for n in (2, 4, 8, 16, 32, 64, 128)])
        self.radius.addItem("384 muestras", 384)
        self.radius.setCurrentIndex(2)
        self.truncation = choice("Ventana de interpolación", (
            ("center", "Centrada"), ("book", "Código impreso"),
        ))
        self.step = choice("Intervalo", [(n, f"{n}/150 s") for n in (2, 4, 6, 8, 10, 12)])
        self.step.setCurrentIndex(5)
        self.phase = choice("Fase", ((0, "0"), (pi/3, "π/3"), (pi/2, "π/2"), (pi, "π")))
        self.period = choice("Periodo discreto", [(n, f"{n} muestras") for n in (6, 10, 15, 25)])
        self.rate = choice("Tasa", [(n, f"{n} muestras/s") for n in (12, 16, 24)])
        self.interval = choice("Periodo", ((5/128, "5/128 s"), (5/256, "5/256 s")))
        self.fields = (
            ("Recorte", self.size, ("image",)), ("Factor M", self.factor, IMAGE_TOPICS),
            ("Desfase d", self.offset, IMAGE_TOPICS), ("Radio sinc", self.radius, ("rebuild", "sinc")),
            ("Intervalo T", self.step, ("nyquist",)), ("Fase", self.phase, ("nyquist",)),
            ("Periodo", self.period, ("comb",)), ("Tasa", self.rate, ("copies", "lines")),
            ("Periodo T", self.interval, ("sinc",)), ("Ventana", self.truncation, ("sinc",)),
        )
        for name, field, _ in self.fields:
            self.form.addRow(name, field)
            signal = field.valueChanged if field is self.offset else field.currentIndexChanged
            signal.connect(self._refresh)
        self.summary = QLabel(objectName="note", wordWrap=True)
        self.hint = QLabel(objectName="muted", wordWrap=True)
        box.addWidget(self.summary)
        box.addWidget(self.hint)
        box.addStretch()
        return panel

    def _maps(self):
        page = QWidget()
        grid = QGridLayout(page)
        grid.setContentsMargins(0, 0, 0, 0)
        self.images, self.names = [], []
        for i in range(4):
            name = QLabel(objectName="heading")
            image = ImageCanvas()
            image.setMinimumSize(158, 140)
            image.pixelSelected.connect(partial(self._cell, i))
            row, col = divmod(i, 2)
            grid.addWidget(name, 2*row, col)
            grid.addWidget(image, 2*row+1, col)
            grid.setRowStretch(2*row+1, 1)
            self.images.append(image)
            self.names.append(name)
        self.readout = QLabel(objectName="note", wordWrap=True)
        grid.addWidget(self.readout, 4, 0, 1, 2)
        return page

    def _charts(self):
        page = QWidget()
        box = QVBoxLayout(page)
        box.setContentsMargins(0, 0, 0, 0)
        self.plots, self.titles, self.legends = [], [], []
        for i in range(2):
            title = QLabel(objectName="heading")
            legend = QLabel(objectName="note", wordWrap=True)
            plot = SignalPlot()
            plot.sampleSelected.connect(partial(self._inspect, i))
            box.addWidget(title)
            box.addWidget(plot, 1)
            box.addWidget(legend)
            self.plots.append(plot)
            self.titles.append(title)
            self.legends.append(legend)
        return page

    def _change(self):
        key = self.topic.currentData()
        for _, field, topics in self.fields:
            self.form.setRowVisible(field, key in topics)
        self.canvas.setVisible(key in IMAGE_TOPICS)
        self._refresh()

    def _move(self, x, y):
        self.x, self.y = x, y
        self._refresh()

    def clear(self, message):
        self.worker.discard()
        self.data = None
        self.stack.setCurrentIndex(2)
        self.readout.clear()
        self.summary.clear()
        self.hint.clear()
        for image in self.images:
            image.set_image(QImage())
        self.status.setText(message)

    def _refresh(self):
        self.clear("Calculando el prefiltro y las dos rejillas…")
        key = self.topic.currentData()
        self.caption.setText(self.topic.currentText())
        printed = key == "sinc" and self.truncation.currentData() == "book"
        self.form.setRowVisible(self.radius, key in ("sinc", "rebuild") and not printed)
        m = self.factor.currentData()
        with QSignalBlocker(self.offset):
            self.offset.setMaximum(m-1)
        d = self.offset.value()
        if key in IMAGE_TOPICS:
            size = self.size.currentData() if key == "image" else min(128, self.size.itemData(0))
            self.left, self.top, self.crop = study.region(self.plane, self.x, self.y, size)
            self.canvas.segment = None
            self.canvas.set_window_size(0)
            if key == "image":
                self.caption.setText(f"Recorte desde ({self.left}, {self.top})")
                self.canvas.mark_source((self.left+(size-1)/2, self.top+(size-1)/2))
                self.canvas.set_window_size(size)
                self.worker.submit(jobs.sampling_comparison, (self.crop, m, d), self._receive)
                return
            last = self.left + size - 1
            self.caption.setText(f"Fila {self.y}   ·   Columnas {self.left} a {last}")
            self.canvas.segment = ((self.left, self.y), (last, self.y))
            self.canvas.select_pixel(self.x, self.y)
            row = tuple(int(v) for v in self.plane[self.y, self.left:last+1])
            charts = study.profile_charts(row, m, d, self.radius.currentData(), spectrum=key == "profile")
        elif key == "nyquist":
            charts = study.nyquist(self.step.currentData(), self.phase.currentData())
        elif key == "comb":
            charts = study.comb(self.period.currentData())
        elif key == "lines":
            charts = study.lines(self.rate.currentData())
        elif key == "copies":
            charts = study.copies(self.rate.currentData())
        else:
            charts = study.sinc_example(self.interval.currentData(), None if printed else self.radius.currentData())
        self._show_charts(charts)

    def _show_charts(self, charts):
        self.data = charts
        self.stack.setCurrentIndex(1)
        self.summary.setText(charts.summary)
        self.hint.setText(charts.explanation)
        self.status.setText("Pulsa una gráfica para leer los valores sin redondear a niveles de gris.")
        for i, g in enumerate((charts.first, charts.second)):
            self.titles[i].setText(charts.titles[i])
            # Evita amplificar el ruido de redondeo de una sinusoide nula.
            extent = 1 if self.topic.currentData() == "nyquist" else 0
            self.plots[i].set_series(g.axis, g.series, g.unit, stems=charts.stems[i], extent=extent)
            self._inspect(i, 0, sync=False)
        self.plots[0].mark_samples(charts.marks)
        if self.topic.currentData() == "nyquist":
            self._inspect(1, abs(50 - 5*self.step.currentData()))
        if self.topic.currentData() == "sinc":
            self._inspect(0, 24)

    def _inspect(self, which, index, *, sync=True):
        graphs = self.data.first, self.data.second
        g = graphs[which]
        self.plots[which].set_selected(index)
        label = f"{g.unit} = {g.axis[index]:.6g} &nbsp; " if index is not None else ""
        self.legends[which].setText(label + legend_text(g, index))
        other = graphs[1-which]
        if sync and g.unit == other.unit:
            position = g.axis[index]
            linked = other.axis.index(position) if position in other.axis else None
            self._inspect(1-which, linked, sync=False)

    def _receive(self, data):
        self.data = data
        self.stack.setCurrentIndex(0)
        raw = data.values.raw
        n, k = len(self.crop), len(raw)
        for name, image, title, values in zip(
            self.names, self.images,
            (f"Entrada   ·   {n} × {n}", "Diferencia absoluta × 4",
             f"Directo   ·   {k} × {k}", f"Con prefiltro   ·   {k} × {k}"),
            (self.crop, data.difference, raw, data.smooth), strict=True,
        ):
            name.setText(title)
            image.setAccessibleName(title)
            image.set_image(to_qimage(values))
        m = self.factor.currentData()
        self.summary.setText(f"Corte por eje    {1/(2*m):g} ciclos/px\n"
                             f"Diferencia RMS    {data.values.rms:.4f}\nMáxima    {data.values.peak:.4f}")
        self.hint.setText("Ambos métodos leen los mismos píxeles. El desfase d se aplica en ambos ejes. "
                          "El prefiltro periódico excluye las frecuencias en el límite y por encima.")
        self.status.setText("Pulsa el plano izquierdo para mover el recorte o un mapa para comparar muestras.")
        self._cell(2, k//2, k//2)

    def _cell(self, index, x, y):
        if self.data is None:
            return
        values = self.data.values
        m, d = self.factor.currentData(), self.offset.value()
        if index == 0:
            # Selecciona el nodo más cercano de la rejilla retenida.
            def nearest(t):
                return max(0, min(len(values.raw)-1, (t-d+m//2)//m))
            x, y = nearest(x), nearest(y)
        u, v = m*x+d, m*y+d
        self.images[0].select_pixel(u, v)
        for view in self.images[1:]:
            view.select_pixel(x, y)
        raw, low = int(values.raw[y, x]), float(values.filtered[y, x])
        self.readout.setText(f"Plano ({self.left+u}, {self.top+v})    →    Salida ({x}, {y})\n"
                             f"Directo    {raw}      ·      Prefiltro    {low:.5f}      ·      "
                             f"Diferencia absoluta    {abs(raw-low):.5f}")
