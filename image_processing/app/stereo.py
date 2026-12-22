"""Exploración de correspondencias rectificadas, disparidad y profundidad."""

from pathlib import Path

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QImage, qRgb
from PyQt6.QtWidgets import (
    QCheckBox, QComboBox, QDialog, QDoubleSpinBox, QFileDialog, QGridLayout,
    QHBoxLayout, QLabel, QProgressBar, QPushButton, QSpinBox, QVBoxLayout, QWidget,
)

from image_processing.adapters import jobs
from image_processing.adapters.images import to_qimage
from image_processing.app.canvas import canvas_pair
from image_processing.app.stereo_detail import STATUS, StereoDetail
from image_processing.lab.pairs import region
from image_processing.lab.stereo import Search


def _colored(plane):
    """Paleta azul, turquesa y amarillo. Reservar negro para descartes."""
    frame = to_qimage(plane)
    frame.reinterpretAsFormat(QImage.Format.Format_Indexed8)
    colors = [qRgb(0, 0, 0)]
    stops = ((68, 65, 169), (25, 183, 182), (255, 222, 91))
    for index in range(255):
        section = int(index > 127)
        step = index - 127 * section
        colors.append(qRgb(*((a * (127 - step) + b * step + 63) // 127
                             for a, b in zip(stops[section], stops[section + 1]))))
    frame.setColorTable(colors)
    return frame


