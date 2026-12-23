"""Pares de control y puntos independientes para comprobar una homografía."""

from math import isfinite

from PyQt6.QtCore import QSignalBlocker, Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QAbstractItemView, QHBoxLayout, QHeaderView, QPushButton, QStyledItemDelegate, QTableWidget, QTableWidgetItem,
    QVBoxLayout, QWidget,
)

from image_processing.lab.mappings import Correspondence, example_pairs


class CoordinateDelegate(QStyledItemDelegate):
    """Redondea solo el texto mostrado. El editor conserva la precisión del dato."""

    def displayText(self, value, locale):
        try:
            return f"{float(str(value).replace(',', '.')):.5g}"
        except ValueError:
            return str(value)


class PointTable(QWidget):
    changed = pyqtSignal()
    selected = pyqtSignal()

    def __init__(self, width, height):
        super().__init__()
        self.size_xy = width, height
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        self.table = QTableWidget(0, 5)
        self.table.setItemDelegate(CoordinateDelegate(self.table))
        self.table.setAccessibleName("Correspondencias de origen a destino")
        self.table.setHorizontalHeaderLabels(("x", "y", "x′", "y′", "Reserva"))
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table.verticalHeader().setDefaultSectionSize(25)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setMinimumHeight(145)
        self.table.setStyleSheet(
            "QTableWidget{background:#15202c;gridline-color:#334356;"
            "selection-background-color:#185a55;selection-color:#d3fffa}"
            "QHeaderView{background:#15202c}"
            "QHeaderView::section{background:#26394b;padding:4px;border:0}"
            "QLineEdit{background:#101821;color:white}"
            "QTableWidget::indicator{border:1px solid #758399;border-radius:3px;background:#12212c}"
            "QTableWidget::indicator:checked{background:#ffd269;border:1px solid #ffe5a5}"
            "QTableCornerButton::section{background:#26394b;border:0}"
        )
        layout.addWidget(self.table)
        self.table.itemChanged.connect(self.changed)
        self.table.currentCellChanged.connect(self.selected)
        row = QHBoxLayout()
        self.add = QPushButton("+ Par")
        self.remove = QPushButton("Quitar")
        self.reset = QPushButton("Ejemplo")
        for button in (self.add, self.remove, self.reset):
            button.setAutoDefault(False)
            row.addWidget(button)
        layout.addLayout(row)
        self.add.clicked.connect(self._add)
        self.remove.clicked.connect(self._remove)
        self.reset.clicked.connect(self.example)
        self.example()

    def example(self):
        self.populate(example_pairs(*self.size_xy))

    def populate(self, pairs):
        with QSignalBlocker(self.table):
            self.table.setRowCount(0)
            for pair in pairs:
                self._append(pair)
            self.table.setCurrentCell(0, 0)
        self._notify()

    def _append(self, pair):
        row = self.table.rowCount()
        self.table.insertRow(row)
        for col, n in enumerate((*pair.source, *pair.target)):
            self.table.setItem(row, col, QTableWidgetItem(str(n)))
        item = QTableWidgetItem()
        item.setFlags(Qt.ItemFlag.ItemIsUserCheckable | Qt.ItemFlag.ItemIsEnabled |
                      Qt.ItemFlag.ItemIsSelectable)
        item.setCheckState(Qt.CheckState.Checked if pair.reserved else Qt.CheckState.Unchecked)
        self.table.setItem(row, 4, item)

    def _notify(self):
        self.add.setEnabled(self.table.rowCount() < 16)
        self.remove.setEnabled(self.table.rowCount() > 4)
        self.changed.emit()

    def _add(self):
        with QSignalBlocker(self.table):
            self._append(Correspondence((0, 0), (0, 0)))
            self.table.setCurrentCell(self.table.rowCount()-1, 0)
        self._notify()

    def _remove(self):
        with QSignalBlocker(self.table):
            self.table.removeRow(self.table.currentRow())
        self._notify()

    def place(self, x, y, target):
        row = self.table.currentRow()
        if row < 0:
            return
        with QSignalBlocker(self.table):
            col = 2 if target else 0
            self.table.item(row, col).setText(str(x))
            self.table.item(row, col+1).setText(str(y))
        self.changed.emit()

    def pairs(self):
        result = []
        for row in range(self.table.rowCount()):
            try:
                coords = [float(self.table.item(row, col).text().replace(",", "."))
                          for col in range(4)]
                if not all(isfinite(n) and abs(n) <= 1e9 for n in coords):
                    raise ValueError
            except ValueError:
                raise ValueError(f"Par {row+1} · Usa coordenadas finitas entre −10⁹ y 10⁹.") from None
            reserved = self.table.item(row, 4).checkState() == Qt.CheckState.Checked
            x, y, u, v = coords
            result.append(Correspondence((x, y), (u, v), reserved))
        return tuple(result)
