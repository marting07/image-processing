"""Matrices y cuantización de un píxel de la entrada activa."""

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QComboBox, QDialog, QGridLayout, QHBoxLayout, QLabel, QPushButton, QVBoxLayout,
)

from image_processing.lab.experiment import BORDERS
from image_processing.operations.convolution import pixel_terms


def _matrix(layout, title):
    column = QVBoxLayout()
    layout.addLayout(column, 1)
    column.addWidget(QLabel(title), alignment=Qt.AlignmentFlag.AlignCenter)
    grid = QGridLayout()
    grid.setSpacing(2)
    column.addLayout(grid)
    cells = []
    for i in range(3):
        row = []
        for j in range(3):
            cell = QLabel()
            cell.setMinimumSize(53, 34)
            cell.setAlignment(Qt.AlignmentFlag.AlignCenter)
            cell.setAccessibleName(f"{title}, fila {i + 1}, columna {j + 1}")
            grid.addWidget(cell, i, j)
            row.append(cell)
        cells.append(row)
    return cells


class KernelDetail(QDialog):
    def __init__(self, image, x, y, kernel, operation, border, parent=None):
        super().__init__(parent)
        if len(kernel.weights) != 3:
            raise ValueError("El desglose requiere un núcleo de 3 × 3.")
        self.setModal(True)
        self.setWindowTitle("Cálculo del píxel")
        self._params = image, x, y, kernel, operation, border
        layout = QVBoxLayout(self)
        layout.setSpacing(12)
        name = ("Convolución · giro de 180°" if operation == "convolution"
                else "Correlación · sin giro")
        self.heading = QLabel(f"{name}    ·    Entrada [y, x] = [{y}, {x}]")
        self.heading.setObjectName("heading")
        layout.addWidget(self.heading)

        controls = QHBoxLayout()
        layout.addLayout(controls)
        controls.addWidget(QLabel("Canal"))
        self.channel = QComboBox()
        self.channel.setAccessibleName("Canal")
        self.channel.addItems(["Gris"] if image.ndim == 2 else ["R", "G", "B"])
        self.channel.setEnabled(image.ndim == 3)
        controls.addWidget(self.channel)
        controls.addStretch()
        controls.addWidget(QLabel(f"Borde de {BORDERS[border].lower()}"))

        matrices = QHBoxLayout()
        layout.addLayout(matrices)
        self.values = _matrix(matrices, "Entrada")
        matrices.addWidget(QLabel("×"))
        self.weights = _matrix(matrices, "Pesos efectivos")
        matrices.addWidget(QLabel("="))
        self.products = _matrix(matrices, "Productos")
        legend = QLabel("Verde · centro     Ámbar · exterior     Pasa el cursor para ver el origen (x, y).")
        legend.setObjectName("muted")
        layout.addWidget(legend)
        self.summary = QLabel()
        self.summary.setObjectName("note")
        layout.addWidget(self.summary)
        close = QPushButton("Cerrar")
        close.clicked.connect(self.accept)
        layout.addWidget(close, alignment=Qt.AlignmentFlag.AlignRight)
        self.channel.currentIndexChanged.connect(self._refresh)
        self._refresh()

    def _refresh(self):
        rows = pixel_terms(*self._params, self.channel.currentIndex())
        _, x, y, kernel, _, _ = self._params
        row_sums = []
        for i, row in enumerate(rows):
            subtotal = 0
            for j, term in enumerate(row):
                subtotal += term.product
                position = x + j - 1, y + i - 1
                source = "Cero exterior" if term.source is None else f"Entrada {term.source}"
                color = "#111922"
                if i == j == 1:
                    color = "#164741"
                elif position != term.source:
                    color = "#70471a"
                for cells, text in ((self.values, str(term.value)),
                                    (self.weights, f"{term.weight:+d}"),
                                    (self.products, f"{term.product:+d}")):
                    cell = cells[i][j]
                    cell.setText(text)
                    cell.setMinimumWidth(max(53, cell.fontMetrics().horizontalAdvance(text) + 12))
                    cell.setStyleSheet(f"background:{color}; padding:4px;")
                    cell.setToolTip(f"{position} ← {source}\n"
                                    f"{term.value} × ({term.weight:+d}) = {term.product:+d}")
            row_sums.append(subtotal)
        total = sum(row_sums)
        self.summary.setText(
            f"Por filas    {row_sums[0]:+d}    {row_sums[1]:+d}    {row_sums[2]:+d}\n"
            f"Suma de productos {total:+d}    ·    Divisor {kernel.divisor}"
            f"    ·    Desplazamiento {kernel.offset:+d}\n"
            f"{total:+d} ÷ {kernel.divisor} {kernel.offset:+d}"
            f"    →    Redondeo (medios hacia arriba) {kernel.rounded(total)}\n"
            f"Saturación [0, 255]    →    {self.channel.currentText()} = {kernel.quantize(total)}"
        )
