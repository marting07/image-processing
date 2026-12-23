"""Comparación de suavizado y derivadas sobre el mismo píxel."""

from math import isnan

from PyQt6.QtGui import QImage
from PyQt6.QtWidgets import (
    QComboBox, QDialog, QDoubleSpinBox, QGridLayout, QHBoxLayout, QLabel,
    QProgressBar, QPushButton, QSpinBox, QVBoxLayout, QWidget,
)

from image_processing.adapters import jobs
from image_processing.adapters.images import to_qimage
from image_processing.app.canvas import canvas_pair
from image_processing.app.spatial_detail import DirectionDial, KernelStudy


PAIRS = {
    "gradient": (("magnitude", "Magnitud"), ("angle", "Orientación")),
    "first": (("dx", "Dx"), ("dy", "Dy")),
    "second": (("dxx", "Dxx"), ("dyy", "Dyy")),
    "mixed": (("dxy", "Dxy"), ("laplacian", "Laplaciano")),
}


def _combo(name, items):
    box = QComboBox()
    box.setAccessibleName(name)
    for key, text in items:
        box.addItem(text, key)
    return box


class SpatialDialog(QDialog):
    def __init__(self, image, worker, source, parent, *, experimenting):
        super().__init__(parent)
        self.worker = worker
        self.setWindowTitle("Visión I · Suavizado y derivadas espaciales")
        self.resize(1160, 800)
        h, w = image.shape[:2]
        x, y = max(w - 512, 0) // 2, max(h - 512, 0) // 2
        self.image = image[y:y + 512, x:x + 512]
        full = image.shape == self.image.shape
        self.can_chain = experimenting and full
        self.chosen = self.data = self.point = None
        self.scene = _combo("Escena", (("image", source), ("ramp", "Rampa"), ("step", "Escalón")))
        self.kind = _combo("Suavizador", (("gaussian", "Gaussiana"), ("box", "Caja"),
                                         ("binomial", "Binomial")))
        self.method = _combo("Derivadas", (("gaussian", "De gaussiana"),
                                          ("central", "Centrales en entrada"),
                                          ("smoothed", "Tras suavizar")))
        self.border = _combo("Borde", (("reflect", "Reflexión"), ("replicate", "Réplica"),
                                       ("zero", "Ceros")))
        self.pair = _combo("Mapas", (("gradient", "Magnitud y ángulo"), ("first", "Dx y Dy"),
                                     ("second", "Dxx y Dyy"), ("mixed", "Dxy y laplaciano")))
        self.radius = QSpinBox()
        self.radius.setRange(1, 8)
        self.radius.setValue(3)
        self.sigma = QDoubleSpinBox()
        self.sigma.setRange(0.6, 3)
        self.sigma.setSingleStep(0.1)
        self.sigma.setValue(1)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(10)
        top = QHBoxLayout()
        top.addWidget(QLabel("Suavizado y derivadas", objectName="brand"))
        top.addWidget(self.scene)
        area = "Completa" if full else "Recorte central"
        h, w = self.image.shape[:2]
        self.area = QLabel(f"{area} · {w} × {h} en gris", objectName="muted")
        top.addWidget(self.area)
        top.addStretch()
        top.addWidget(self.pair)
        fit = QPushButton("Ajustar")
        fit.clicked.connect(lambda: self.frames[0].fit_image())
        top.addWidget(fit)
        layout.addLayout(top)
        row = QHBoxLayout()
        for label, field in (("Filtro", self.kind), ("Radio", self.radius), ("σ", self.sigma),
                             ("Derivadas", self.method), ("Borde", self.border)):
            row.addWidget(QLabel(label))
            row.addWidget(field)
            field.setAccessibleName(label)
        row.addStretch()
        self.run = QPushButton("Calcular", objectName="primary")
        self.run.clicked.connect(self.calculate)
        self.run.setDefault(True)
        row.addWidget(self.run)
        layout.addLayout(row)
        body = QHBoxLayout()
        grid = QGridLayout()
        self.labels = [QLabel(text, objectName="heading")
                       for text in ("Entrada gris", "Suavizado", "Magnitud", "Orientación")]
        a, c = canvas_pair(grid, 0, self.labels[0], self.labels[2], self._select)
        b, d = canvas_pair(grid, 1, self.labels[1], self.labels[3], self._select)
        self.frames = (a, b, c, d)
        for left in (a, c):
            for right in (b, d):
                left.viewportChanged.connect(right.sync_viewport)
                right.viewportChanged.connect(left.sync_viewport)
        body.addLayout(grid, 1)
        body.addWidget(self._panel())
        layout.addLayout(body, 1)
        bottom = QHBoxLayout()
        self.progress = QProgressBar()
        self.progress.setRange(0, 0)
        self.progress.setMaximumWidth(88)
        bottom.addWidget(self.progress)
        self.status = QLabel(objectName="muted")
        self.status.setWordWrap(True)
        bottom.addWidget(self.status, 1)
        self.cancel = QPushButton("Cancelar")
        self.cancel.clicked.connect(lambda: self.clear("Cálculo cancelado."))
        bottom.addWidget(self.cancel)
        self.promote = QPushButton("Usar suavizado como entrada")
        self.promote.setAutoDefault(False)
        self.promote.clicked.connect(self._promote)
        bottom.addWidget(self.promote)
        close = QPushButton("Volver")
        close.clicked.connect(self.reject)
        bottom.addWidget(close)
        layout.addLayout(bottom)
        self.pair.currentIndexChanged.connect(self._maps)
        for field in (self.scene, self.kind, self.method, self.border):
            field.currentIndexChanged.connect(self._changed)
        for field in (self.radius, self.sigma):
            field.valueChanged.connect(self._changed)
        self._changed()

    def _panel(self):
        panel = QWidget()
        panel.setFixedWidth(256)
        box = QVBoxLayout(panel)
        box.setContentsMargins(8, 2, 0, 0)
        self.position = QLabel(objectName="heading")
        self.sample = QLabel(objectName="note")
        self.gradient = QLabel(objectName="value")
        self.curvature = QLabel(objectName="value")
        self.legend = QLabel(objectName="muted")
        self.legend.setWordWrap(True)
        box.addWidget(self.position)
        box.addWidget(self.sample)
        box.addWidget(QLabel("Gradiente", objectName="heading"))
        box.addWidget(self.gradient)
        box.addWidget(QLabel("Segundas derivadas", objectName="heading"))
        box.addWidget(self.curvature)
        self.dial = DirectionDial()
        box.addWidget(self.dial, 1)
        box.addWidget(self.legend)
        self.detail = QPushButton("Explorar núcleos…")
        self.detail.clicked.connect(self._detail)
        box.addWidget(self.detail)
        return panel

    def _changed(self):
        if self.sender() is self.scene:
            self.point = None
        gaussian = self.kind.currentData() == "gaussian"
        self.sigma.setEnabled(gaussian)
        self.method.model().item(0).setEnabled(gaussian)
        if not gaussian and self.method.currentData() == "gaussian":
            self.method.setCurrentIndex(self.method.findData("smoothed"))
        real = self.scene.currentData() == "image"
        self.area.setVisible(real)
        self.promote.setVisible(real and self.can_chain)
        self.clear("Pulsa Calcular para actualizar los cuatro mapas.")

    def clear(self, message):
        self.worker.discard()
        self.data = self.views = self.scales = None
        self.dial.angle = None
        self.dial.update()
        self.run.setEnabled(True)
        self.progress.hide()
        self.cancel.hide()
        self.promote.setEnabled(False)
        self.status.setText(message)
        for frame in self.frames:
            frame.set_image(QImage())
        for label in (self.position, self.sample, self.gradient, self.curvature, self.legend):
            label.setText("—")
        self._maps()

    def calculate(self):
        self.clear("Calculando en doble precisión…")
        self.run.setEnabled(False)
        self.progress.show()
        self.cancel.show()
        args = (self.image, self.scene.currentData(), self.kind.currentData(), self.radius.value(),
                self.sigma.value(), self.method.currentData(), self.border.currentData())
        self.worker.submit(jobs.spatial_study, args, self._receive)

    def _receive(self, result):
        self.data, self.views, self.scales = result
        self.run.setEnabled(True)
        self.progress.hide()
        self.cancel.hide()
        h, w = self.data["input"].shape
        if self.point is None:
            self.point = w // 2, h // 2
        try:
            for frame, key in zip(self.frames, ("input", "smooth")):
                frame.set_image(to_qimage(self.views[key]))
            self._maps()
        except (ValueError, MemoryError):
            self.clear("No se pudieron mostrar los resultados.")
            return
        self.promote.setEnabled(self.can_chain and self.scene.currentData() == "image")
        self.status.setText("Elige un píxel en cualquier mapa. El inspector conserva el signo y la precisión.")

    def _maps(self):
        pairs = PAIRS[self.pair.currentData()]
        for (key, name), label, frame in zip(pairs, self.labels[2:], self.frames[2:]):
            text = name
            if self.data is not None:
                if key != "angle":
                    start = "0 … " if key == "magnitude" else "±"
                    text += f"   ·   {start}{self.scales[key]:.5g}"
                frame.set_image(to_qimage(self.views[key]), reset=False)
            label.setText(text)
            frame.setAccessibleName(text)
        if self.data is None:
            return
        if self.pair.currentData() == "gradient":
            self.legend.setText("Ángulo desde +x hacia +y (abajo). Rojo 0°, cian ±180°. Negro si la dirección es indefinida.")
        else:
            self.legend.setText("Gris 128 para cero. Los valores positivos aclaran y los negativos oscurecen. Escala común por orden.")
        self._select(*self.point)

    def _select(self, x, y):
        if self.data is None:
            return
        self.point = x, y
        for frame in self.frames:
            frame.select_pixel(x, y)
        p = {k: float(plane[y, x]) for k, plane in self.data.items()}
        self.position.setText(f"Píxel   ({x}, {y})")
        self.sample.setText(f"Entrada     {p['input']:.0f}\nSuavizado    {p['smooth']:.7g}")
        angle = "indefinida" if isnan(p["angle"]) else f"{p['angle']:.5f}°"
        self.dial.angle = None if isnan(p["angle"]) else p["angle"]
        self.dial.update()
        self.gradient.setText(f"Dx    {p['dx']:.6g}\nDy    {p['dy']:.6g}\n"
                              f"Magnitud    {p['magnitude']:.6g}\nDirección    {angle}")
        self.curvature.setText(f"Dxx    {p['dxx']:.6g}\nDxy    {p['dxy']:.6g}\n"
                               f"Dyy    {p['dyy']:.6g}\nLaplaciano    {p['laplacian']:.6g}")

    def _detail(self):
        dialog = KernelStudy(self.kind.currentData(), self.radius.value(), self.sigma.value(), self)
        dialog.exec()
        dialog.deleteLater()

    def _promote(self):
        if self.promote.isEnabled() and self.data is not None:
            self.chosen = self.views["smooth"]
            self.accept()
