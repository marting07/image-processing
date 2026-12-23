"""Selección de bandas orientadas desde el plano analizado por Fourier."""

from functools import partial

from PyQt6.QtWidgets import (
    QDialog, QGridLayout, QHBoxLayout, QLabel, QPushButton, QStackedWidget,
    QVBoxLayout, QWidget,
)

from image_processing.adapters import jobs
from image_processing.adapters.images import to_qimage
from image_processing.app.band_signals import BandSignals
from image_processing.app.canvas import ImageCanvas
from image_processing.app.signal_controls import choice, number
from image_processing.lab.orientation import tuning
from image_processing.operations.spectrum import frequency_index, signed_frequency


class OrientationDialog(QDialog):
    def __init__(self, plane, x, y, channel, parent):
        super().__init__(parent)
        self.setWindowTitle("Visión I · Bandas y orientación")
        self.resize(1140, 785)
        self.analysis = parent.analysis
        self.method = "dft" if parent.method.currentData() == "dft" else "fft"
        self.worker = parent.worker
        self.pixel = x, y
        self.can_chain = parent.experimenting and plane.shape == parent.image.shape[:2]
        self.chosen = self.data = None
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 14, 16, 14)
        top = QHBoxLayout()
        top.addWidget(QLabel("Bandas 9B", objectName="brand"))
        self.topic = choice("Práctica", (("band", "Paso y rechazo de banda"),
                                         ("gabor", "Gabor · Orientación"),
                                         ("signals", "Señales · Sintonización")))
        top.addWidget(self.topic)
        top.addStretch()
        h, w = plane.shape
        self.source = QLabel(f"{channel}   ·   {w} × {h} px   ·   Borde periódico",
                             objectName="muted")
        top.addWidget(self.source)
        back = QPushButton("Volver a Fourier")
        back.setAutoDefault(False)
        back.clicked.connect(self.reject)
        top.addWidget(back)
        layout.addLayout(top)
        self.pages = QStackedWidget()
        self.pages.addWidget(self._image_page())
        self.signals = BandSignals()
        self.pages.addWidget(self.signals)
        layout.addWidget(self.pages, 1)
        self.topic.currentIndexChanged.connect(self._change)
        self._change()

    def _image_page(self):
        page = QWidget()
        body = QVBoxLayout(page)
        body.setContentsMargins(0, 0, 0, 0)
        row = QHBoxLayout()
        self.frequency = number("Frecuencia en ciclos por píxel", .001, .5, .125, .005)
        self.frequency.setDecimals(4)
        self.frequency.setMinimum(.001)
        self.frequency.setValue(.125)
        self.angle = number("Ángulo de la normal", 0, 179, 0, 1)
        self.angle.setSuffix("°")
        self.width_band = number("Ancho en ciclos por píxel", .001, .5, .025, .005)
        self.width_band.setDecimals(4)
        self.width_band.setMinimum(.001)
        self.width_band.setValue(.025)
        self.width_gabor = number("Desviación espacial en píxeles", .5, 6., 4., .5)
        for label, control in (("Ciclos/px", self.frequency), ("Normal", self.angle)):
            row.addWidget(QLabel(label))
            row.addWidget(control)
        for degrees in (0, 45, 90, 135):
            button = QPushButton(f"{degrees}°")
            button.setAutoDefault(False)
            button.clicked.connect(partial(self.angle.setValue, degrees))
            row.addWidget(button)
        self.width_label = QLabel()
        row.addWidget(self.width_label)
        row.addWidget(self.width_band)
        row.addWidget(self.width_gabor)
        for control in (self.frequency, self.angle, self.width_band, self.width_gabor):
            control.valueChanged.connect(self._change)
        row.addStretch()
        fit = QPushButton("Ajustar")
        fit.clicked.connect(self._fit)
        row.addWidget(fit)
        body.addLayout(row)
        self.summary = QLabel(objectName="note", wordWrap=True)
        body.addWidget(self.summary)
        self.stack = QStackedWidget()
        panel = QWidget()
        grid = QGridLayout(panel)
        grid.setContentsMargins(0, 0, 0, 0)
        grid.setHorizontalSpacing(12)
        self.images = [ImageCanvas() for _ in range(4)]
        self.titles = []
        for i, image in enumerate(self.images):
            label = QLabel(objectName="heading")
            self.titles.append(label)
            y, x = divmod(i, 2)
            grid.addWidget(label, 2*y, x)
            grid.addWidget(image, 2*y+1, x)
            grid.setRowStretch(2*y+1, 1)
            grid.setColumnStretch(x, 1)
            image.pixelSelected.connect(partial(self._select, i))
            image.viewportChanged.connect(partial(self._sync, i))
        self.stack.addWidget(panel)
        self.stack.addWidget(QWidget())
        body.addWidget(self.stack, 1)
        self.readout = QLabel(objectName="note", wordWrap=True)
        body.addWidget(self.readout)
        footer = QHBoxLayout()
        self.status = QLabel(objectName="muted", wordWrap=True)
        footer.addWidget(self.status, 1)
        self.retry = QPushButton("Reintentar")
        self.retry.clicked.connect(self._change)
        self.cancel = QPushButton("Cancelar")
        self.cancel.clicked.connect(lambda: self.clear("Cálculo cancelado."))
        self.promote = QPushButton("Usar rechazo como entrada")
        self.promote.setAutoDefault(False)
        self.promote.clicked.connect(self._use)
        for control in (self.retry, self.cancel, self.promote):
            footer.addWidget(control)
        body.addLayout(footer)
        return page

    def _fit(self):
        for image in self.images:
            image.fit_image()

    def _spatial(self, i):
        return i != 1 or self.topic.currentData() == "gabor"

    def _sync(self, source, zoom, center, fit):
        if self._spatial(source):
            for i, image in enumerate(self.images):
                if source != i and self._spatial(i):
                    image.sync_viewport(zoom, center, fit)

    def clear(self, message):
        self.worker.discard()
        self.data = None
        self.stack.setCurrentIndex(1)
        self.summary.setText(message)
        self.readout.clear()
        self.status.clear()
        self.cancel.hide()
        self.retry.show()
        self.promote.setEnabled(False)

    def _change(self):
        self.clear("Calculando…")
        topic = self.topic.currentData()
        self.source.setVisible(topic != "signals")
        if topic == "signals":
            self.pages.setCurrentIndex(1)
            return
        self.pages.setCurrentIndex(0)
        band = topic == "band"
        self.width_band.setVisible(band)
        self.width_gabor.setVisible(not band)
        self.width_label.setText("σ · ciclos/px" if band else "σ · px")
        self.promote.setVisible(band and self.can_chain)
        self.cancel.show()
        self.retry.hide()
        f, angle = self.frequency.value(), self.angle.value()
        sigma = (self.width_band if band else self.width_gabor).value()
        fx, fy, u, v = tuning(self.analysis.plane.shape, f, angle)
        self.summary.setText(f"Franja a {(angle+90)%180}°   ·   (fx, fy) = ({fx:z.5f}, {fy:z.5f})"
                             f" ciclos/px   ·   (u, v) = ({u:z.3f}, {v:z.3f})   ·   "
                             "Ángulo horario desde +x")
        self.status.setText("Calculando la respuesta…")
        args = self.analysis, self.method, topic, f, angle, sigma
        self.worker.submit(jobs.orientation, args, self._receive)

    def _receive(self, data):
        self.data = data
        band = data.gain is not None
        self.cancel.hide()
        self.stack.setCurrentIndex(0)
        labels = (("Entrada", "Ganancia de paso · continua en el centro",
                   "Paso · 128 + 4 × respuesta", "Rechazo · entrada − paso") if band else
                  ("Entrada", "Parte real · 128 + 4 × Re", "Parte imaginaria · 128 + 4 × Im",
                   "Magnitud · 4 × |Gabor|"))
        for i, array in enumerate((self.analysis.plane, *data.images)):
            self.titles[i].setText(labels[i])
            self.images[i].setAccessibleName(labels[i])
            try:
                self.images[i].set_image(to_qimage(array))
            except (ValueError, MemoryError):
                self.clear("No se pudo mostrar la imagen. Prueba una región menor.")
                return
        self.promote.setEnabled(band and self.can_chain)
        self.status.setText(f"RMS de {'paso' if band else 'Gabor'} {data.rms:.5g}   ·   "
                            f"Máximo {data.peak:.5g}   ·   Valores antes de amplificar y redondear")
        self._select(0, *self.pixel)

    def _select(self, index, x, y):
        if self.data is None:
            return
        if not self._spatial(index):
            h, w = self.analysis.plane.shape
            u, v = frequency_index(x, w, True), frequency_index(y, h, True)
            gain = self.data.gain[v, u]
            self.images[1].select_pixel(x, y)
            self.readout.setText(f"(u, v) = ({signed_frequency(u, w)}, {signed_frequency(v, h)})"
                                 f"   ·   Paso {gain:.6g}   ·   Rechazo {1-gain:.6g}"
                                 f"   ·   |F| {abs(self.analysis.coefficients[v, u]):.6g}")
            return
        self.pixel = x, y
        for i, image in enumerate(self.images):
            if self._spatial(i):
                image.select_pixel(x, y)
        z = complex(self.data.response[y, x])
        value = int(self.analysis.plane[y, x])
        if self.data.gain is not None:
            detail = f"Paso {z.real:+.6g}   ·   Rechazo {value-z.real:.6g}"
        else:
            detail = f"Real {z.real:+.6g}   ·   Imaginaria {z.imag:+.6g}   ·   Magnitud {abs(z):.6g}"
        self.readout.setText(f"({x}, {y})   ·   Entrada {value}   ·   {detail}")

    def _use(self):
        if self.data is not None and self.promote.isEnabled():
            self.chosen = self.data.images[-1]
            self.accept()
