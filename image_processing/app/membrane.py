"""Estudio de la membrana desde el plano vigente de Fourier."""

from PyQt6.QtWidgets import (
    QDialog, QGridLayout, QHBoxLayout, QLabel, QPushButton, QStackedWidget, QVBoxLayout, QWidget,
)

from image_processing.adapters import jobs
from image_processing.adapters.images import to_qimage
from image_processing.app.canvas import ImageCanvas
from image_processing.app.membrane_examples import ProbabilityPanel, SignalPanel
from image_processing.app.signal_controls import choice, number
from image_processing.operations.spectrum import frequency_index, signed_frequency


class MembraneDialog(QDialog):
    def __init__(self, plane, x, y, channel, parent):
        super().__init__(parent)
        self.setWindowTitle("Visión I · Filtro de membrana")
        self.resize(1160, 770)
        self.plane = plane
        self.spectrum = parent.analysis.coefficients
        self.method = "dft" if parent.method.currentData() == "dft" else "fft"
        self.worker = parent.worker
        self.pixel = x, y
        h, w = plane.shape
        self.frequency = w//2, h//2
        self.can_chain = parent.experimenting and plane.shape == parent.image.shape[:2]
        self.data = self.chosen = self.computed_weight = None
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 14, 16, 14)
        head = QHBoxLayout()
        head.addWidget(QLabel("Membrana 9E", objectName="brand"))
        self.mode = choice("Estudio", (("image", "Imagen y energía"), ("signal", "Señal y bordes"),
                                       ("probability", "Probabilidad, ML y MAP")))
        head.addWidget(self.mode)
        head.addStretch()
        head.addWidget(QLabel(f"{channel}   ·   {w} × {h} px   ·   {self.method.upper()}",
                              objectName="muted"))
        back = QPushButton("Volver a Fourier")
        back.setAutoDefault(False)
        back.clicked.connect(self.reject)
        head.addWidget(back)
        layout.addLayout(head)
        self.controls = QWidget()
        row = QHBoxLayout(self.controls)
        row.setContentsMargins(0, 0, 0, 0)
        row.addWidget(QLabel("Regularización λ"))
        self.weight = number("Peso de suavidad", 0, 1000, 1, .1)
        self.weight.setDecimals(4)
        row.addWidget(self.weight)
        for value in (0, .1, 1, 10, 1000):
            button = QPushButton(f"{value:g}")
            button.setAutoDefault(False)
            button.clicked.connect(lambda checked, v=value: self.weight.setValue(v))
            row.addWidget(button)
        row.addStretch()
        self.zoom = QWidget()
        zoom = QHBoxLayout(self.zoom)
        zoom.setContentsMargins(0, 0, 0, 0)
        for label, action in (("−", "zoom_out"), ("+", "zoom_in"), ("Ajustar", "fit_image")):
            button = QPushButton(label)
            button.setAutoDefault(False)
            button.clicked.connect(lambda checked, name=action: getattr(self.frames[0], name)())
            zoom.addWidget(button)
        row.addWidget(self.zoom)
        layout.addWidget(self.controls)
        self.pages = QStackedWidget()
        self.signal = SignalPanel(plane)
        self.probability = ProbabilityPanel()
        self.pages.addWidget(self._images())
        self.pages.addWidget(self.signal)
        self.pages.addWidget(self.probability)
        layout.addWidget(self.pages, 1)
        self.mode.currentIndexChanged.connect(self._show_study)
        self.weight.valueChanged.connect(self._show_study)
        self._show_study()

    def _images(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        self.summary = QLabel(objectName="note", wordWrap=True)
        layout.addWidget(self.summary)
        self.stack = QStackedWidget()
        view = QWidget()
        body = QHBoxLayout(view)
        body.setContentsMargins(0, 0, 0, 0)
        grid = QGridLayout()
        self.frames = [ImageCanvas() for _ in range(4)]
        labels = ("Entrada g", "Solución f", "Cambio |f − g| ×4", "Ganancia H · Centro en (0, 0)")
        for i, frame in enumerate(self.frames):
            frame.setAccessibleName(labels[i])
            grid.addWidget(QLabel(labels[i], objectName="heading"), 2*(i//2), i%2)
            grid.addWidget(frame, 2*(i//2)+1, i%2)
            grid.setRowStretch(2*(i//2)+1, 1)
            grid.setColumnStretch(i%2, 1)
            frame.pixelSelected.connect(self._frequency if i == 3 else self._pixel)
            if i < 3:
                for other in self.frames[:3]:
                    if other is not frame:
                        frame.viewportChanged.connect(other.sync_viewport)
        body.addLayout(grid, 1)
        details = QWidget()
        details.setFixedWidth(285)
        column = QVBoxLayout(details)
        self.energy, self.sample, self.gain = (QLabel(objectName="note", wordWrap=True)
                                                for _ in range(3))
        for title, label in (("Energía · U = D + λS", self.energy),
                             ("Píxel y residuo espacial", self.sample),
                             ("Frecuencia en ciclos por eje", self.gain)):
            column.addWidget(QLabel(title, objectName="heading"))
            column.addWidget(label)
        column.addStretch()
        body.addWidget(details)
        self.stack.addWidget(view)
        self.stack.addWidget(QWidget())
        layout.addWidget(self.stack, 1)
        footer = QHBoxLayout()
        footer.addWidget(QLabel("Borde periódico. La energía y el residuo se miden antes de redondear.",
                                objectName="muted", wordWrap=True), 1)
        self.cancel = QPushButton("Cancelar")
        self.cancel.clicked.connect(lambda: self.clear("Cálculo cancelado."))
        self.retry = QPushButton("Reintentar")
        self.retry.clicked.connect(self._calculate)
        self.promote = QPushButton("Usar solución como entrada", objectName="primary")
        self.promote.setVisible(self.can_chain)
        self.promote.clicked.connect(self._use)
        for button in (self.cancel, self.retry, self.promote):
            button.setAutoDefault(False)
            footer.addWidget(button)
        layout.addLayout(footer)
        return page

    def _show_study(self):
        mode = self.mode.currentData()
        self.pages.setCurrentIndex(self.mode.currentIndex())
        self.controls.setVisible(mode != "probability")
        self.zoom.setVisible(mode == "image")
        if mode != "image":
            self.worker.discard()
            self.promote.setEnabled(False)
            if mode == "signal":
                self.signal.set_weight(self.weight.value())
        elif self.data is not None and self.computed_weight == self.weight.value():
            self.promote.setEnabled(self.can_chain)
        else:
            self._calculate()

    def clear(self, message):
        self.worker.discard()
        self.data = self.computed_weight = None
        self.promote.setEnabled(False)
        self.stack.setCurrentIndex(1)
        self.summary.setText(message)
        self.cancel.hide()
        self.retry.show()

    def _calculate(self):
        self.clear("Filtrando el espectro y comprobando la ecuación espacial…")
        self.retry.hide()
        self.cancel.show()
        args = self.plane, self.spectrum, self.weight.value(), self.method
        self.worker.submit(jobs.membrane, args, self._receive)

    def _receive(self, data):
        try:
            for frame, array in zip(self.frames, (self.plane, data.image, data.difference, data.response)):
                frame.set_image(to_qimage(array), reset=False)
        except (ValueError, MemoryError):
            self.clear("No se pudo mostrar el plano. Prueba con una región menor.")
            return
        self.data = data
        self.computed_weight = self.weight.value()
        self.cancel.hide()
        self.stack.setCurrentIndex(0)
        r = data.solution
        self.summary.setText(f"U(g) {r.initial.total:.6g} → U(f) {r.final.total:.6g}   ·   "
                             f"Cambio RMS {data.rms_change:.5g}   ·   "
                             f"Residuo máximo {r.max_residual:.3g}   ·   "
                             f"Parte imaginaria máxima {r.max_imaginary:.3g}")
        self.energy.setText(f"Fidelidad D   {r.final.fidelity:.7g}\n"
                            f"Rugosidad S   {r.final.roughness:.7g}\n"
                            f"Peso λS   {self.computed_weight*r.final.roughness:.7g}\n"
                            f"Rugosidad inicial   {r.initial.roughness:.7g}")
        self._pixel(*self.pixel)
        self._frequency(*self.frequency)
        self.promote.setEnabled(self.can_chain)

    def _pixel(self, x, y):
        if self.data is None:
            return
        self.pixel = x, y
        for frame in self.frames[:3]:
            frame.select_pixel(x, y)
        r = self.data.solution
        self.sample.setText(f"({x}, {y})   ·   g = {self.plane[y, x]}\nf = {r.values[y, x]:.8g}\n"
                            f"f + λLf − g = {r.residual[y, x]:+.4g}")

    def _frequency(self, x, y):
        if self.data is None:
            return
        self.frequency = x, y
        self.frames[3].select_pixel(x, y)
        h, w = self.plane.shape
        u, v = frequency_index(x, w, True), frequency_index(y, h, True)
        gain = self.data.solution.gain[v, u]
        self.gain.setText(f"(u, v) = ({signed_frequency(u,w)}, {signed_frequency(v,h)})\n"
                          f"H = {gain:.8g}   ·   Blanco = 1\n|G| = {abs(self.spectrum[v,u]):.7g}")

    def _use(self):
        if self.data is not None and self.promote.isEnabled() and self.mode.currentData() == "image":
            self.chosen = self.data.image
            self.accept()
