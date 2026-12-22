"""Comparación de los costes de una fila epipolar y triangulación puntual."""

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QColor
from PyQt6.QtWidgets import (
    QAbstractItemView, QDialog, QHeaderView, QLabel, QPushButton, QTableWidget,
    QTableWidgetItem, QVBoxLayout,
)

from image_processing.operations.depth import distance
from image_processing.operations.disparity import costs_at


STATUS = ("Correspondencia válida", "Ventana o búsqueda incompleta",
          "Mínimo empatado", "Sin retorno al mismo píxel")


class StereoDetail(QDialog):
    def __init__(self, pair, data, search, x, y, calibration, parent):
        super().__init__(parent)
        self.setWindowTitle("Estéreo · Cálculo por píxel")
        self.resize(620, 670)
        box = QVBoxLayout(self)
        box.setContentsMargins(18, 16, 18, 16)
        box.setSpacing(10)
        n = search.size
        name = search.metric.upper()
        box.addWidget(QLabel(f"Izquierda ({x}, {y})   ·   Ventana {n} × {n}", objectName="brand"))
        formula = "Σ |L − R|" if name == "SAD" else "Σ (L − R)²"
        box.addWidget(QLabel(f"{name}(d) = {formula}     ·     x der. = {x} − d     ·     y = {y}", objectName="note"))
        costs = costs_at(pair.left, pair.right, x, y, size=n, maximum=search.maximum,
                         metric=search.metric)
        matches = data.matches
        best = int(matches.cost[y, x])
        self.table = QTableWidget(len(costs), 4)
        self.table.setHorizontalHeaderLabels(("d (px)", "x derecha", name, "d de regreso"))
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table.verticalHeader().hide()
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.NoSelection)
        self.table.setStyleSheet("QTableWidget{background:#15202c;gridline-color:#334356;}"
                                "QHeaderView::section{background:#26394b;padding:6px;border:0;}")
        for d, cost in enumerate(costs):
            reverse = int(matches.reverse[y, x - d]) if cost is not None else -1
            row = (d, x - d if cost is not None else "—", cost if cost is not None else "—",
                   reverse if reverse >= 0 else "—")
            for column, value in enumerate(row):
                item = QTableWidgetItem(str(value))
                item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                if cost == best:
                    item.setBackground(QColor("#15524e"))
                self.table.setItem(d, column, item)
        box.addWidget(self.table, 1)
        box.addWidget(QLabel("Verde = mínimo local. Solo se acepta un mínimo único con regreso exacto.",
                             objectName="muted"))
        d = int(matches.disparity[y, x])
        text = STATUS[int(matches.status[y, x])]
        if d >= 0:
            text += f"    ·    d = {x} − {x-d} = {d} px"
            if not d:
                text += "\nSin profundidad finita para d = 0."
            elif calibration is not None:
                f, b = calibration
                text += f"\nZ = f B / d = {f:g} × {b:g} / (1000 × {d}) = {distance(d, f, b):.6g} m"
            else:
                text += "\nIntroduce la calibración para estimar Z."
        self.result = QLabel(text, objectName="note")
        box.addWidget(self.result)
        close = QPushButton("Cerrar")
        close.clicked.connect(self.accept)
        box.addWidget(close, alignment=Qt.AlignmentFlag.AlignRight)
