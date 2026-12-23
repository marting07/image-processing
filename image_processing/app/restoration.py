"""Experimento de Wiener desde el plano de Fourier de la sesión activa."""

from functools import partial
from math import isinf

from PyQt6.QtWidgets import (
    QDialog, QGridLayout, QHBoxLayout, QLabel, QPushButton, QStackedWidget,
    QVBoxLayout, QWidget,
)

from image_processing.adapters import jobs
from image_processing.adapters.images import to_qimage
from image_processing.app.canvas import ImageCanvas
from image_processing.app.signal_controls import choice, number
from image_processing.operations.neighborhood import WINDOW_SIZES
from image_processing.operations.spectrum import frequency_index, signed_frequency


def _metrics(evaluation):
    psnr = "∞" if isinf(evaluation.psnr) else f"{evaluation.psnr:.2f}"
    return (f"RMSE {evaluation.rmse:.5g}   ·   PSNR {psnr} dB\n"
            f"Error máximo {evaluation.maximum:.5g}")


class RestorationDialog(QDialog):
    def __init__(self, plane, x, y, channel, parent):
        super().__init__(parent)
        self.setWindowTitle("Visión I · Restauración con Wiener")
        self.resize(1160, 735)
        self.plane = plane
        self.method = "dft" if parent.method.currentData() == "dft" else "fft"
        self.worker = parent.worker
        self.pixel = x, y
        self.frequency = plane.shape[1] // 2, plane.shape[0] // 2
        self.can_chain = parent.experimenting and plane.shape == parent.image.shape[:2]
        self.experiment = self.data = self.chosen = None
        self._spectral = False
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 14, 16, 14)
        top = QHBoxLayout()
        top.addWidget(QLabel("Wiener 9C", objectName="brand"))
        self.mode = choice("Vista", (("image", "Restauración"), ("error", "Errores absolutos ×4"),
                                     ("gain", "Respuestas en frecuencia")))
        top.addWidget(self.mode)
        top.addStretch()
        h, w = plane.shape
        top.addWidget(QLabel(f"{channel}   ·   {w} × {h} px   ·   {self.method.upper()}   ·   "
                             "Borde periódico", objectName="muted"))
        back = QPushButton("Volver a Fourier")
        back.setAutoDefault(False)
        back.clicked.connect(self.reject)
        top.addWidget(back)
        layout.addLayout(top)
        layout.addLayout(self._controls())
        self.summary = QLabel(objectName="note", wordWrap=True)
        layout.addWidget(self.summary)
        self.stack = QStackedWidget()
        self.stack.addWidget(self._panels())
        self.stack.addWidget(QWidget())
        layout.addWidget(self.stack, 1)
        self.readout = QLabel(objectName="note", wordWrap=True)
        layout.addWidget(self.readout)
        footer = QHBoxLayout()
        self.status = QLabel(objectName="muted", wordWrap=True)
        footer.addWidget(self.status, 1)
        self.cancel = QPushButton("Cancelar")
        self.cancel.clicked.connect(lambda: self.clear("Cálculo cancelado."))
        self.retry = QPushButton("Reintentar")
        self.retry.clicked.connect(self._restore)
        self.promote = QPushButton("Usar restauración como entrada")
        self.promote.setVisible(self.can_chain)
        self.promote.clicked.connect(self._use)
        for button in (self.cancel, self.retry, self.promote):
            button.setAutoDefault(False)
            footer.addWidget(button)
        layout.addLayout(footer)
        self.mode.currentIndexChanged.connect(self._paint)
        self._prepare()

    def _controls(self):
        rows = QVBoxLayout()
        first = QHBoxLayout()
        self.kind = choice("Desenfoque", (("binomial", "Binomial"), ("mean", "Media")))
        self.size = choice("Ventana", [(n, f"{n} × {n}") for n in WINDOW_SIZES])
        self.size.setCurrentIndex(self.size.findData(5))
        self.sigma = number("Desviación del ruido", 0, 50, 2, .5)
        self.seed = number("Semilla", 0, 999999, 76)
        for title, field in (("Desenfoque", self.kind), ("Ventana", self.size),
                             ("Ruido σ", self.sigma), ("Semilla", self.seed)):
            first.addWidget(QLabel(title))
            first.addWidget(field)
            first.addSpacing(8)
        for box in (self.kind, self.size):
            box.currentIndexChanged.connect(self._prepare)
        for spin in (self.sigma, self.seed):
            spin.valueChanged.connect(self._prepare)
        first.addStretch()
        for label, action in (("−", "zoom_out"), ("+", "zoom_in"), ("Ajustar", "fit_image")):
            control = QPushButton(label)
            control.setAutoDefault(False)
            control.clicked.connect(lambda checked, name=action: getattr(self.images[0], name)())
            first.addWidget(control)
        rows.addLayout(first)
        second = QHBoxLayout()
        second.addWidget(QLabel("Regularización"))
        self.operator = choice("Operador", (("laplacian", "Laplaciano · 7.41"),
                                            ("constant", "Constante · 7.42")))
        second.addWidget(self.operator)
        self.symbol = QLabel()
        second.addWidget(self.symbol)
        self.strength = number("Intensidad de regularización", 0, 1, .01, .001)
        self.strength.setDecimals(6)
        second.addWidget(self.strength)
        for value in (0, .001, .01, .1):
            button = QPushButton(f"{value:g}" if value else "Inversa protegida")
            button.setAutoDefault(False)
            button.clicked.connect(partial(self.strength.setValue, value))
            second.addWidget(button)
        second.addStretch()
        self.operator.currentIndexChanged.connect(self._restore)
        self.strength.valueChanged.connect(self._restore)
        rows.addLayout(second)
        return rows

    def _panels(self):
        page = QWidget()
        grid = QGridLayout(page)
        grid.setContentsMargins(0, 0, 0, 0)
        grid.setHorizontalSpacing(12)
        self.images = [ImageCanvas() for _ in range(3)]
        self.titles, self.notes = [], []
        for i, image in enumerate(self.images):
            self.titles.append(QLabel(objectName="heading"))
            self.notes.append(QLabel(wordWrap=True))
            grid.addWidget(self.titles[i], 0, i)
            grid.addWidget(image, 1, i)
            grid.addWidget(self.notes[i], 2, i)
            grid.setColumnStretch(i, 1)
            image.pixelSelected.connect(self._select)
            for other in self.images:
                if other is not image:
                    image.viewportChanged.connect(other.sync_viewport)
        grid.setRowStretch(1, 1)
        return page

    def clear(self, message):
        self.worker.discard()
        self.data = None
        self.stack.setCurrentIndex(1)
        self.promote.setEnabled(False)
        self.summary.setText(message)
        self.status.clear()
        self.readout.clear()
        self.cancel.hide()
        self.retry.show()

    def _prepare(self):
        self.experiment = None
        self._restore()

    def _restore(self):
        self.symbol.setText("β" if self.operator.currentData() == "laplacian" else "γ")
        self.clear("Preparando la imagen degradada…" if self.experiment is None else
                   "Restaurando la misma observación…")
        self.retry.hide()
        self.cancel.show()
        if self.experiment is None:
            args = (self.plane, self.method, self.kind.currentData(), self.size.currentData(),
                    self.sigma.value(), self.seed.value())
            self.worker.submit(jobs.prepare_restoration, args, self._prepared)
        else:
            self._prepared(self.experiment)

    def _prepared(self, experiment):
        self.experiment = experiment
        self.summary.setText("Calculando la ganancia y la inversa…")
        args = experiment, self.strength.value(), self.operator.currentData()
        self.worker.submit(jobs.restore_image, args, self._receive)

    def _receive(self, result):
        self.data = result
        self.cancel.hide()
        self.stack.setCurrentIndex(0)
        before, after = self.experiment.baseline.rmse, result.evaluation.rmse
        change = f"{before:.5g} → {after:.5g}"
        self.summary.setText(f"RMSE {change}   ·   Ganancia máxima {result.gain_max:.5g}   ·   "
                             f"Denominadores protegidos {result.blocked} de {self.plane.size}")
        self.status.setText("La inversa puede amplificar el ruido incluso con protección." if
                            self.strength.value() == 0 else
                            "La estimación usa la imagen degradada. La referencia permite medir el error.")
        self._paint()

    def _paint(self):
        if self.data is None:
            return
        mode = self.mode.currentData()
        spectral = mode == "gain"
        if spectral:
            titles = ("Desenfoque |H|", "Operador |L|", "Ganancia de Wiener |G|")
            divisor = 1 if self.data.penalty is None else 8
            notes = ("Blanco = 1", f"Blanco = {divisor}", f"Blanco = {self.data.gain_max:.5g}")
            arrays = self.data.frequency_maps
        else:
            before, after = self.experiment.baseline, self.data.evaluation
            notes = ("Errores calculados en doble precisión, antes de redondear.",
                     _metrics(before), _metrics(after))
            if mode == "image":
                titles = ("Referencia", "Degradada", "Restaurada")
                arrays = self.plane, before.image, after.image
            else:
                titles = ("Referencia", "Error de entrada ×4", "Error de salida ×4")
                arrays = self.plane, before.error, after.error
        for i, array in enumerate(arrays):
            self.images[i].setAccessibleName(titles[i])
            self.titles[i].setText(titles[i])
            self.notes[i].setText(notes[i])
            try:
                self.images[i].set_image(to_qimage(array), reset=self._spectral != spectral)
            except (ValueError, MemoryError):
                self.clear("No se pudo mostrar el plano. Prueba una región menor.")
                return
        self._spectral = spectral
        self._select(*(self.frequency if spectral else self.pixel))
        self.promote.setEnabled(self.can_chain and mode == "image")

    def _select(self, x, y):
        if self.data is None:
            return
        for image in self.images:
            image.select_pixel(x, y)
        if self._spectral:
            self.frequency = x, y
            h, w = self.plane.shape
            u, v = frequency_index(x, w, True), frequency_index(y, h, True)
            transfer = float(self.experiment.transfer[v, u])
            penalty = 1.0 if self.data.penalty is None else float(self.data.penalty[v, u])
            denom = transfer**2 + self.strength.value() * penalty**2
            gain = self.data.gain[v, u].real
            text = (f"(u, v) = ({signed_frequency(u,w)}, {signed_frequency(v,h)})   ·   "
                    f"H {transfer:+.6g}   ·   L {penalty:.6g}   ·   Denominador {denom:.6g}"
                    f"   ·   G {gain:+.6g}   ·   |Y| {abs(self.experiment.spectrum[v,u]):.6g}")
        else:
            self.pixel = x, y
            observed = self.experiment.observed[y, x]
            restored = self.data.restored[y, x].real
            text = (f"({x}, {y})   ·   Referencia {self.plane[y, x]}   ·   "
                    f"Degradada {observed:.5f}   ·   Restaurada {restored:.5f}")
        self.readout.setText(text)

    def _use(self):
        if self.data is not None and self.promote.isEnabled():
            self.chosen = self.data.evaluation.image
            self.accept()
