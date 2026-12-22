"""Aporte de una muestra a un coeficiente de Fourier ya calculado."""

from math import cos, sin, tau

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QDialog, QHBoxLayout, QLabel, QPushButton, QSpinBox, QVBoxLayout,
)

from image_processing.app.complex_text import complex_text, number_text
from image_processing.app.style import STYLE


class FourierDetail(QDialog):
    def __init__(self, plane, u, v, coefficient, parent=None):
        super().__init__(parent)
        self.setModal(True)
        self.setWindowTitle("Cálculo de un coeficiente de Fourier")
        self.setStyleSheet(STYLE)
        self._plane = plane
        self._u, self._v = u, v
        h, w = plane.shape
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 18, 20, 16)
        layout.setSpacing(12)

        def label(text, style):
            widget = QLabel(text)
            widget.setObjectName(style)
            layout.addWidget(widget)
            return widget

        label(f"Frecuencia (u, v) = ({u}, {v})    ·    W = {w} columnas, H = {h} filas", "heading")
        label("F(u, v) = ∑<sub>y=0</sub><sup>H−1</sup> ∑<sub>x=0</sub><sup>W−1</sup> "
              "f(x, y) [cos θ + i sen θ]<br>θ = −2π (ux/W + vy/H)", "value")

        controls = QHBoxLayout()
        layout.addLayout(controls)
        self.x_spin, self.y_spin = QSpinBox(), QSpinBox()
        for spin, name, size in ((self.x_spin, "Columna x", w), (self.y_spin, "Fila y", h)):
            controls.addWidget(QLabel(name))
            spin.setAccessibleName(name)
            spin.setRange(0, size - 1)
            controls.addWidget(spin)
            spin.valueChanged.connect(self._refresh)
        controls.addStretch()
        self.intensity = QLabel()
        controls.addWidget(self.intensity)
        self.angle = label("", "value")
        self.weights = label("", "value")
        self.term = label("", "note")
        label(f"Suma completa del motor · {w * h} términos", "heading")
        self.total = label(f"F({u}, {v}) ≈ {complex_text(coefficient.real, coefficient.imag)}", "note")
        label(f"Por simetría conjugada, F({-u % w}, {-v % h}) ≈ "
              f"{complex_text(coefficient.real, -coefficient.imag)}", "muted")
        close = QPushButton("Cerrar")
        close.clicked.connect(self.accept)
        layout.addWidget(close, alignment=Qt.AlignmentFlag.AlignRight)
        self._refresh()

    def _refresh(self):
        x, y = self.x_spin.value(), self.y_spin.value()
        h, w = self._plane.shape
        u, v = self._u, self._v
        value = int(self._plane[y, x])
        theta = -tau * (u * x / w + v * y / h)
        c, s = cos(theta), sin(theta)
        self.intensity.setText(f"f({x}, {y}) = {value}")
        self.angle.setText(f"θ = −2π ({u} × {x}/{w} + {v} × {y}/{h}) ≈ {number_text(theta)} rad")
        self.weights.setText(f"cos θ ≈ {number_text(c)}    ·    sen θ ≈ {number_text(s)}")
        self.term.setText(f"Aporte de esta muestra ≈ {complex_text(value * c, value * s)}")
