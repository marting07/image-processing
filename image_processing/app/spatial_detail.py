"""Muestras y momentos de los núcleos 1D de la práctica 7D."""

from PyQt6.QtCore import QPointF, QRectF, Qt
from PyQt6.QtGui import QColor, QConicalGradient, QPainter, QPen
from PyQt6.QtWidgets import (
    QComboBox, QDialog, QHBoxLayout, QLabel, QPushButton, QSpinBox, QVBoxLayout, QWidget,
)

from image_processing.app.signal_plot import SignalPlot
from image_processing.operations.spatial_kernels import (
    difference_kernel, gaussian_derivative, gaussian_samples, hermite, repeated_difference,
    smooth_kernel,
)


class KernelStudy(QDialog):
    def __init__(self, kind, radius, sigma, parent):
        super().__init__(parent)
        self.kind, self.radius, self.sigma = kind, radius, sigma
        self.setWindowTitle("Visión I · Núcleos 1D")
        self.resize(810, 485)
        layout = QVBoxLayout(self)
        top = QHBoxLayout()
        top.addWidget(QLabel("Núcleos 1D", objectName="brand"))
        self.family = QComboBox()
        self.family.setAccessibleName("Familia de núcleos")
        self.family.addItem(parent.kind.currentText(), "smooth")
        self.family.addItem("Diferencia central", "central")
        self.family.addItem("Diferencia repetida", "backward")
        self.family.addItem("Gaussiana y Hermite", "hermite")
        top.addWidget(self.family)
        self.order_label = QLabel("Orden")
        top.addWidget(self.order_label)
        self.order = QSpinBox()
        self.order.setAccessibleName("Orden de derivación")
        self.order.setRange(0, 6)
        self.order.setValue(1)
        top.addWidget(self.order)
        top.addStretch()
        self.info = QLabel(objectName="muted")
        top.addWidget(self.info)
        layout.addLayout(top)
        self.plot = SignalPlot()
        layout.addWidget(self.plot, 1)
        self.weights = QLabel(objectName="note")
        layout.addWidget(self.weights)
        self.stats = QLabel(objectName="value")
        layout.addWidget(self.stats)
        self.hint = QLabel(objectName="muted")
        self.hint.setWordWrap(True)
        layout.addWidget(self.hint)
        back = QPushButton("Volver a los mapas")
        back.clicked.connect(self.reject)
        layout.addWidget(back)
        self.family.currentIndexChanged.connect(self._refresh)
        self.order.valueChanged.connect(self._refresh)
        self.plot.sampleSelected.connect(self._inspect)
        self._refresh()

    def _refresh(self):
        family = self.family.currentData()
        self.order.blockSignals(True)
        self.order_label.setVisible(family != "smooth")
        self.order.setVisible(family != "smooth")
        self.order.setRange(*{"central": (1, 2), "backward": (1, 6)}.get(family, (0, 6)))
        self.order.blockSignals(False)
        n = self.order.value()
        extra = None
        if family == "smooth":
            kernel = smooth_kernel(self.kind, self.radius, self.sigma)
            text = "La suma unitaria conserva las constantes en el interior."
        elif family == "central":
            kernel = difference_kernel(n)
            text = "Diferencias centradas con paso de un píxel. El origen está en k = 0."
        elif family == "backward":
            kernel = repeated_difference(n)
            text = "Diferencia hacia atrás repetida. El primer coeficiente está en k = 0."
        else:
            kernel = gaussian_derivative(n, self.radius, self.sigma)
            if n <= 2:
                extra = gaussian_samples(n, self.radius, self.sigma)
                text = "Verde · núcleo discreto ajustado. Ámbar · muestras de la función continua."
            else:
                text = "Muestras analíticas sin corregir. Los órdenes 3 a 6 solo se inspeccionan aquí."
        start = 0 if family == "backward" else -(len(kernel) // 2)
        self.axis = tuple(range(start, start + len(kernel)))
        self.kernel, self.extra = kernel, extra
        traces = (kernel, extra) if extra is not None else (kernel,)
        self.plot.set_series(self.axis, traces, "k", stems=True, selected=-start)
        self._inspect(-start)
        show_sigma = family == "hermite" or (family == "smooth" and self.kind == "gaussian")
        self.info.setText(f"{len(kernel)} pesos" + (f"   ·   σ = {self.sigma:g}" if show_sigma else ""))
        moment = sum(-k * w for k, w in zip(self.axis, kernel))
        self.stats.setText(f"Suma de pesos   {sum(kernel):.7g}      ·      Respuesta a x[n] = n en n = 0    {moment:.7g}")
        self.hint.setText(text + "  Pulsa en la gráfica para leer otro coeficiente.")

    def _inspect(self, index):
        k = self.axis[index]
        line = f"k = {k}      ·      h[k] = {self.kernel[index]:.9g}"
        if self.extra is not None:
            line += f"      ·      Muestra continua = {self.extra[index]:.9g}"
        if self.family.currentData() == "hermite":
            n = self.order.value()
            line += f"      ·      He{n}(k/σ) = {hermite(n, k / self.sigma):.7g}"
        self.weights.setText(line)


class DirectionDial(QWidget):
    """Clave circular de color y dirección local en coordenadas de imagen."""

    def __init__(self):
        super().__init__()
        self.angle = None
        self.setMinimumHeight(90)
        self.setAccessibleName("Dirección del gradiente")
        self.setToolTip("La flecha indica la dirección de mayor aumento de intensidad.")

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.translate(self.width() / 2, self.height() / 2)
        r = min(72, self.height() / 2 - 21)
        ring = QConicalGradient(0, 0, 0)
        for i in range(7):
            ring.setColorAt(i / 6, QColor.fromHsv((-60 * i) % 360, 255, 255))
        painter.setPen(QPen(ring, 7))
        painter.drawEllipse(QPointF(), r, r)
        painter.setPen(QColor("#aec1d4"))
        for x, y, text in ((r + 23, 0, "0°"), (-r - 24, 0, "180°"),
                           (0, -r - 13, "−90°"), (0, r + 13, "90°")):
            painter.drawText(QRectF(x - 22, y - 9, 44, 18), Qt.AlignmentFlag.AlignCenter, text)
        if self.angle is None:
            return
        painter.rotate(self.angle)
        painter.setPen(QPen(QColor("#e4ebf5"), 2.5))
        tip = QPointF(r - 6, 0)
        painter.drawLine(QPointF(), tip)
        for side in (-1, 1):
            painter.drawLine(tip, tip + QPointF(-6, side * 5))
