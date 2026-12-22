"""Lectura de los pasos aceptados al resolver el ajuste afín."""

from PyQt6.QtCore import QTimer, Qt
from PyQt6.QtWidgets import (
    QAbstractItemView, QDialog, QHeaderView, QLabel, QPushButton, QTableWidget,
    QTableWidgetItem, QVBoxLayout,
)


def matrix_text(matrix, digits=5):
    return "\n".join("    ".join(f"{v:+z.{digits}f}" for v in row) for row in matrix[:2])


class RegistrationDetail(QDialog):
    def __init__(self, pair, fit, method, parent):
        super().__init__(parent)
        self.setWindowTitle("Registro · Evolución del ajuste")
        self.resize(635, 660)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 16, 18, 16)
        layout.setSpacing(10)
        layout.addWidget(QLabel(method, objectName="brand"))
        equation = "JᵀJ δ = −Jᵀr" if method == "Gauss–Newton" else "(JᵀJ + λ diag(JᵀJ)) δ = −Jᵀr"
        layout.addWidget(QLabel(f"r = I₂(P(x, y)) − I₁(x, y)     ·     {equation}", objectName="note"))
        layout.addWidget(QLabel("P  ·  De referencia a móvil", objectName="heading"))
        for label, transform in (("Generada", pair.truth), ("Estimada", fit.matrix)):
            if transform is not None:
                layout.addWidget(QLabel(f"{label}\n{matrix_text(transform, 7)}", objectName="value"))
        layout.addWidget(QLabel("Ajuste por nivel  ·  Paso 0 y actualizaciones aceptadas", objectName="heading"))
        self.table = QTableWidget(len(fit.history), 5)
        self.table.setHorizontalHeaderLabels(("Nivel", "Paso", "RMSE interior", "Cambio (px)", "λ"))
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table.verticalHeader().hide()
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setStyleSheet("QTableWidget{background:#15202c;gridline-color:#334356;}"
                                "QHeaderView::section{background:#26394b;padding:6px;border:0;}")
        for row, step in enumerate(fit.history):
            values = (step.level, step.iteration, f"{step.rmse:.6g}",
                      f"{step.delta:.5g}" if step.iteration else "—", f"{step.damping:.4g}")
            for column, value in enumerate(values):
                item = QTableWidgetItem(str(value))
                item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                self.table.setItem(row, column, item)
        QTimer.singleShot(0, self.table.scrollToBottom)
        layout.addWidget(self.table, 1)
        note = QLabel("Nivel 0 corresponde a la resolución completa. Compara el RMSE dentro "
                      "de cada nivel. El cambio mide el mayor desplazamiento de las esquinas "
                      "en píxeles de esa escala.", objectName="muted")
        note.setWordWrap(True)
        layout.addWidget(note)
        close = QPushButton("Cerrar")
        close.clicked.connect(self.accept)
        layout.addWidget(close, alignment=Qt.AlignmentFlag.AlignRight)