class StereoDialog(QDialog):
    def __init__(self, image, worker, source, parent, *, experimenting):
        left_region = region(image)
        super().__init__(parent)
        self.image = left_region
        self.resize(1190, 845)
        self.setWindowTitle("Visión I · Estereoscopía")
        self.worker = worker
        self.original_size = image.shape[:2]
        h, w = self.image.shape[:2]
        full = (h, w) == self.original_size
        self.can_chain = experimenting and full
        self.x, self.y = w // 2, h // 2
        self.pair = self.data = self.depth = self.chosen = self.path = None
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(10)
        top = QHBoxLayout()
        top.addWidget(QLabel("Estereoscopía", objectName="brand"))
        area = "Completa" if full else "Centro"
        top.addWidget(QLabel(f"{source}   ·   Gris   ·   {area} {w} × {h}", objectName="muted"))
        top.addStretch()
        file = QPushButton("Abrir derecha…")
        file.clicked.connect(self._open)
        top.addWidget(file)
        self.truth = QPushButton("Ver disparidad conocida", checkable=True)
        self.truth.clicked.connect(self._map)
        top.addWidget(self.truth)
        fit = QPushButton("Ajustar")
        fit.clicked.connect(lambda: self.left.fit_image())
        top.addWidget(fit)
        layout.addLayout(top)
        layout.addLayout(self._toolbar(w))
        body = QHBoxLayout()
        layout.addLayout(body, 1)
        grid = QGridLayout()
        grid.setSpacing(8)
        body.addLayout(grid, 1)
        self.disp_title = QLabel("Disparidad", objectName="heading")
        self.depth_title = QLabel("Profundidad", objectName="heading")
        self.left, self.disparity = canvas_pair(grid, 0, "Izquierda", self.disp_title, self._select)
        self.right, self.z_view = canvas_pair(grid, 1, "Derecha", self.depth_title, self._select)
        for left in (self.left, self.disparity):
            for right in (self.right, self.z_view):
                left.viewportChanged.connect(right.sync_viewport)
                right.viewportChanged.connect(left.sync_viewport)
        body.addWidget(self._inspector())
        bottom = QHBoxLayout()
        self.progress = QProgressBar()
        self.progress.setRange(0, 0)
        self.progress.setMaximumWidth(95)
        bottom.addWidget(self.progress)
        self.status = QLabel(objectName="muted")
        self.status.setWordWrap(True)
        self.status.setTextFormat(Qt.TextFormat.PlainText)
        bottom.addWidget(self.status, 1)
        self.promote = QPushButton("Usar disparidad en gris como entrada")
        self.promote.setToolTip("Encadenar la vista estimada de 8 bits con los descartes en negro")
        self.promote.setVisible(self.can_chain)
        self.promote.setAutoDefault(False)
        self.promote.clicked.connect(self._promote)
        bottom.addWidget(self.promote)
        close = QPushButton("Volver")
        close.clicked.connect(self.reject)
        bottom.addWidget(close)
        layout.addLayout(bottom)
        self.clear("Pulsa Calcular para buscar correspondencias.")

    def _toolbar(self, width):
        row = QHBoxLayout()
        self.simulation = QWidget()
        sim = QHBoxLayout(self.simulation)
        sim.setContentsMargins(0, 0, 0, 0)
        self.scene = QComboBox()
        self.scene.setAccessibleName("Escena simulada")
        for key, label in (("layers", "Dos planos"), ("flat", "Plano único"), ("ramp", "Rampa")):
            self.scene.addItem(label, key)
        self.shift = QSpinBox()
        self.shift.setAccessibleName("Disparidad simulada")
        self.shift.setRange(0, min(64, width - 1))
        self.shift.setValue(12)
        self.shift.setSuffix(" px")
        self.shift.setMinimumWidth(80)
        self.scene.currentIndexChanged.connect(self._new_pair)
        self.shift.valueChanged.connect(self._new_pair)
        sim.addWidget(QLabel("Simular"))
        sim.addWidget(self.scene)
        sim.addWidget(self.shift)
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
        self.metric = QComboBox()
        self.metric.addItems(("SAD", "SSD"))
        self.size = QComboBox()
        for n in range(3, 16, 2):
            self.size.addItem(f"{n} × {n}", n)
        self.size.setCurrentIndex(2)
        self.maximum = QSpinBox()
        self.maximum.setRange(1, min(64, width - 7))
        self.maximum.setValue(16)
        self.maximum.setSuffix(" px")
        self.maximum.setMinimumWidth(80)
        for name, field in (("Coste", self.metric), ("Ventana", self.size), ("Máximo", self.maximum)):
            row.addWidget(QLabel(name))
            row.addWidget(field)
            field.setAccessibleName(name)
        self.size.currentIndexChanged.connect(self._new_search)
        self.metric.currentIndexChanged.connect(self._new_search)
        self.maximum.valueChanged.connect(self._new_search)
        return row

    def _inspector(self):
        panel = QWidget()
        panel.setFixedWidth(272)
        box = QVBoxLayout(panel)
        box.setContentsMargins(8, 0, 0, 0)
        box.setSpacing(7)
        self.calibrated = QCheckBox("Calibración simulada")
        self.calibrated.setChecked(True)
        box.addWidget(self.calibrated)
        self.focal, self.baseline = QDoubleSpinBox(), QDoubleSpinBox()
        for label, field, value, unit in (("Focal", self.focal, 700, " px"),
                                           ("Base", self.baseline, 60, " mm")):
            row = QHBoxLayout()
            row.addWidget(QLabel(label))
            field.setAccessibleName(label)
            field.setRange(0.01, 100000)
            field.setValue(value)
            field.setSuffix(unit)
            field.setMinimumWidth(160)
            field.valueChanged.connect(self._new_depth)
            row.addWidget(field)
            box.addLayout(row)
        self.calibrated.toggled.connect(self._new_depth)
        buttons = QHBoxLayout()
        self.run = QPushButton("Calcular", objectName="primary")
        self.run.setDefault(True)
        self.run.clicked.connect(self.calculate)
        buttons.addWidget(self.run, 1)
        self.cancel = QPushButton("Cancelar")
        self.cancel.clicked.connect(lambda: self.clear("Cálculo cancelado. La entrada sigue intacta."))
        buttons.addWidget(self.cancel)
        box.addLayout(buttons)
        self.metrics = QLabel(objectName="note")
        self.sample = QLabel(objectName="note")
        for name, field in (("Correspondencias", self.metrics), ("Píxel izquierdo", self.sample)):
            box.addWidget(QLabel(name, objectName="heading"))
            field.setWordWrap(True)
            box.addWidget(field)
        self.detail = QPushButton("Ver costes y cálculo de Z…")
        self.detail.clicked.connect(self._detail)
        box.addWidget(self.detail)
        strip = QLabel()
        strip.setFixedHeight(8)
        strip.setStyleSheet("border-radius:4px;background:qlineargradient(x1:0,y1:0,x2:1,y2:0,"
                            "stop:0 #4441a9,stop:0.5 #19b7b6,stop:1 #ffde5b)")
        box.addWidget(strip)
        key = QLabel("Disparidad creciente · Z decreciente\nNegro · dato ausente", objectName="muted")
        box.addWidget(key)
        box.addStretch()
        return panel

    def _open(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Abrir derecha rectificada", "", "Imágenes (*.png *.jpg *.jpeg *.PNG *.JPG *.JPEG)"
        )
        if path:
            self.set_file(path)

    def set_file(self, path):
        self.path = path
        self._new_pair()
        self.simulation.setVisible(not path)
        self.truth.setVisible(not path)
        self.filename.setVisible(bool(path))
        self.reset.setVisible(bool(path))
        if path:
            self.filename.setText(self.filename.fontMetrics().elidedText(
                Path(path).name, Qt.TextElideMode.ElideMiddle, 175))
        self.calibrated.setText("Usar mi calibración" if path else "Calibración simulada")
        self.calibrated.setChecked(not path)
        self.calculate()

    def _new_pair(self):
        self.pair = None
        self.left.set_image(QImage())
        self.right.set_image(QImage())
        self._new_search()

    def _new_search(self):
        self.maximum.setMaximum(min(64, self.image.shape[1] - self.size.currentData()))
        self.clear("Pulsa Calcular para buscar correspondencias.")

    def _new_depth(self):
        for field in (self.focal, self.baseline):
            field.setEnabled(self.calibrated.isChecked())
        if self.data is not None:
            self.calculate()
        elif not self.run.isEnabled():
            # La búsqueda en curso usará la calibración más reciente al finalizar.
            self.status.setText("Buscando correspondencias…")

    def _busy(self, busy):
        self.progress.setVisible(busy)
        self.run.setEnabled(not busy)
        self.cancel.setEnabled(busy)
        ready = not busy and self.data is not None
        self.detail.setEnabled(ready)
        self.truth.setEnabled(ready and self.data.expected is not None)
        self.promote.setEnabled(False)

    def clear(self, message):
        self.worker.discard()
        self.data = self.depth = None
        self.disparity.set_image(QImage())
        self.z_view.set_image(QImage())
        self.disp_title.setText("Disparidad")
        self.depth_title.setText("Profundidad")
        self.right.mark_source(None)
        self.truth.setChecked(False)
        self.left.mark_source(None)
        self.sample.setText("—")
        self.metrics.setText("—")
        self.status.setText(message)
        self._busy(False)

    def calculate(self):
        self.worker.discard()
        self._busy(True)
        self.search = Search(self.size.currentData(), self.maximum.value(), self.metric.currentText().lower())
        if self.data is not None:
            self._triangulate(self.data)
        elif self.pair is not None:
            self._match(self.pair)
        else:
            self.status.setText("Preparando la pareja rectificada…")
            args = self.image, self.original_size, self.path, self.scene.currentData(), self.shift.value()
            self.worker.submit(jobs.stereo_pair, args, self._match)

    def _match(self, pair):
        try:
            self.left.set_image(to_qimage(pair.left))
            self.right.set_image(to_qimage(pair.right))
        except (MemoryError, ValueError):
            self.clear("No se pudo mostrar la pareja.")
            return
        self.pair = pair
        self.status.setText("Comparando ventanas y verificando el regreso de derecha a izquierda…")
        self.worker.submit(jobs.stereo_match, (pair, self.search), self._triangulate)

    def _triangulate(self, data):
        self.data = data
        self.depth = None
        self.sample.setText("—")
        self.z_view.set_image(QImage())
        self.depth_title.setText("Profundidad")
        self.calibration = None
        if self.calibrated.isChecked():
            self.calibration = self.focal.value(), self.baseline.value()
            self.status.setText("Calculando Z a partir de la disparidad…")
            args = data.matches.disparity, *self.calibration
            self.worker.submit(jobs.stereo_depth, args, self._receive)
        else:
            self._receive(None)

    def _receive(self, depth):
        self.depth = depth
        self._busy(False)
        try:
            self._map()
            if depth is not None:
                self.z_view.set_image(_colored(depth.view))
        except (ValueError, MemoryError):
            self.clear("No se pudieron presentar los mapas.")
            return
        title = "Profundidad · Sin calibración"
        if depth is not None:
            title = "Profundidad · Sin valores finitos"
            if depth.count:
                limits = (f"{depth.near:.5g}" if depth.near == depth.far
                          else f"{depth.near:.5g} – {depth.far:.5g}")
                title = f"Profundidad · {limits} m"
        self.depth_title.setText(title)
        self.z_view.setAccessibleName(title)
        a = self.data
        valid, edge, tied, inconsistent = a.counts
        info = (f"Válidas    {valid}  ·  {100*valid/self.pair.left.size:.1f} %"
                f"\nBorde    {edge}    Empate    {tied}\nSin retorno    {inconsistent}")
        if a.expected is not None:
            error = f"{a.mae:.5g} px" if a.mae is not None else "sin muestras"
            info += f"\nMAE    {error}\nEvaluados    {a.evaluated} / {a.visible}"
        self.metrics.setText(info)
        if self.path:
            hint = "Par externo. Requiere rectificación horizontal y calibración propia para interpretar Z."
        else:
            hint = "Geometría simulada. Las distancias corresponden a la escena elegida."
            if self.shift.value() > self.maximum.value():
                hint = "El máximo de búsqueda es menor que la disparidad simulada."
        if not valid:
            hint = "Sin correspondencias válidas. Prueba otra ventana o una zona con más textura."
        self.status.setText(hint)
        self.left.fit_image()
        self._select(self.x, self.y)

    def _map(self):
        known = self.truth.isChecked()
        label = "Conocida" if known else "Disparidad"
        self.disp_title.setText(f"{label} · 0 – {self.data.limit} px")
        self.disparity.setAccessibleName(self.disp_title.text())
        self.disparity.set_image(_colored(self.data.expected if known else self.data.view), reset=False)
        self.disparity.select_pixel(self.x, self.y)
        self.promote.setEnabled(self.can_chain and not known and self.data.counts[0] > 0)

    def _select(self, x, y):
        if self.data is None or not self.run.isEnabled():
            return
        matches = self.data.matches
        if self.sender() is self.right:
            reverse = int(matches.reverse[y, x])
            if reverse < 0 or matches.disparity[y, x + reverse] != reverse:
                self.right.mark_source(None)
                self.detail.setEnabled(False)
                self.sample.setText("Píxel derecho sin pareja válida. Elige un punto en la izquierda.")
                return
            x += reverse
        self.detail.setEnabled(True)
        self.x, self.y = x, y
        for view in (self.left, self.disparity, self.z_view):
            view.select_pixel(x, y)
        d = int(matches.disparity[y, x])
        self.left.set_window_size(self.search.size)
        self.right.set_window_size(self.search.size)
        self.right.mark_source((x - d, y) if d >= 0 else None)
        text = f"(x, y) = ({x}, {y})"
        if d < 0:
            text += "\n" + STATUS[int(matches.status[y, x])]
        else:
            text += f"    x der. = {x-d}\nd = {d} px    {self.search.metric.upper()} = {matches.cost[y,x]}"
            if d == 0:
                text += "\nZ sin valor finito"
            elif self.depth is not None:
                text += f"\nZ = {self.depth.meters[y,x]:.6g} m"
        if self.pair.truth is not None:
            known = int(self.pair.truth[y, x])
            text += f"\nSimulada    {known} px" if known >= 0 else "\nOculto o fuera del campo"
        self.sample.setText(text)

    def _detail(self):
        dialog = StereoDetail(self.pair, self.data, self.search, self.x, self.y, self.calibration, self)
        dialog.exec()
        dialog.deleteLater()

    def _promote(self):
        if self.promote.isEnabled() and self.can_chain and self.data is not None:
            self.chosen = self.data.view
            self.accept()
