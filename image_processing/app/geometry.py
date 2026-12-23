"""Controles de geometría e inspección del recorrido inverso."""

from PyQt6.QtCore import QSignalBlocker, Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QComboBox, QDialog, QGridLayout, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget,
)

from image_processing.app.matrix_editor import MatrixEditor, display_number
from image_processing.lab.geometry import Geometry, INTERPOLATIONS, PRESETS
from image_processing.operations.geometry import round_sample, sampled_values, sampling_points
from image_processing.operations.matrix import IDENTITY, project


class GeometryControls(QWidget):
    changed = pyqtSignal(object)

    def __init__(self):
        super().__init__()
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        self.method = QComboBox()
        self.interpolation = QComboBox()
        for key, spec in PRESETS.items():
            self.method.addItem(spec.name, key)
        for key, name in INTERPOLATIONS.items():
            self.interpolation.addItem(name, key)
        for title, box in (("Transformación", self.method), ("Interpolación", self.interpolation)):
            box.setAccessibleName(title)
            layout.addWidget(QLabel(title))
            layout.addWidget(box)
            layout.addSpacing(12)
        self.edit_button = QPushButton("Matriz 3 × 3…")
        self.edit_button.setToolTip("Componer una transformación afín o introducir una homografía")
        layout.addWidget(self.edit_button)
        self.edit_button.clicked.connect(self._edit)
        self.explore = QPushButton("Explorar 5B…")
        self.explore.setToolTip("Directo e inverso, log-polar y homografía por puntos")
        layout.addWidget(self.explore)
        self.method.currentIndexChanged.connect(self._change)
        self.interpolation.currentIndexChanged.connect(self._change)
        self.reset()

    def reset(self):
        self._custom = None
        self._amounts = {key: spec.default for key, spec in PRESETS.items()}

    def sync(self, state):
        self._size = state.input.shape[1], state.input.shape[0]
        current = state.geometry
        self._current = current
        self._amounts[current.key] = current.amount
        if current.key == "custom":
            self._custom = current.direct
        with QSignalBlocker(self.method), QSignalBlocker(self.interpolation):
            self.method.setCurrentIndex(self.method.findData(current.key))
            self.interpolation.setCurrentIndex(self.interpolation.findData(current.interpolation))

    def _change(self):
        key = self.method.currentData()
        if key == "custom" and self._custom is None:
            self._edit()
        else:
            self._emit(key, self._amounts[key])

    def adjust(self, amount):
        self._emit(self.method.currentData(), amount)

    def _emit(self, key, amount):
        self.changed.emit(Geometry.create(
            *self._size, key, amount, self.interpolation.currentData(), self._custom or IDENTITY,
        ))

    def use_matrix(self, value, interpolation):
        self._custom = value
        with QSignalBlocker(self.interpolation):
            self.interpolation.setCurrentIndex(self.interpolation.findData(interpolation))
        self._emit("custom", 0)

    def _edit(self):
        dialog = MatrixEditor(*self._size, self._current.direct, self)
        if dialog.exec():
            self.use_matrix(dialog.value, self.interpolation.currentData())
        else:
            with QSignalBlocker(self.method):
                self.method.setCurrentIndex(self.method.findData(self._current.key))
        dialog.deleteLater()


def source_at(image, transform, x, y):
    """Devuelve el origen continuo y las muestras del destino (x, y)."""
    uv = project(transform.backward, x, y)
    if uv is None:
        return None, ()
    h, w = image.shape[:2]
    return uv, sampling_points(*uv, w, h, transform.interpolation)


def _numbers(values):
    return "   ·   ".join(f"{v:.6f}".rstrip("0").rstrip(".") for v in values)


class SamplingDialog(QDialog):
    def __init__(self, image, transform, x, y, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Cálculo del píxel")
        layout = QVBoxLayout(self)
        layout.setSpacing(12)
        layout.setContentsMargins(18, 16, 18, 16)
        layout.addWidget(QLabel(transform.label, objectName="heading"))
        uv, points = source_at(image, transform, x, y)
        origin = "sin división válida" if uv is None else f"({uv[0]:.9g}, {uv[1]:.9g})"
        layout.addWidget(QLabel(f"Destino (x, y) = ({x}, {y})     →     Origen (u, v) = {origin}"))
        layout.addWidget(QLabel("Inversa H⁻¹    ·    (a, b, w) = H⁻¹ × (x, y, 1)    ·    (u, v) = (a/w, b/w)",
                                objectName="muted"))
        grid = QGridLayout()
        for i, row in enumerate(transform.backward):
            for j, value in enumerate(row):
                cell = QLabel(display_number(value), objectName="note")
                cell.setToolTip(repr(value))
                cell.setAlignment(Qt.AlignmentFlag.AlignCenter)
                grid.addWidget(cell, i, j)
        layout.addLayout(grid)
        if points:
            table = QGridLayout()
            table.setHorizontalSpacing(22)
            for j, title in enumerate(("Entrada [y, x]", "Peso", "Gris" if image.ndim == 2 else "R · G · B",
                                       "Aporte ponderado")):
                table.addWidget(QLabel(title, objectName="muted"), 0, j)
            for i, (col, row, weight) in enumerate(points, 1):
                pixel = image[row, col]
                samples = (int(pixel),) if image.ndim == 2 else tuple(map(int, pixel))
                fields = (f"[{row}, {col}]", f"{weight:.6f}", _numbers(samples),
                          _numbers(v * weight for v in samples))
                for j, text in enumerate(fields):
                    table.addWidget(QLabel(text), i, j)
            layout.addLayout(table)
            values = sampled_values(image, points)
            rounded = _numbers(round_sample(v) for v in values)
            text = f"Suma = {_numbers(values)}     →     Salida = {rounded}"
        else:
            text = "Fondo negro · El origen está fuera de la imagen o la división no es válida."
        self.summary = QLabel(text, objectName="note")
        layout.addWidget(self.summary)
        close = QPushButton("Cerrar")
        close.clicked.connect(self.accept)
        layout.addWidget(close, alignment=Qt.AlignmentFlag.AlignRight)
        self.setMinimumWidth(710)
        self.adjustSize()
