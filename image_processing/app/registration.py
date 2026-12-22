"""Registro afín de una pareja simulada o dos capturas independientes."""

from pathlib import Path

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QImage, qRgb
from PyQt6.QtWidgets import (
    QComboBox, QDialog, QDoubleSpinBox, QFileDialog, QGridLayout, QHBoxLayout,
    QLabel, QProgressBar, QPushButton, QSpinBox, QVBoxLayout, QWidget,
)

from image_processing.adapters import jobs
from image_processing.adapters.images import to_qimage
from image_processing.app.canvas import canvas_pair
from image_processing.app.registration_detail import RegistrationDetail, matrix_text
from image_processing.lab.registration import region
from image_processing.operations.geometry import nearest_index
from image_processing.operations.matrix import affine, inverse, project


class RegistrationDialog(QDialog):
    def __init__(self, image, worker, source, parent, *, experimenting):
        reference = region(image)
        super().__init__(parent)
        self.setWindowTitle("Visión I · Registro paramétrico")
        self.resize(1170, 845)
        self.worker = worker
        self.original_size = image.shape[:2]
        self.image = reference
        h, w = self.image.shape[:2]
        self.x, self.y = w // 2, h // 2
        self.path = None
        self.pair = self.data = self.chosen = None
        full = (h, w) == self.original_size
        self.can_chain = experimenting and full

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(10)
        top = QHBoxLayout()
        top.addWidget(QLabel("Registro afín", objectName="brand"))
        area = "Completa" if full else "Centro"
        top.addWidget(QLabel(f"{source}   ·   Gris   ·   {area} {w} × {h}", objectName="muted"))
        top.addStretch()
        self.open_button = QPushButton("Abrir móvil…")
        self.open_button.clicked.connect(self._open_file)
        top.addWidget(self.open_button)
        self.before = QPushButton("Diferencia inicial", checkable=True)
        self.before.clicked.connect(self._difference)
        top.addWidget(self.before)
        self.amplify = QPushButton("Ampliar ×8", checkable=True)
        self.amplify.setToolTip("Multiplicar las diferencias visibles por ocho sin cambiar el RMSE")
        self.amplify.clicked.connect(self._difference)
        top.addWidget(self.amplify)
        fit = QPushButton("Ajustar")
        fit.clicked.connect(lambda: self.reference.fit_image())
        top.addWidget(fit)
        layout.addLayout(top)
        self.controls = self._simulation(w, h)
        layout.addWidget(self.controls)
        self.file_bar = QWidget()
        row = QHBoxLayout(self.file_bar)
        row.setContentsMargins(0, 0, 0, 0)
        self.filename = QLabel(objectName="value")
        self.filename.setTextFormat(Qt.TextFormat.PlainText)
        row.addWidget(self.filename, 1)
        simulate = QPushButton("Volver a simulación")
        simulate.clicked.connect(lambda: self.set_file(None))
        row.addWidget(simulate)
        self.file_bar.hide()
        layout.addWidget(self.file_bar)

        body = QHBoxLayout()
        layout.addLayout(body, 1)
        grid = QGridLayout()
        grid.setSpacing(8)
        body.addLayout(grid, 1)
        self.title = QLabel("Diferencia absoluta · Después", objectName="heading")
        self.reference, self.aligned = canvas_pair(grid, 0, "Referencia", "Alineada", self._select)
        self.moving, self.residual = canvas_pair(grid, 1, "Móvil", self.title, self._select)
        for left in (self.reference, self.aligned):
            for right in (self.moving, self.residual):
                left.viewportChanged.connect(right.sync_viewport)
                right.viewportChanged.connect(left.sync_viewport)
        body.addWidget(self._inspector())
        footer = QHBoxLayout()
        self.progress = QProgressBar()
        self.progress.setRange(0, 0)
        self.progress.setMaximumWidth(100)
        footer.addWidget(self.progress)
        self.status = QLabel(objectName="muted")
        self.status.setWordWrap(True)
        self.status.setTextFormat(Qt.TextFormat.PlainText)
        footer.addWidget(self.status, 1)
        self.promote = QPushButton("Usar alineada como entrada")
        self.promote.setVisible(self.can_chain)
        self.promote.setAutoDefault(False)
        self.promote.clicked.connect(self._promote)
        footer.addWidget(self.promote)
        back = QPushButton("Volver")
        back.clicked.connect(self.reject)
        footer.addWidget(back)
        layout.addLayout(footer)
        self.clear("Pulsa Registrar para estimar la matriz.")

    def _simulation(self, w, h):
        panel = QWidget()
        row = QHBoxLayout(panel)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(5)

        def field(name, low, high, value, unit, step):
            spin = QDoubleSpinBox()
            spin.setAccessibleName(name)
            spin.setRange(low, high)
            spin.setDecimals(2)
            spin.setSingleStep(step)
            spin.setSuffix(unit)
            spin.setValue(value)
            spin.setMinimumWidth(94)
            spin.valueChanged.connect(self._new_pair)
            row.addWidget(QLabel(name))
            row.addWidget(spin)
            return spin

        self.tx = field("Δx", -32, 32, min(5, w // 32), " px", 0.5)
        self.ty = field("Δy", -32, 32, -min(3, h // 32), " px", 0.5)
        self.angle = field("Giro", -10, 10, 1.5, "°", 0.5)
        self.sx = field("Escala X", 90, 110, 101, " %", 1)
        self.sy = field("Escala Y", 90, 110, 101, " %", 1)
        self.shear = field("Cizalla X", -10, 10, 0, "°", 0.5)
        row.addStretch()
        return panel

    def _inspector(self):
        panel = QWidget()
        panel.setFixedWidth(282)
        box = QVBoxLayout(panel)
        box.setContentsMargins(8, 0, 0, 0)
        box.setSpacing(7)
        self.method = QComboBox()
        self.method.setAccessibleName("Método")
        self.method.addItem("Levenberg–Marquardt", "lm")
        self.method.addItem("Gauss–Newton", "gn")
        self.method.currentIndexChanged.connect(self._new_fit)
        box.addWidget(self.method)
        row = QHBoxLayout()
        row.addWidget(QLabel("Iteraciones por nivel"))
        self.iterations = QSpinBox()
        self.iterations.setAccessibleName("Iteraciones por nivel")
        self.iterations.setRange(1, 100)
        self.iterations.setValue(20)
        self.iterations.valueChanged.connect(self._new_fit)
        row.addWidget(self.iterations)
        box.addLayout(row)
        buttons = QHBoxLayout()
        self.run = QPushButton("Registrar", objectName="primary")
        self.run.setDefault(True)
        self.run.clicked.connect(self.calculate)
        self.cancel = QPushButton("Cancelar")
        self.cancel.clicked.connect(lambda: self.clear("Cálculo cancelado. Se conserva la entrada."))
        buttons.addWidget(self.run, 1)
        buttons.addWidget(self.cancel)
        box.addLayout(buttons)
        self.metrics, self.matrix, self.sample = (QLabel(objectName="note") for _ in range(3))
        for heading, field in (("Error sobre el área común", self.metrics),
                               ("P  ·  Referencia → móvil", self.matrix),
                               ("Correspondencia", self.sample)):
            box.addWidget(QLabel(heading, objectName="heading"))
            field.setWordWrap(True)
            box.addWidget(field)
        self.detail = QPushButton("Ver matriz e iteraciones…")
        self.detail.clicked.connect(self._detail)
        box.addWidget(self.detail)
        box.addStretch()
        return panel

    def _open_file(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Abrir imagen móvil", "", "Imágenes (*.png *.jpg *.jpeg *.PNG *.JPG *.JPEG)"
        )
        if path:
            self.set_file(path)

    def set_file(self, path):
        self.path = path
        self.controls.setVisible(not path)
        self.file_bar.setVisible(bool(path))
        if path:
            name = self.filename.fontMetrics().elidedText(Path(path).name, Qt.TextElideMode.ElideMiddle, 460)
            self.filename.setText(f"Móvil   ·   {name}")
        self._new_pair()
        self.calculate()

    def _new_pair(self):
        self.pair = None
        self.reference.set_image(QImage())
        self.moving.set_image(QImage())
        self._new_fit()

    def _new_fit(self):
        self.clear("Pulsa Registrar para aplicar los cambios.")

    def _busy(self, busy):
        self.progress.setVisible(busy)
        self.run.setEnabled(not busy)
        self.cancel.setEnabled(busy)
        self.detail.setEnabled(self.data is not None)
        self.before.setEnabled(self.data is not None)
        self.amplify.setEnabled(self.data is not None)
        self.promote.setEnabled(self.can_chain and self.data is not None)

    def clear(self, message):
        self.worker.discard()
        self.data = None
        self.before.setChecked(False)
        self.amplify.setChecked(False)
        self.title.setText("Diferencia absoluta · Después")
        self.aligned.set_image(QImage())
        self.residual.set_image(QImage())
        for label in (self.metrics, self.matrix, self.sample):
            label.setText("—")
        self.status.setText(message)
        self._busy(False)
        if self.pair is not None:
            self.moving.select_pixel(self.x, self.y)

    def calculate(self):
        self.clear("Preparando las imágenes…")
        self._busy(True)
        if self.pair is not None:
            self._estimate(self.pair)
            return
        h, w = self.image.shape[:2]
        truth = None if self.path else affine(
            w, h, tx=self.tx.value(), ty=self.ty.value(), sx=self.sx.value() / 100,
            sy=self.sy.value() / 100, angle=self.angle.value(), shear_x=self.shear.value(),
        )
        args = self.image, self.original_size, truth, self.path
        self.worker.submit(jobs.registration_pair, args, self._estimate)

    def _estimate(self, pair):
        try:
            self.reference.set_image(to_qimage(pair.reference))
            self.moving.set_image(to_qimage(pair.moving))
        except (ValueError, MemoryError):
            self.clear("No se pudo mostrar la pareja de imágenes.")
            return
        self.pair = pair
        self.status.setText("Estimando los seis parámetros a partir de las intensidades…")
        args = pair, self.method.currentData(), self.iterations.value()
        self.worker.submit(jobs.registration_fit, args, self._receive)

    def _receive(self, result):
        c = result.comparison
        try:
            self.aligned.set_image(to_qimage(c.aligned))
            self.frames = (to_qimage(c.after), to_qimage(c.before))
        except (ValueError, MemoryError):
            self.clear("No se pudo mostrar la imagen alineada.")
            return
        self.data = result
        self._busy(False)
        extra = (f"\nMáx. en esquinas    {result.corner_error:.3f} px"
                 if result.corner_error is not None else "")
        self.metrics.setText(f"RMSE    {c.initial:.4f}  →  {c.final:.4f}\n"
                             f"{c.count} píxeles   ·   {100*c.count/c.valid.size:.1f} %{extra}")
        self.matrix.setText(matrix_text(result.fit.matrix))
        self._difference()
        self.reference.fit_image()
        self._select(self.x, self.y)
        hint = "Verifica la alineación antes de encadenar." if self.can_chain else "Solo inspección."
        if c.final > c.initial:
            hint = "El error global aumentó. Revisa la pareja."
        if result.corner_error is not None and result.corner_error > 1:
            hint = "Desvío superior a 1 px. Prueba un movimiento menor."
        self.status.setText(f"{result.fit.reason}.  {hint}  Se mide solo el área común.")

    def _difference(self):
        initial = self.before.isChecked()
        gain = self.amplify.isChecked()
        stage = "Antes" if initial else "Después"
        self.title.setText(f"Diferencia absoluta · {stage}" + (" ×8" if gain else ""))
        self.residual.setAccessibleName(self.title.text())
        frame = QImage(self.frames[int(initial)])
        if gain:
            # Solo cambia la paleta de visualización de los índices de 8 bits.
            frame.reinterpretAsFormat(QImage.Format.Format_Indexed8)
            levels = (min(255, 8 * i) for i in range(256))
            frame.setColorTable([qRgb(v, v, v) for v in levels])
        self.residual.set_image(frame, reset=False)
        self.residual.select_pixel(self.x, self.y)

    def _select(self, x, y):
        if self.data is None:
            return
        matrix = self.data.fit.matrix
        h, w = self.pair.reference.shape
        if self.sender() is self.moving:
            x, y = map(nearest_index, project(inverse(matrix), x, y))
            if not (0 <= x < w and 0 <= y < h):
                self.moving.mark_source(project(matrix, self.x, self.y))
                self.status.setText("El punto de la móvil cae fuera de la referencia.")
                return
        self.x, self.y = x, y
        for canvas in (self.reference, self.aligned, self.residual):
            canvas.select_pixel(x, y)
        u, v = project(matrix, x, y)
        self.moving.mark_source((u, v))
        c = self.data.comparison
        values = (f"Gris    {self.pair.reference[y, x]}  →  {c.aligned[y, x]}"
                  if c.valid[y, x] else "Fuera del área común")
        if c.valid[y, x]:
            values += f"\n|r| en 8 bits    {c.before[y, x]}  →  {c.after[y, x]}"
        self.sample.setText(f"(x, y) = ({x}, {y})\nP(x, y) = ({u:.3f}, {v:.3f})\n{values}")

    def _detail(self):
        dialog = RegistrationDetail(self.pair, self.data.fit, self.method.currentText(), self)
        dialog.exec()
        dialog.deleteLater()

    def _promote(self):
        if self.can_chain and self.data is not None:
            self.chosen = self.data.comparison.aligned
            self.accept()
