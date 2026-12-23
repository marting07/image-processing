"""Análisis Haar, máscara de subbandas y comparación con las dos DCT."""

from functools import partial
from time import perf_counter

from PyQt6.QtWidgets import (
    QDialog, QGridLayout, QHBoxLayout, QLabel, QPushButton, QStackedWidget,
    QVBoxLayout, QWidget,
)

from image_processing.adapters import jobs
from image_processing.adapters.images import to_qimage
from image_processing.app.canvas import ImageCanvas
from image_processing.app.compression import metrics_text
from image_processing.app.signal_controls import choice, number
from image_processing.app.wavelet_signal import SignalExample
from image_processing.operations.wavelet_planes import band_at


TOPICS = (("figure", "Subbandas · Figura 6.20"), ("compare", "Haar y DCT · Igual retención"),
          ("signal", "Señal · Cuadros 6.5 y 6.6"))
BANDS = (("LL", "Solo LL"), ("Hx", "LL + Hx"), ("Hy", "LL + Hy"), ("HH", "LL + HH"),
         ("all", "Todas las bandas"))


class WaveletDialog(QDialog):
    def __init__(self, plane, x, y, channel, parent):
        super().__init__(parent)
        self.setWindowTitle("Visión I · Wavelets de Haar")
        self.resize(1160, 710)
        self.worker = parent.worker
        self.plane = plane
        self.pixel = x, y
        self.position = 0, 0
        self.data = self.prepared = self.chosen = None
        self.can_chain = parent.experimenting and plane.shape == parent.image.shape[:2]
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 14, 16, 14)
        header = QHBoxLayout()
        header.addWidget(QLabel("Wavelets 8E", objectName="brand"))
        self.topic = choice("Práctica", TOPICS)
        header.addWidget(self.topic)
        header.addStretch()
        self.source = QLabel(f"{channel}   ·   {plane.shape[1]} × {plane.shape[0]} px",
                             objectName="muted")
        header.addWidget(self.source)
        back = QPushButton("Volver a Fourier")
        back.setAutoDefault(False)
        back.clicked.connect(self.reject)
        header.addWidget(back)
        layout.addLayout(header)
        self.pages = QStackedWidget()
        self.pages.addWidget(self._maps())
        self.signal = SignalExample()
        self.pages.addWidget(self.signal)
        layout.addWidget(self.pages, 1)
        self.topic.currentIndexChanged.connect(self._change)
        self.levels.valueChanged.connect(self._change)
        self.keep.currentIndexChanged.connect(self._change)
        self.mode.currentIndexChanged.connect(self._paint)
        self._change()

    def _maps(self):
        page = QWidget()
        body = QVBoxLayout(page)
        body.setContentsMargins(0, 0, 0, 0)
        bar = QHBoxLayout()
        bar.addWidget(QLabel("Nivel"))
        self.levels = number("Nivel de Haar", 1, 3, 1)
        bar.addWidget(self.levels)
        bar.addWidget(QLabel("Conservar"))
        self.keep = choice("Bandas conservadas", BANDS)
        self.keep.setToolTip("Hx, Hy y HH se añaden solo en el nivel seleccionado.")
        bar.addWidget(self.keep)
        self.mode = choice("Vista", (("image", "Reconstrucción"), ("mask", "Máscara"),
                                     ("error", "Error absoluto ×4")))
        bar.addWidget(self.mode)
        bar.addStretch()
        self.images = [ImageCanvas() for _ in range(3)]
        for label, action in (("−", "zoom_out"), ("+", "zoom_in"), ("Ajustar", "fit_image")):
            button = QPushButton(label)
            button.setAutoDefault(False)
            button.clicked.connect(getattr(self.images[0], action))
            bar.addWidget(button)
        body.addLayout(bar)
        self.summary = QLabel(objectName="note", wordWrap=True)
        body.addWidget(self.summary)
        self.stack = QStackedWidget()
        panels = QWidget()
        grid = QGridLayout(panels)
        grid.setContentsMargins(0, 0, 0, 0)
        grid.setHorizontalSpacing(14)
        self.labels, self.metrics = [], []
        for i, image in enumerate(self.images):
            self.labels.append(QLabel(objectName="heading"))
            self.metrics.append(QLabel(wordWrap=True))
            grid.addWidget(self.labels[i], 0, i)
            grid.addWidget(image, 1, i)
            grid.addWidget(self.metrics[i], 2, i)
            grid.setColumnStretch(i, 1)
            image.pixelSelected.connect(partial(self._select, i))
            for other in self.images:
                if other is not image:
                    image.viewportChanged.connect(other.sync_viewport)
        grid.setRowStretch(1, 1)
        self.stack.addWidget(panels)
        self.stack.addWidget(QWidget())
        body.addWidget(self.stack, 1)
        self.readout = QLabel(objectName="note", wordWrap=True)
        body.addWidget(self.readout)
        footer = QHBoxLayout()
        self.status = QLabel(objectName="muted", wordWrap=True)
        footer.addWidget(self.status, 1)
        self.cancel = QPushButton("Cancelar")
        self.cancel.clicked.connect(lambda: self.clear("Cálculo cancelado."))
        self.retry = QPushButton("Reintentar")
        self.retry.clicked.connect(self._change)
        self.promote = QPushButton("Usar reconstrucción Haar")
        self.promote.setAutoDefault(False)
        self.promote.clicked.connect(self._use)
        self.promote.setVisible(self.can_chain)
        for button in (self.cancel, self.retry, self.promote):
            footer.addWidget(button)
        body.addLayout(footer)
        return page

    def clear(self, message):
        self.worker.discard()
        self.data = None
        self.promote.setEnabled(False)
        self.stack.setCurrentIndex(1)
        self.summary.setText(message)
        self.readout.clear()
        self.status.clear()
        self.retry.show()
        self.cancel.hide()

    def _change(self):
        self.clear("Calculando las subbandas y la reconstrucción…")
        topic = self.topic.currentData()
        self.source.setVisible(topic != "signal")
        if topic == "signal":
            self.pages.setCurrentIndex(1)
            return
        self.pages.setCurrentIndex(0)
        self.compare = topic == "compare"
        self.mode.setVisible(self.compare)
        self.retry.hide()
        self.cancel.show()
        self.started = perf_counter()
        if self.compare and self.prepared is None:
            self.summary.setText("Calculando los espectros de Haar y DCT…")
            self.worker.submit(jobs.cosine_prepare, (self.plane,), self._prepared)
        else:
            self._calculate()

    def _prepared(self, spectra):
        self.prepared = spectra
        self._calculate()

    def _calculate(self):
        source = self.prepared if self.compare else self.plane
        args = source, self.levels.value(), self.keep.currentData()
        self.worker.submit(jobs.wavelet_study, args, self._receive)

    def _receive(self, data):
        self.data = data
        self.cancel.hide()
        h, w = data.coefficients.shape
        count = data.views[0].result.count
        n = self.levels.value()
        detail = (f"{count * 64 // (w*h)} de 64 por bloque DCT" if self.compare else
                  f"LL de {w >> n} × {h >> n}   ·   promedio de {1 << n} × {1 << n} píxeles")
        self.summary.setText(f"{count} / {w*h} posiciones   ·   {count/(w*h):.4%}   ·   "
                             f"Soporte {w} × {h}   ·   {detail}")
        self.status.setText(f"{perf_counter() - self.started:.2f} s   ·   "
                            "Error medido antes del redondeo en el área original.")
        self.stack.setCurrentIndex(0)
        self._paint()

    def _paint(self):
        if self.data is None:
            return
        views = self.data.views
        if self.compare:
            titles = ("Haar", "DCT global", "DCT por bloques · 8 × 8")
            notes = [metrics_text(view.result) for view in views]
            mode = self.mode.currentData()
            arrays = [{"mask": v.result.mask, "image": v.image, "error": v.error}[mode]
                      for v in views]
        else:
            titles = ("Transformada de Haar", "Máscara", "Reconstrucción")
            notes = ("LL muestra el promedio.\nEn los detalles, gris 128 indica cero.",
                     "Blanco conserva y negro descarta.\nHx varía en x, Hy en y y HH en ambos.",
                     metrics_text(views[0].result))
            arrays = self.data.preview, views[0].result.mask, views[0].image
        for i, array in enumerate(arrays):
            self.labels[i].setText(titles[i])
            self.images[i].setAccessibleName(titles[i])
            self.metrics[i].setText(notes[i])
            try:
                self.images[i].set_image(to_qimage(array), reset=False)
            except (ValueError, MemoryError):
                self.clear("No se pudo mostrar la imagen. Prueba una región menor.")
                return
        self.promote.setEnabled(self.can_chain and
                                (not self.compare or self.mode.currentData() == "image"))
        self._inspect()

    def _frequency(self, i):
        return self.mode.currentData() == "mask" if self.compare else i < 2

    def _select(self, i, x, y):
        if self.data is None:
            return
        if self._frequency(i):
            self.position = x, y
        else:
            self.pixel = x, y
        self._inspect(self._frequency(i))

    def _inspect(self, frequency=None):
        for i, image in enumerate(self.images):
            if frequency is None or frequency == self._frequency(i):
                image.select_pixel(*(self.position if self._frequency(i) else self.pixel))
        parts = []
        views = self.data.views
        if self._frequency(0):
            u, v = self.position
            c = self.data.coefficients
            depth, band = band_at(c.shape, self.levels.value(), u, v)
            kept = "retenido" if views[0].result.mask[v, u] else "descartado"
            parts.append(f"Haar [{v}, {u}]   {band} · nivel {depth}   {c[v, u]:+.6g} ({kept})")
            if self.compare:
                for name, coeff, view in zip(("Global", "Bloques"), self.prepared[1:], views[1:]):
                    state = "sí" if view.result.mask[v, u] else "no"
                    parts.append(f"{name} {coeff[v, u]:+.6g} ({state})")
        if not self._frequency(2):
            x, y = self.pixel
            parts.append(f"({x}, {y})   Entrada {self.plane[y, x]}")
            for name, view in zip(("Haar", "Global", "Bloques"), views):
                parts.append(f"{name} {view.result.restored[y, x]:.4f}")
        self.readout.setText("     ·     ".join(parts))

    def _use(self):
        if self.data is not None and self.promote.isEnabled():
            self.chosen = self.data.views[0].image
            self.accept()
