"""Laboratorio de Lucas–Kanade sobre un par de fotogramas."""

from math import hypot
from pathlib import Path

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QImage
from PyQt6.QtWidgets import (
    QComboBox, QDialog, QDoubleSpinBox, QFileDialog, QGridLayout, QHBoxLayout,
    QLabel, QProgressBar, QPushButton, QSpinBox, QVBoxLayout, QWidget,
)

from image_processing.adapters import jobs
from image_processing.adapters.images import to_qimage
from image_processing.app.canvas import canvas_pair
from image_processing.app.flow_canvas import FlowCanvas
from image_processing.app.flow_detail import FlowDetail
from image_processing.lab.flow import Options
from image_processing.lab.pairs import region
from image_processing.operations.matrix import affine


REASONS = {"texture": "Textura insuficiente", "border": "Ventana fuera del cuadro",
           "unsteady": "Ajuste inestable"}


class FlowDialog(QDialog):
    def __init__(self, image, worker, source, parent, *, experimenting):
        first = region(image)
        super().__init__(parent)
        self.setWindowTitle("Visión I · Flujo óptico")
        self.resize(1230, 790)
        self.worker = worker
        self.image = first
        self.original_size = image.shape[:2]
        h, w = first.shape[:2]
        full = (h, w) == self.original_size
        self.can_chain = experimenting and full
        self.x, self.y = w // 2, h // 2
        self.path = self.pair = self.data = self.chosen = None

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(10)
        top = QHBoxLayout()
        top.addWidget(QLabel("Flujo óptico", objectName="brand"))
        area = "Completa" if full else "Centro"
        top.addWidget(QLabel(f"{source}   ·   {area} {w} × {h}   ·   Gris", objectName="muted"))
        top.addStretch()
        open_file = QPushButton("Abrir segundo…")
        open_file.clicked.connect(self._open)
        top.addWidget(open_file)
        self.truth = QPushButton("Campo conocido", checkable=True)
        self.background = QPushButton("Imagen", checkable=True, checked=True)
        self.rejected = QPushButton("Descartes", checkable=True)
        for button in (self.truth, self.background, self.rejected):
            button.clicked.connect(self._draw)
            top.addWidget(button)
        fit = QPushButton("Ajustar")
        fit.clicked.connect(self._fit)
        top.addWidget(fit)
        layout.addLayout(top)
        layout.addLayout(self._toolbar())

        body = QHBoxLayout()
        body.setSpacing(12)
        layout.addLayout(body, 1)
        field = QVBoxLayout()
        self.field_title = QLabel("Campo estimado", objectName="heading")
        field.addWidget(self.field_title)
        self.canvas = FlowCanvas()
        self.canvas.setAccessibleName("Campo vectorial")
        self.canvas.pixelSelected.connect(self._select)
        field.addWidget(self.canvas, 1)
        body.addLayout(field, 2)
        grid = QGridLayout()
        grid.setSpacing(8)
        self.first, self.second = canvas_pair(
            grid, 0, "Primer fotograma", "Segundo fotograma", self._select
        )
        body.addLayout(grid, 1)
        body.addWidget(self._inspector())

        row = QHBoxLayout()
        self.progress = QProgressBar()
        self.progress.setRange(0, 0)
        self.progress.setMaximumWidth(90)
        row.addWidget(self.progress)
        self.status = QLabel(objectName="muted")
        self.status.setTextFormat(Qt.TextFormat.PlainText)
        self.status.setWordWrap(True)
        row.addWidget(self.status, 1)
        self.promote = QPushButton("Usar segundo en gris como entrada")
        self.promote.setVisible(self.can_chain)
        self.promote.setAutoDefault(False)
        self.promote.clicked.connect(self._promote)
        row.addWidget(self.promote)
        back = QPushButton("Volver")
        back.clicked.connect(self.reject)
        row.addWidget(back)
        layout.addLayout(row)
        self.clear("Pulsa Estimar para calcular el campo.")

    def _toolbar(self):
        row = QHBoxLayout()
        self.simulation = QWidget()
        sim = QHBoxLayout(self.simulation)
        sim.setContentsMargins(0, 0, 0, 0)
        self.tx, self.ty, self.angle = QDoubleSpinBox(), QDoubleSpinBox(), QDoubleSpinBox()
        for label, field, initial, limit in (("Δx", self.tx, 3, 32), ("Δy", self.ty, -2, 32),
                                              ("Giro", self.angle, 1, 10)):
            sim.addWidget(QLabel(label))
            field.setAccessibleName(label)
            field.setRange(-limit, limit)
            field.setSingleStep(0.25)
            field.setSuffix("°" if field is self.angle else " px")
            field.setValue(initial)
            field.setMinimumWidth(100)
            field.valueChanged.connect(self._new_pair)
            sim.addWidget(field)
        row.addWidget(self.simulation)
        self.filename = QLabel(objectName="muted")
        self.filename.setTextFormat(Qt.TextFormat.PlainText)
        self.filename.hide()
        row.addWidget(self.filename)
        self.reset = QPushButton("Simular")
        self.reset.clicked.connect(lambda: self.set_file(None))
        self.reset.hide()
        row.addWidget(self.reset)
        row.addStretch()
        row.addWidget(QLabel("Longitud de flechas"))
        self.scale = QDoubleSpinBox()
        self.scale.setAccessibleName("Longitud de flechas")
        self.scale.setDecimals(1)
        self.scale.setRange(0.5, 10)
        self.scale.setSingleStep(0.5)
        self.scale.setValue(2)
        self.scale.setSuffix("×")
        self.scale.setMinimumWidth(85)
        self.scale.valueChanged.connect(self._draw)
        row.addWidget(self.scale)
        return row

    def _inspector(self):
        panel = QWidget()
        panel.setFixedWidth(268)
        box = QVBoxLayout(panel)
        box.setContentsMargins(4, 0, 0, 0)
        box.setSpacing(6)
        box.addWidget(QLabel("Lucas–Kanade", objectName="heading"))
        settings = QGridLayout()
        self.size = QComboBox()
        for n in range(5, 22, 2):
            self.size.addItem(f"{n} × {n}", n)
        self.size.setCurrentIndex(self.size.findData(11))
        self.size.setAccessibleName("Ventana")
        self.size.currentIndexChanged.connect(self._new_fit)
        settings.addWidget(QLabel("Ventana"), 0, 0)
        settings.addWidget(self.size, 0, 1)
        self.step, self.levels, self.iterations = QSpinBox(), QSpinBox(), QSpinBox()
        for i, (label, field, low, high, default) in enumerate((
            ("Paso de rejilla", self.step, 8, 64, 16), ("Niveles", self.levels, 1, 4, 3),
            ("Iteraciones", self.iterations, 1, 30, 12),
        ), start=1):
            field.setAccessibleName(label)
            field.setRange(low, high)
            field.setValue(default)
            field.valueChanged.connect(self._new_fit)
            settings.addWidget(QLabel(label), i, 0)
            settings.addWidget(field, i, 1)
        self.step.setSuffix(" px")
        self.iterations.setToolTip("Máximo por nivel y centro de la rejilla")
        box.addLayout(settings)
        buttons = QHBoxLayout()
        self.run = QPushButton("Estimar", objectName="primary")
        self.run.setDefault(True)
        self.run.clicked.connect(self.calculate)
        buttons.addWidget(self.run, 1)
        self.cancel = QPushButton("Cancelar")
        self.cancel.clicked.connect(lambda: self.clear("Cálculo cancelado. La entrada sigue intacta."))
        buttons.addWidget(self.cancel)
        box.addLayout(buttons)
        self.metrics = QLabel(objectName="note")
        self.sample = QLabel(objectName="note")
        for label, field in (("Campo estimado", self.metrics), ("Vector seleccionado", self.sample)):
            box.addWidget(QLabel(label, objectName="heading"))
            field.setWordWrap(True)
            box.addWidget(field)
        self.detail = QPushButton("Ver sistema e iteraciones…")
        self.detail.clicked.connect(self._detail)
        box.addWidget(self.detail)
        box.addStretch()
        return panel

    def _open(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Segundo fotograma", "", "Imágenes (*.png *.jpg *.jpeg *.PNG *.JPG *.JPEG)"
        )
        if path:
            self.set_file(path)

    def set_file(self, path):
        self.path = path
        self.simulation.setVisible(not path)
        self.filename.setVisible(bool(path))
        self.reset.setVisible(bool(path))
        self.truth.setVisible(not path)
        if path:
            name = self.filename.fontMetrics().elidedText(Path(path).name, Qt.TextElideMode.ElideMiddle, 245)
            self.filename.setText(f"Segundo    ·    {name}")
        self._new_pair()
        self.calculate()

    def _new_pair(self):
        self.pair = None
        for view in (self.first, self.second, self.canvas):
            view.set_image(QImage())
        self._new_fit()

    def _new_fit(self):
        self.clear("Pulsa Estimar para aplicar los cambios.")

    def _busy(self, busy):
        self.progress.setVisible(busy)
        self.cancel.setEnabled(busy)
        self.run.setEnabled(not busy)
        self.truth.setEnabled(self.data is not None and self.data.expected is not None)
        self.promote.setEnabled(self.can_chain and self.data is not None and self.data.valid > 0)

    def clear(self, message):
        self.worker.discard()
        self.data = self.selected = None
        self.truth.setChecked(False)
        self.detail.setEnabled(False)
        self.metrics.setText("—")
        self.sample.setText("—")
        self.status.setText(message)
        for view in (self.first, self.second, self.canvas):
            view.mark_source(None)
        self._draw()
        self._busy(False)

    def calculate(self):
        self.clear("Preparando los fotogramas…")
        self._busy(True)
        if self.pair is not None:
            self._estimate(self.pair)
            return
        h, w = self.image.shape[:2]
        truth = None if self.path else affine(
            w, h, tx=self.tx.value(), ty=self.ty.value(), angle=self.angle.value(),
        )
        args = self.image, self.original_size, truth, self.path
        self.worker.submit(jobs.motion_pair, args, self._estimate)

    def _estimate(self, pair):
        if self.pair is None:
            try:
                frame = to_qimage(pair.reference)
                self.canvas.set_image(frame)
                self.first.set_image(frame)
                self.second.set_image(to_qimage(pair.moving))
            except (MemoryError, ValueError):
                self.clear("No se pudieron presentar los fotogramas.")
                return
        self.pair = pair
        self.status.setText("Estimando desplazamientos locales de grueso a fino…")
        options = Options(self.size.currentData(), self.step.value(),
                          self.levels.value(), self.iterations.value())
        self.worker.submit(jobs.optical_flow, (pair, options), self._receive)

    def _receive(self, result):
        self.data = result
        self._busy(False)
        total = len(result.vectors)
        info = f"Válidos    {result.valid} / {total}   ·   {100*result.valid/total:.1f} %"
        if result.mean_speed is not None:
            info += f"\nMagnitud media    {result.mean_speed:.4g} px"
        if result.mean_error is not None:
            info += f"\nEPE    {result.mean_error:.4g} px  ·  {result.evaluated} puntos"
        self.metrics.setText(info)
        hint = "Amarillo · selección    Coral · descartes    La escala de las flechas solo cambia la vista."
        if not result.valid:
            hint = "Sin vectores fiables. Revisa la textura, el movimiento y los niveles."
        self.status.setText(hint)
        self._draw()
        self._select(self.x, self.y)

    def _fit(self):
        self.canvas.fit_image()
        self.first.fit_image()

    def _draw(self):
        known = self.truth.isChecked()
        self.field_title.setText("Campo conocido · simulación" if known else "Campo estimado")
        vectors = ()
        if self.data is not None:
            vectors = self.data.expected if known else self.data.vectors
        self.canvas.set_field(vectors, scale=self.scale.value(),
                              background=self.background.isChecked(), rejected=self.rejected.isChecked())

    def _select(self, x, y):
        if self.data is None:
            return
        vectors = self.data.vectors
        target = self.sender() is self.second
        if target and not self.data.valid:
            self.second.mark_source(None)
            return

        def cost(i):
            p = vectors[i]
            if target:
                return hypot(p.x + p.u - x, p.y + p.v - y) if p.status == "ok" else float("inf")
            return hypot(p.x - x, p.y - y)

        index = min(range(len(vectors)), key=cost)
        p = vectors[index]
        self.selected = p
        self.x, self.y = p.x, p.y
        self.canvas.select_pixel(p.x, p.y)
        self.first.set_window_size(self.size.currentData())
        self.second.set_window_size(self.size.currentData())
        self.first.select_pixel(p.x, p.y)
        ok = p.status == "ok"
        self.second.mark_source((p.x + p.u, p.y + p.v) if ok else None)
        text = f"(x, y) = ({p.x}, {p.y})"
        if ok:
            text += f"\nEstimado    ({p.u:+.3f}, {p.v:+.3f}) px\nRMSE    {p.rmse:.4g}"
        else:
            text += "\n" + REASONS[p.status]
        text += f"\nλ mín. / N    {p.eigen:.4g}"
        if self.data.expected is not None:
            q = self.data.expected[index]
            if q.status == "ok":
                text += f"\nSimulado    ({q.u:+.3f}, {q.v:+.3f}) px"
                if ok:
                    text += f"\nError    {hypot(p.u-q.u, p.v-q.v):.4g} px"
            else:
                text += "\nDestino fuera del cuadro"
        self.sample.setText(text)
        self.detail.setEnabled(bool(p.history))

    def _detail(self):
        dialog = FlowDetail(self.selected, self.size.currentData(), self)
        dialog.exec()
        dialog.deleteLater()

    def _promote(self):
        if self.can_chain and self.data is not None and self.data.valid > 0:
            self.chosen = self.pair.moving
            self.accept()
