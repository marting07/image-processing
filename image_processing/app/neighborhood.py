"""Inspección modal del cálculo local por canal."""

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QColor
from PyQt6.QtWidgets import (
    QAbstractItemView, QComboBox, QDialog, QHBoxLayout, QHeaderView, QLabel,
    QPushButton, QTableWidget, QTableWidgetItem, QVBoxLayout,
)

from image_processing.lab.experiment import BORDERS, OPERATIONS
from image_processing.operations.detail import pixel_detail


class NeighborhoodDialog(QDialog):
    def __init__(self, image, x, y, kind, size, border, parent=None):
        super().__init__(parent)
        self.setModal(True)
        self.setWindowTitle("Cálculo del píxel")
        self.resize(min(860, max(520, 80 * size)), min(638, 274 + 30 * size))
        self._params = image, x, y, kind, size, border
        layout = QVBoxLayout(self)
        layout.setSpacing(10)
        heading = QLabel(f"{OPERATIONS[kind].name} {size} × {size}   ·   Entrada [y, x] = [{y}, {x}]")
        heading.setObjectName("heading")
        layout.addWidget(heading)
        controls = QHBoxLayout()
        layout.addLayout(controls)
        self.channel = QComboBox()
        self.channel.addItems(["Gris"] if image.ndim == 2 else ["R", "G", "B"])
        self.channel.setEnabled(image.ndim == 3)
        self.mode = QComboBox()
        self.mode.addItems(["Valores", "Pesos", "Productos"])
        for name, combo in (("Canal", self.channel), ("Mostrar", self.mode)):
            combo.setAccessibleName(name)
            controls.addWidget(QLabel(name))
            controls.addWidget(combo)
        controls.addStretch()
        controls.addWidget(QLabel(f"Borde de {BORDERS[border].lower()}"))

        self.table = QTableWidget(size, size)
        layout.addWidget(self.table, 1)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.NoSelection)
        self.table.setStyleSheet("""
            QTableWidget { background:#111922; gridline-color:#39495c; border:none; }
            QHeaderView::section, QTableCornerButton::section {
                background:#253140; border:none; padding:4px;
            }
        """)
        radius = size // 2
        self.table.setHorizontalHeaderLabels([str(x + j - radius) for j in range(size)])
        self.table.setVerticalHeaderLabels([str(y + i - radius) for i in range(size)])
        for header, minimum in ((self.table.horizontalHeader(), 48),
                                (self.table.verticalHeader(), 24)):
            header.setMinimumSectionSize(minimum)
            header.setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        legend = QLabel("Columnas x · Filas y    |    Verde · centro    |    Ámbar · fuera de la imagen")
        legend.setObjectName("muted")
        legend.setWordWrap(True)
        layout.addWidget(legend)
        self.summary = QLabel()
        self.summary.setObjectName("note")
        self.summary.setWordWrap(True)
        layout.addWidget(self.summary)
        close = QPushButton("Cerrar")
        close.clicked.connect(self.accept)
        layout.addWidget(close, alignment=Qt.AlignmentFlag.AlignRight)
        self.channel.currentIndexChanged.connect(self._refresh)
        self.mode.currentIndexChanged.connect(self._refresh)
        self._refresh()

    def _refresh(self):
        detail = pixel_detail(*self._params, self.channel.currentIndex())
        _, x, y, _, size, _ = self._params
        radius = size // 2
        mode = self.mode.currentIndex()
        self.table.setAccessibleName(self.mode.currentText())
        metrics = self.table.fontMetrics()
        width = max(48, metrics.horizontalAdvance(str(x + radius)) + 18)
        for i, row in enumerate(detail.rows):
            for j, term in enumerate(row):
                position = x + j - radius, y + i - radius
                origin = "Cero exterior" if term.source is None else f"Entrada {term.source}"
                item = QTableWidgetItem(str((term.value, term.weight, term.product)[mode]))
                width = max(width, metrics.horizontalAdvance(item.text()) + 18)
                item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                item.setToolTip(f"{position} ← {origin}\n{term.value} × {term.weight} = {term.product}")
                if i == j == radius:
                    item.setBackground(QColor("#164741"))
                elif position != term.source:
                    item.setBackground(QColor("#70471a"))
                self.table.setItem(i, j, item)
        self.table.horizontalHeader().setMinimumSectionSize(width)
        self.summary.setText(
            f"Suma de productos ÷ suma de pesos     ·     Canal {self.channel.currentText()}\n"
            f"{detail.total} ÷ {detail.divisor}    →    {detail.result}"
            f"     ·     Valor central de entrada  {detail.rows[radius][radius].value}"
        )
