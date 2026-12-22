"""Comparación de filtrado circular y multiplicación en frecuencia."""

from math import hypot

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QImage
from PyQt6.QtWidgets import (
    QComboBox, QDialog, QDoubleSpinBox, QGridLayout, QHBoxLayout, QLabel,
    QProgressBar, QPushButton, QSpinBox, QVBoxLayout, QWidget,
)

from image_processing.adapters import jobs
from image_processing.adapters.images import to_qimage
from image_processing.app.canvas import canvas_pair
from image_processing.app.filter_detail import FilterDetail
from image_processing.lab.filtering import FAMILIES, SPATIAL, Filter
from image_processing.operations.neighborhood import WINDOW_SIZES
from image_processing.operations.spectrum import frequency_index, signed_frequency


class FilterDialog(QDialog):
    def __init__(self, analysis, method, channel, worker, can_chain, parent):
        super().__init__(parent)
        self.setWindowTitle("Visión I · Filtrado espacial y frecuencial")
        self.resize(1180, 850)
        self.analysis = analysis
        self.method = method
        self.worker = worker
        self.can_chain = can_chain
        self.data = self.chosen = None
        h, w = analysis.plane.shape
        self.x, self.y = w // 2, h // 2
        self.u = self.v = 0
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(10)
        top = QHBoxLayout()
        top.addWidget(QLabel("Filtrado", objectName="brand"))
        top.addWidget(QLabel(f"{channel}   ·   {w} × {h}   ·   {method.upper()}   ·   Borde periódico",
                             objectName="muted"))
        top.addStretch()
        self.compare = QPushButton("Comparar con espacial", checkable=True)
        self.compare.clicked.connect(self._reference)
        top.addWidget(self.compare)
        fit = QPushButton("Ajustar")
        fit.clicked.connect(self._fit)
        top.addWidget(fit)
        layout.addLayout(top)
        layout.addLayout(self._toolbar())
        body = QHBoxLayout()
        layout.addLayout(body, 1)
        grid = QGridLayout()
        grid.setSpacing(9)
        body.addLayout(grid, 1)
        self.first = QLabel("Entrada", objectName="heading")
        self.last = QLabel("Salida frecuencial", objectName="heading")
        self.reference, self.output = canvas_pair(grid, 0, self.first, self.last, self._pixel)
        self.mask, self.spectrum = canvas_pair(
            grid, 1, "Respuesta  ·  |H|", "Espectro filtrado  ·  log(1 + |G|)", self._frequency,
        )
        self.source = to_qimage(analysis.plane)
        self.reference.set_image(self.source)
        body.addWidget(self._inspector())
        bottom = QHBoxLayout()
        self.progress = QProgressBar()
        self.progress.setRange(0, 0)
        self.progress.setMaximumWidth(110)
        bottom.addWidget(self.progress)
        self.status = QLabel(objectName="muted")
        self.status.setWordWrap(True)
        bottom.addWidget(self.status, 1)
        self.promote = QPushButton("Usar vista de 8 bits como entrada")
        self.promote.setAutoDefault(False)
        self.promote.clicked.connect(self._promote)
        self.promote.setVisible(can_chain)
        bottom.addWidget(self.promote)
        back = QPushButton("Volver a Fourier")
        back.clicked.connect(self.reject)
        bottom.addWidget(back)
        layout.addLayout(bottom)
        self._change()

    def _toolbar(self):
        row = QHBoxLayout()
        self.family, self.band, self.size = QComboBox(), QComboBox(), QComboBox()
        for key, label in FAMILIES.items():
            self.family.addItem(label, key)
        self.band.addItem("Pasa bajas", False)
        self.band.addItem("Pasa altas", True)
        for n in WINDOW_SIZES:
            self.size.addItem(f"{n} × {n}", n)
        self.size.setCurrentIndex(self.size.findData(5))
        self.cutoff = QDoubleSpinBox()
        self.cutoff.setDecimals(3)
        self.cutoff.setRange(0.001, 0.710)
        self.cutoff.setSingleStep(0.01)
        self.cutoff.setValue(0.1)
        self.cutoff.setSuffix(" ciclos/px")
        self.cutoff.setMinimumWidth(154)
        self.order = QSpinBox()
        self.order.setRange(1, 8)
        self.order.setValue(2)
        self.order.setMinimumWidth(68)
        self.labels = {}
        for name, field in (("Filtro", self.family), ("Banda", self.band), ("Ventana", self.size),
                            ("Corte", self.cutoff), ("Orden", self.order)):
            self.labels[field] = QLabel(name)
            field.setAccessibleName(name)
            row.addWidget(self.labels[field])
            row.addWidget(field)
            if isinstance(field, QComboBox):
                field.currentIndexChanged.connect(self._change)
            else:
                field.valueChanged.connect(self._change)
        row.addStretch()
        self.cancel = QPushButton("Cancelar")
        self.cancel.clicked.connect(lambda: self.clear("Cálculo cancelado. La entrada sigue intacta."))
        self.run = QPushButton("Aplicar", objectName="primary")
        self.run.setDefault(True)
        self.run.clicked.connect(self.calculate)
        row.addWidget(self.cancel)
        row.addWidget(self.run)
        return row

    def _inspector(self):
        panel = QWidget()
        panel.setFixedWidth(260)
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(8, 0, 0, 0)
        layout.setSpacing(7)
        self.frequency, self.sample, self.metrics = (QLabel(objectName="note") for _ in range(3))
        self.detail = QPushButton("Ver cálculo de G = H · F")
        self.detail.clicked.connect(self._detail)
        for name, field in (("Frecuencia", self.frequency), ("Píxel", self.sample),
                            ("Verificación", self.metrics)):
            layout.addWidget(QLabel(name, objectName="heading"))
            field.setTextFormat(Qt.TextFormat.PlainText)
            field.setWordWrap(True)
            layout.addWidget(field)
            if field is self.frequency:
                layout.addWidget(self.detail)
        layout.addStretch()
        return panel

    def _fit(self):
        self.reference.fit_image()
        self.mask.fit_image()

    def _change(self):
        kind = self.family.currentData()
        spatial = kind in SPATIAL
        for field, visible in ((self.size, spatial), (self.cutoff, not spatial),
                               (self.order, kind == "butterworth")):
            field.setVisible(visible)
            self.labels[field].setVisible(visible)
        label = "σ" if kind == "gaussian" else "Corte"
        self.labels[self.cutoff].setText(label)
        self.cutoff.setAccessibleName(label)
        self.compare.setVisible(spatial)
        self.clear("Pulsa Aplicar para calcular con estos parámetros.")

    def _busy(self, busy):
        self.progress.setVisible(busy)
        self.run.setEnabled(not busy)
        self.cancel.setEnabled(busy)
        self.detail.setEnabled(self.data is not None)
        self.promote.setEnabled(self.can_chain and self.data is not None)
        self.compare.setEnabled(self.data is not None and self.data.spatial is not None)

    def clear(self, message):
        self.worker.discard()
        self.data = None
        self.compare.setChecked(False)
        self._reference()
        for view in (self.output, self.mask, self.spectrum):
            view.set_image(QImage())
        for label in (self.frequency, self.metrics):
            label.setText("—")
        self.last.setText("Salida frecuencial")
        self.status.setText(message)
        self._busy(False)

    def calculate(self):
        self.clear("Calculando la respuesta del filtro y la inversa…")
        self._busy(True)
        spec = Filter(self.family.currentData(), self.band.currentData(), self.size.currentData(),
                      self.cutoff.value(), self.order.value())
        args = (self.analysis.plane, self.analysis.coefficients, self.method, spec)
        self.worker.submit(jobs.filtering, args, self._receive)

    def _receive(self, result):
        try:
            self.output.set_image(to_qimage(result.output))
            self.mask.set_image(to_qimage(result.mask))
            self.spectrum.set_image(to_qimage(result.spectrum))
            self.spatial_frame = to_qimage(result.spatial_view) if result.spatial_view is not None else None
        except (ValueError, MemoryError):
            self.clear("No se pudo mostrar el resultado. Prueba una región menor.")
            return
        self.data = result
        self._busy(False)
        self._fit()
        self._reference()
        self._show_frequency()
        offset = "   ·   Vista +128" if self.band.currentData() else ""
        self.last.setText("Salida frecuencial" + offset)
        comparison = (f"Máx. |espacial − inversa|\n{result.difference:.3e}"
                      if result.difference is not None else "Máscara radial")
        self.metrics.setText(f"{comparison}\nMáx. |Im|    {result.imaginary:.2e}")
        hint = "En altas, el cero se muestra como 128." if offset else "La vista se satura entre 0 y 255."
        if not self.can_chain:
            hint += " Para encadenar, abre Fourier desde Experimentos con la imagen completa."
        self.status.setText(hint)

    def _reference(self):
        spatial = self.compare.isChecked()
        offset = "   ·   Vista +128" if self.band.currentData() else ""
        self.first.setText("Salida espacial" + offset if spatial else "Entrada")
        self.reference.setAccessibleName(self.first.text())
        self.reference.set_image(self.spatial_frame if spatial else self.source, reset=False)
        self._pixel(self.x, self.y)

    def _pixel(self, x, y):
        self.x, self.y = x, y
        self.reference.select_pixel(x, y)
        self.output.select_pixel(x, y)
        text = f"[y, x] = [{y}, {x}]\nEntrada    {self.analysis.plane[y, x]}"
        if self.data is not None:
            if self.data.spatial is not None:
                text += f"\nEspacial    {self.data.spatial[y, x]:.6f}"
            text += (f"\nInversa    {self.data.inverse[y, x].real:.6f}"
                     f"\nVista    {self.data.output[y, x]}")
        self.sample.setText(text)

    def _frequency(self, x, y):
        h, w = self.analysis.plane.shape
        self.u = frequency_index(x, w, True)
        self.v = frequency_index(y, h, True)
        self._show_frequency()

    def _show_frequency(self):
        h, w = self.analysis.plane.shape
        u, v = self.u, self.v
        for view in (self.mask, self.spectrum):
            view.select_pixel((u + w // 2) % w, (v + h // 2) % h)
        radius = hypot(signed_frequency(u, w) / w, signed_frequency(v, h) / h)
        self.frequency.setText(
            f"(u, v) = ({u}, {v})\nRadio    {radius:.5f} ciclos/px"
            f"\nH    {self.data.response[v, u]:.6g}"
            f"\n|F|    {abs(complex(self.analysis.coefficients[v, u])):.7g}"
            f"\n|G|    {abs(complex(self.data.filtered[v, u])):.7g}"
        )

    def _detail(self):
        dialog = FilterDetail(self.analysis.coefficients, self.data.response, self.data.filtered,
                              self.u, self.v, self)
        dialog.x_spin.setValue(self.x)
        dialog.y_spin.setValue(self.y)
        dialog.exec()
        dialog.deleteLater()

    def _promote(self):
        if self.data is not None and self.can_chain:
            self.chosen = self.data.output
            self.accept()
