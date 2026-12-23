"""Análisis de la entrada activa con planos espaciales y espectrales sincronizados."""

from math import atan2

from PyQt6.QtCore import QSignalBlocker, Qt
from PyQt6.QtGui import QImage
from PyQt6.QtWidgets import (
    QComboBox, QDialog, QGridLayout, QHBoxLayout, QLabel, QProgressBar, QPushButton, QSpinBox, QVBoxLayout, QWidget,
)

from image_processing.adapters import jobs
from image_processing.adapters.images import to_qimage
from image_processing.app.canvas import canvas_pair
from image_processing.app.cosine import CosineDialog
from image_processing.app.filtering import FilterDialog
from image_processing.app.fourier_detail import FourierDetail
from image_processing.app.fourier_study import FourierStudy
from image_processing.app.membrane import MembraneDialog
from image_processing.app.orientation import OrientationDialog
from image_processing.app.restoration import RestorationDialog
from image_processing.app.sampling import SamplingDialog
from image_processing.app.wavelets import WaveletDialog
from image_processing.lab.fourier import center_region, regions
from image_processing.operations.spectrum import frequency_index, signed_frequency


class FourierDialog(QDialog):
    def __init__(self, image, worker, source, parent, *, experimenting=False):
        super().__init__(parent)
        self.setWindowTitle("Visión I · Transformada de Fourier")
        self.resize(1160, 820)
        self.experimenting = experimenting
        self.study = None
        self.filter_dialog = None
        self.chosen = None
        self.image = image
        self.worker = worker
        self.analysis = None
        self.u = self.v = 0
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(12)
        h, w = image.shape[:2]
        title = QHBoxLayout()
        title.addWidget(QLabel("Fourier 2D", objectName="brand"))
        title.addWidget(QLabel(f"{source}   ·   {w} × {h} px", objectName="muted"))
        title.addStretch()
        self.center = QPushButton("Centrar espectro", checkable=True, checked=True)
        self.log = QPushButton("Magnitud log", checkable=True, checked=True)
        for toggle in (self.center, self.log):
            toggle.clicked.connect(self._redraw)
            title.addWidget(toggle)
        fit = QPushButton("Ajustar")
        fit.clicked.connect(self._fit)
        title.addWidget(fit)
        self.cosine = QPushButton("Coseno 8D…")
        self.cosine.clicked.connect(lambda: self._explore(CosineDialog))
        title.addWidget(self.cosine)
        self.wavelets = QPushButton("Wavelets 8E…")
        self.wavelets.clicked.connect(lambda: self._explore(WaveletDialog))
        title.addWidget(self.wavelets)
        self.filter_button = QPushButton("Filtrado…")
        self.filter_button.setToolTip("Comparar filtros espaciales y frecuenciales en el plano actual")
        self.filter_button.clicked.connect(self._open_filter)
        title.addWidget(self.filter_button)
        layout.addLayout(title)
        layout.addLayout(self._toolbar(w, h))
        body = QHBoxLayout()
        layout.addLayout(body, 1)
        grid = QGridLayout()
        grid.setSpacing(10)
        body.addLayout(grid, 1)
        self.input_view, self.restored = canvas_pair(grid, 0, "Entrada", "Reconstrucción", self._pixel)
        self.magnitude, self.phase = canvas_pair(grid, 1, "Magnitud", "Fase  ·  −π a π", self._frequency)
        body.addWidget(self._inspector())
        bottom = QHBoxLayout()
        self.status = QLabel(objectName="muted")
        self.status.setWordWrap(True)
        self.progress = QProgressBar()
        self.progress.setRange(0, 0)
        self.progress.setMaximumWidth(140)
        self.progress.setAccessibleName("Procesando")
        bottom.addWidget(self.progress)
        bottom.addWidget(self.status, 1)
        close = QPushButton("Volver")
        close.clicked.connect(self.reject)
        self.bands = QPushButton("Bandas 9B…")
        self.bands.clicked.connect(lambda: self._explore(OrientationDialog))
        bottom.addWidget(self.bands)
        self.wiener = QPushButton("Wiener 9C…")
        self.wiener.clicked.connect(lambda: self._explore(RestorationDialog))
        bottom.addWidget(self.wiener)
        self.membrane = QPushButton("Membrana 9E…")
        self.membrane.clicked.connect(lambda: self._explore(MembraneDialog))
        bottom.addWidget(self.membrane)
        bottom.addWidget(close)
        layout.addLayout(bottom)
        self.channel.currentIndexChanged.connect(self._change)
        self.region.currentIndexChanged.connect(self._change)
        self.method.currentIndexChanged.connect(self._change)
        self._change()

    def _toolbar(self, width, height):
        row = QHBoxLayout()
        self.channel, self.region, self.method = QComboBox(), QComboBox(), QComboBox()
        self.channel.addItem("Gris", "gray")
        if self.image.ndim == 3:
            for name, key in (("Rojo", "r"), ("Verde", "g"), ("Azul", "b")):
                self.channel.addItem(name, key)
        for w, h in regions(width, height):
            kind = "Completa" if (w, h) == (width, height) else "Centro"
            self.region.addItem(f"{kind} · {w} × {h}", (w, h))
        self.method.addItem("FFT radix 2", "fft")
        self.method.addItem("DFT directa", "dft")
        self.method.addItem("Comparar DFT y FFT", "compare")
        for label, combo in (("Plano", self.channel), ("Región", self.region), ("Método", self.method)):
            combo.setAccessibleName(label)
            row.addWidget(QLabel(label))
            row.addWidget(combo)
            row.addSpacing(5)
        row.addStretch()
        self.cancel = QPushButton("Cancelar")
        self.cancel.clicked.connect(lambda: self.clear("Cálculo cancelado. Se conserva la entrada."))
        self.run = QPushButton("Calcular", objectName="primary")
        self.run.clicked.connect(self.calculate)
        row.addWidget(self.cancel)
        row.addWidget(self.run)
        return row

    def _inspector(self):
        panel = QWidget()
        panel.setFixedWidth(263)
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(8, 0, 0, 0)
        layout.setSpacing(7)
        self.u_spin, self.v_spin = QSpinBox(), QSpinBox()
        indices = QHBoxLayout()
        for name, spin in (("u", self.u_spin), ("v", self.v_spin)):
            spin.setKeyboardTracking(False)
            spin.setAccessibleName(f"Índice natural {name}")
            spin.valueChanged.connect(self._choose_frequency)
            indices.addWidget(QLabel(name))
            indices.addWidget(spin, 1)
        self.frequency = QLabel(objectName="note")
        self.detail = QPushButton("Ver cálculo de F(u, v)")
        self.detail.clicked.connect(self._detail)
        self.sample = QLabel(objectName="note")
        self.metrics = QLabel(objectName="note")
        for label, field in (("Coeficiente", self.frequency), ("Píxel", self.sample),
                             ("Verificación", self.metrics)):
            layout.addWidget(QLabel(label, objectName="heading"))
            if field is self.frequency:
                layout.addLayout(indices)
            field.setTextFormat(Qt.TextFormat.PlainText)
            field.setWordWrap(True)
            layout.addWidget(field)
            if field is self.frequency:
                layout.addWidget(self.detail)
        layout.addStretch()
        self.explore = QPushButton("Explorar 8B…")
        self.explore.clicked.connect(lambda: self._explore(FourierStudy))
        self.sampling = QPushButton("Muestreo 8C…")
        self.sampling.clicked.connect(lambda: self._explore(SamplingDialog))
        layout.addWidget(self.explore)
        layout.addWidget(self.sampling)
        return panel

    def _fit(self):
        self.input_view.fit_image()
        self.magnitude.fit_image()

    def _busy(self, busy):
        self.progress.setVisible(busy)
        self.cancel.setEnabled(busy)
        self.run.setEnabled(not busy)
        for control in (self.explore, self.sampling, self.cosine, self.wavelets, self.bands,
                        self.wiener, self.membrane, self.filter_button):
            control.setEnabled(not busy and self.analysis is not None)
        for control in (self.center, self.log, self.detail, self.u_spin, self.v_spin):
            control.setEnabled(not busy and self.analysis is not None)

    def clear(self, message):
        self.worker.discard()
        self.analysis = None
        with QSignalBlocker(self.u_spin), QSignalBlocker(self.v_spin):
            self.u_spin.setValue(0)
            self.v_spin.setValue(0)
        for view in (self.input_view, self.restored, self.magnitude, self.phase):
            view.set_image(QImage())
        for field in (self.frequency, self.sample, self.metrics):
            field.setText("—")
        self.status.setText(message)
        self._busy(False)

    def _change(self):
        valid = self.region.currentIndex() >= 0
        self.run.setVisible(valid)
        if not valid:
            self.clear("Selecciona una región.")
            return
        w, h = self.region.currentData()
        compatible = not (w & (w - 1) or h & (h - 1))
        for index in (0, 2):
            self.method.model().item(index).setEnabled(compatible)
        if not compatible:
            self.method.setCurrentIndex(1)
        self.clear("Pulsa Calcular para analizar la región seleccionada." if compatible else
                    "La FFT requiere potencias de dos en ambos ejes. Usa DFT directa o elige otra región.")

    def calculate(self):
        slow = self.method.currentData() != "fft" and max(self.region.currentData()) > 128
        self.clear("Calculando con DFT directa. Puede tardar varios segundos…"
                   if slow else "Calculando transformada e inversa…")
        self._busy(True)
        region = center_region(self.image, self.region.currentData())
        args = (region, self.channel.currentData(), self.method.currentData(),
                self.center.isChecked(), self.log.isChecked())
        self.worker.submit(jobs.fourier, args, self._receive)

    def _receive(self, response):
        result, views = response
        self.analysis = result
        self.u = self.v = 0
        try:
            self.input_view.set_image(to_qimage(result.plane))
            self.restored.set_image(to_qimage(result.restored))
        except (ValueError, MemoryError):
            self.clear("No se pudo mostrar el plano. Prueba una región menor.")
            return
        h, w = result.plane.shape
        self._pixel(w // 2, h // 2)
        algorithm = "DFT" if self.method.currentData() == "dft" else "FFT"
        timing = f"{algorithm} directa    {result.seconds * 1000:.2f} ms"
        if result.difference is not None:
            timing += (f"\nDFT directa    {result.direct_seconds * 1000:.2f} ms"
                       f"\nMáx. |DFT − FFT|    {result.difference:.2e}")
        self.metrics.setText(
            f"{timing}\n\nError máx.    {result.maximum:.2e}\nRMSE    {result.rmse:.2e}"
        )
        self._show_views(views)

    def _redraw(self):
        self._busy(True)
        self.status.setText("Actualizando las vistas del espectro…")
        args = (self.analysis.coefficients, self.center.isChecked(), self.log.isChecked())
        self.worker.submit(jobs.fourier_views, args, self._show_views)

    def _show_views(self, views):
        try:
            for view, data in zip((self.magnitude, self.phase), views, strict=True):
                view.set_image(to_qimage(data))
        except (ValueError, MemoryError):
            self.clear("No se pudo mostrar el espectro. Prueba una región menor.")
            return
        self._busy(False)
        self._show_frequency()
        self.status.setText("Selecciona una frecuencia o un píxel. Los errores se miden antes de redondear.")

    def _pixel(self, x, y):
        for view in (self.input_view, self.restored):
            view.select_pixel(x, y)
        self.x, self.y = x, y
        self.sample.setText(f"[y, x] = [{y}, {x}]\nEntrada    {self.analysis.plane[y, x]}"
                            f"\nInversa    {self.analysis.restored[y, x]}")

    def _frequency(self, x, y):
        if self.cancel.isEnabled():
            return
        h, w = self.analysis.plane.shape
        self.u = frequency_index(x, w, self.center.isChecked())
        self.v = frequency_index(y, h, self.center.isChecked())
        self._show_frequency()

    def _choose_frequency(self):
        self.u, self.v = self.u_spin.value(), self.v_spin.value()
        self._show_frequency()

    def _show_frequency(self):
        h, w = self.analysis.plane.shape
        u, v = self.u, self.v
        with QSignalBlocker(self.u_spin), QSignalBlocker(self.v_spin):
            self.u_spin.setRange(0, w - 1)
            self.v_spin.setRange(0, h - 1)
            self.u_spin.setValue(u)
            self.v_spin.setValue(v)
        x, y = ((u + w // 2) % w, (v + h // 2) % h) if self.center.isChecked() else (u, v)
        for view in (self.magnitude, self.phase):
            view.select_pixel(x, y)
        value = complex(self.analysis.coefficients[v, u])
        # Con muestras no negativas, la continua es una magnitud máxima.
        defined = abs(value) > 1e-12 * abs(complex(self.analysis.coefficients[0, 0]))
        angle = f"{atan2(value.imag, value.real):.5f} rad" if defined else "indefinida"
        self.frequency.setText(
            f"F({u}, {v})" + ("   ·   Continua" if not (u or v) else "")
            + f"\nCiclos    ({signed_frequency(u, w)}, {signed_frequency(v, h)})"
            f"\nReal    {value.real:.7g}\nImaginaria    {value.imag:.7g}"
            f"\nMagnitud    {abs(value):.7g}\nFase    {angle}"
        )

    def _explore(self, dialog):
        self.study = dialog(self.analysis.plane, self.x, self.y, self.channel.currentText(), self)
        self.study.finished.connect(self._finish_study)
        self.study.open()

    def _finish_study(self):
        self.worker.discard()
        self.chosen = getattr(self.study, "chosen", None)
        self.study.deleteLater()
        self.study = None
        if self.chosen is not None:
            self.accept()

    def _open_filter(self):
        method = "dft" if self.method.currentData() == "dft" else "fft"
        full = self.analysis.plane.shape == self.image.shape[:2]
        dialog = FilterDialog(self.analysis, method, self.channel.currentText(), self.worker,
                              self.experimenting and full, self)
        self.filter_dialog = dialog
        dialog.u, dialog.v = self.u, self.v
        dialog.x, dialog.y = self.x, self.y
        dialog.finished.connect(self._finish_filter)
        dialog.open()
        dialog.calculate()

    def _finish_filter(self):
        self.worker.discard()
        self.chosen = self.filter_dialog.chosen
        self.filter_dialog.deleteLater()
        self.filter_dialog = None
        if self.chosen is not None:
            self.accept()

    def done(self, result):
        if self.study is not None:
            self.study.reject()
        if self.filter_dialog is not None:
            self.filter_dialog.reject()
        super().done(result)

    def _detail(self):
        dialog = FourierDetail(self.analysis.plane, self.u, self.v,
                               complex(self.analysis.coefficients[self.v, self.u]), self)
        dialog.x_spin.setValue(self.x)
        dialog.y_spin.setValue(self.y)
        dialog.exec()
        dialog.deleteLater()
