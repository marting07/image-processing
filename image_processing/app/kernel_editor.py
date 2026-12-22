"""Edición de pesos y orientación de la matriz que recorre la imagen."""

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QDialog, QGridLayout, QHBoxLayout, QLabel, QPushButton, QSpinBox, QVBoxLayout,
)

from image_processing.app.style import STYLE
from image_processing.operations.convolution import Kernel


def _integer(name, low, high):
    field = QSpinBox()
    field.setAccessibleName(name)
    field.setRange(low, high)
    field.setAlignment(Qt.AlignmentFlag.AlignCenter)
    return field


class KernelEditor(QDialog):
    def __init__(self, kernel: Kernel, operation: str, parent=None):
        super().__init__(parent)
        if len(kernel.weights) != 3:
            raise ValueError("El editor requiere un núcleo de 3 × 3.")
        self.setModal(True)
        self.setWindowTitle("Editar núcleo de 3 × 3")
        self.setStyleSheet(STYLE + """
            #effective { background:#111922; color:#91e5d7; border-radius:6px; }
        """)
        self.kernel = kernel
        self._operation = operation
        layout = QVBoxLayout(self)
        layout.setSpacing(12)
        matrices = QHBoxLayout()
        matrices.setSpacing(20)
        layout.addLayout(matrices)
        direct = QGridLayout()
        oriented = QGridLayout()
        for grid, title in ((direct, "Pesos del núcleo"), (oriented, "Matriz efectiva")):
            matrices.addLayout(grid, 1)
            heading = QLabel(title)
            heading.setObjectName("heading")
            grid.addWidget(heading, 0, 0, 1, 3)

        self.weights = []
        self.effective = []
        for index in range(9):
            row, col = divmod(index, 3)
            position = f"fila {row + 1}, columna {col + 1}"
            field = _integer(f"Peso, {position}", -999, 999)
            direct.addWidget(field, row + 1, col)
            self.weights.append(field)
            cell = QLabel()
            cell.setObjectName("effective")
            cell.setFixedHeight(field.sizeHint().height())
            cell.setAccessibleName(f"Peso efectivo, {position}")
            cell.setAlignment(Qt.AlignmentFlag.AlignCenter)
            oriented.addWidget(cell, row + 1, col)
            self.effective.append(cell)

        self.mass = QLabel()
        self.mass.setObjectName("value")
        direct.addWidget(self.mass, 4, 0, 1, 3)
        orientation = QLabel({
            "convolution": "Convolución · giro de 180°",
            "correlation": "Correlación · sin giro",
        }[operation])
        orientation.setObjectName("value")
        oriented.addWidget(orientation, 4, 0, 1, 3)

        settings = QHBoxLayout()
        layout.addLayout(settings)
        self.divisor = _integer("Divisor", 1, 99999)
        self.offset = _integer("Desplazamiento", -255, 255)
        for field in (self.divisor, self.offset):
            settings.addWidget(QLabel(field.accessibleName()))
            settings.addWidget(field, 1)
        note = QLabel(
            "Divide la suma ponderada por el divisor y añade el desplazamiento. "
            "Redondea al entero más cercano (los medios hacia arriba) y satura el resultado entre 0 y 255."
        )
        note.setWordWrap(True)
        note.setObjectName("note")
        layout.addWidget(note)

        actions = QHBoxLayout()
        layout.addLayout(actions)
        self.reset = QPushButton("Restaurar valores iniciales")
        self.reset.clicked.connect(self._restore)
        actions.addWidget(self.reset)
        actions.addStretch()
        self.cancel = QPushButton("Cancelar")
        self.cancel.clicked.connect(self.reject)
        actions.addWidget(self.cancel)
        self.confirm = QPushButton("Aceptar")
        self.confirm.setObjectName("primary")
        self.confirm.setDefault(True)
        self.confirm.clicked.connect(self.accept)
        actions.addWidget(self.confirm)

        self._restore()
        self._refresh()
        for field in self.weights:
            field.valueChanged.connect(self._refresh)
        self.resize(640, self.sizeHint().height())

    def _restore(self):
        for i, field in enumerate(self.weights):
            field.setValue(self.kernel.weights[i // 3][i % 3])
        self.divisor.setValue(self.kernel.divisor)
        self.offset.setValue(self.kernel.offset)

    def _candidate(self) -> Kernel:
        weights = tuple(
            tuple(field.value() for field in self.weights[i:i + 3])
            for i in (0, 3, 6)
        )
        return Kernel(weights, self.divisor.value(), self.offset.value())

    def _refresh(self):
        effective = self._candidate().effective(self._operation)
        mass = 0
        for i, cell in enumerate(self.effective):
            weight = effective[i // 3][i % 3]
            cell.setText(str(weight))
            mass += weight
        self.mass.setText(f"Suma de pesos · {mass}")

    def accept(self):
        self.kernel = self._candidate()
        super().accept()
