"""Producto espectral y aporte de una frecuencia a la transformada inversa."""

from math import cos, hypot, sin, tau

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QDialog, QHBoxLayout, QLabel, QPushButton, QSpinBox, QVBoxLayout,
)

from image_processing.app.complex_text import complex_text, number_text
from image_processing.app.style import STYLE
from image_processing.operations.spectrum import signed_frequency


class FilterDetail(QDialog):
    def __init__(self, coefficients, response, filtered, u, v, parent=None):
        super().__init__(parent)
        self.setModal(True)
        self.setWindowTitle("Filtrado de una frecuencia")
        self.setStyleSheet(STYLE)
        h, w = coefficients.shape
        self._size = w * h
        self._fx = signed_frequency(u, w) / w
        self._fy = signed_frequency(v, h) / h
        f = complex(coefficients[v, u])
        gain = float(response[v, u])
        self._g = complex(filtered[v, u])

        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 18, 20, 16)
        layout.setSpacing(12)

        def label(text, style):
            widget = QLabel(text, objectName=style)
            layout.addWidget(widget)
            return widget

        label(f"Frecuencia (u, v) = ({u}, {v})    ·    Región de {w} × {h} px", "brand")
        self.frequency = label(
            f"(fx, fy) = ({number_text(self._fx)}, {number_text(self._fy)})    ·    "
            f"Radio ≈ {number_text(hypot(self._fx, self._fy))} ciclos/píxel", "value"
        )
        label("1   Multiplicar por la respuesta real del filtro", "heading")
        response_text = f"{gain:+.6g}" if 0 < abs(gain) < 1e-6 else f"{gain:+z.6f}"
        self.factors = label(
            f"F ≈ {complex_text(f.real, f.imag)}    ·    H ≈ {response_text}\n"
            f"Re(G) ≈ ({response_text}) × ({number_text(f.real)})\n"
            f"Im(G) ≈ ({response_text}) × ({number_text(f.imag)})", "value"
        )
        self.product = label(
            f"G = H · F ≈ {complex_text(self._g.real, self._g.imag)}\n"
            f"|F| ≈ {number_text(abs(f))}    ·    |G| = |H| · |F| ≈ {number_text(abs(self._g))}", "note"
        )
        label("2   Calcular el aporte al píxel en la inversa", "heading")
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
        self.angle = label("", "value")
        self.term = label("", "note")
        label(f"El píxel se reconstruye sumando los {self._size} aportes complejos.", "muted")
        close = QPushButton("Cerrar")
        close.clicked.connect(self.accept)
        layout.addWidget(close, alignment=Qt.AlignmentFlag.AlignRight)
        self._refresh()

    def _refresh(self):
        x, y = self.x_spin.value(), self.y_spin.value()
        theta = tau * (self._fx * x + self._fy * y)
        c, s = cos(theta), sin(theta)
        term = self._g * complex(c, s) / self._size
        self.angle.setText(
            f"θ = +2π (fx × {x} + fy × {y}) ≈ {number_text(theta)} rad\n"
            f"cos θ ≈ {number_text(c)}    ·    sen θ ≈ {number_text(s)}"
        )
        self.term.setText(
            f"Aporte a ({x}, {y}) = G · (cos θ + i sen θ) / {self._size}\n"
            f"≈ {complex_text(term.real, term.imag)}"
        )
