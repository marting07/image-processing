"""Inspección de la ecuación normal para cada paso de Lucas–Kanade."""

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QAbstractItemView, QDialog, QHeaderView, QLabel, QPushButton, QTableWidget,
    QTableWidgetItem, QVBoxLayout,
)


class FlowDetail(QDialog):
    def __init__(self, vector, size, parent):
        super().__init__(parent)
        self.setWindowTitle("Flujo óptico · Sistema local")
        self.resize(710, 640)
        self.steps = vector.history
        box = QVBoxLayout(self)
        box.setContentsMargins(18, 16, 18, 16)
        box.setSpacing(10)
        box.addWidget(QLabel(f"Lucas–Kanade    ·    ({vector.x}, {vector.y})    ·    {size} × {size}",
                             objectName="brand"))
        box.addWidget(QLabel("r = I₂(x + u, y + v) − I₁(x, y)     ·    G δ = −Σ r ∇I₁",
                             objectName="note"))
        box.addWidget(QLabel("Selecciona una iteración para ver sus sumas", objectName="heading"))
        self.table = QTableWidget(len(self.steps), 6)
        self.table.setHorizontalHeaderLabels(("Nivel", "Paso", "u inicial", "v inicial", "δu", "δv"))
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table.verticalHeader().hide()
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setStyleSheet("QTableWidget{background:#15202c;gridline-color:#334356;"
                                "selection-background-color:#15524e;selection-color:#c3fff2;}"
                                "QHeaderView::section{background:#26394b;padding:6px;border:0;}")
        for row, step in enumerate(self.steps):
            for column, value in enumerate((step.level, step.iteration, step.u, step.v, step.du, step.dv)):
                item = QTableWidgetItem(str(value) if column < 2 else f"{value:+.5f}")
                item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                self.table.setItem(row, column, item)
        box.addWidget(self.table, 1)
        self.system = QLabel(objectName="note")
        box.addWidget(self.system)
        tip = QLabel("Cada fila usa píxeles del nivel indicado. El nivel 0 corresponde a la "
                     "resolución original. Solo se propaga el último ajuste válido, con el "
                     "desplazamiento duplicado por cada nivel más fino.", objectName="muted")
        tip.setWordWrap(True)
        box.addWidget(tip)
        close = QPushButton("Cerrar")
        close.clicked.connect(self.accept)
        box.addWidget(close, alignment=Qt.AlignmentFlag.AlignRight)
        self.table.currentCellChanged.connect(self._show_step)
        self.table.setCurrentCell(0, 0)

    def _show_step(self, row):
        if row < 0:
            return
        s = self.steps[row]
        det = s.xx * s.yy - s.xy * s.xy
        self.system.setText(
            f"G = Σ ∇I₁ ∇I₁ᵀ    ·    det G = {det:.6g}\n"
            f"{s.xx:.7g} δu  {s.xy:+.7g} δv = {s.bx:.7g}\n"
            f"{s.xy:.7g} δu  {s.yy:+.7g} δv = {s.by:.7g}\n"
            f"Propuesta    (u + δu, v + δv) = ({s.u+s.du:+.5f}, {s.v+s.dv:+.5f}) px"
        )
