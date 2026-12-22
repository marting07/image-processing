"""Edición de homografías directas y composición de transformaciones afines."""

from math import isfinite

from PyQt6.QtCore import QSignalBlocker, Qt
from PyQt6.QtWidgets import (
    QComboBox, QDialog, QGridLayout, QHBoxLayout, QLabel, QLineEdit,
    QPushButton, QVBoxLayout,
)

from image_processing.app.style import STYLE
from image_processing.operations.matrix import IDENTITY, Matrix, affine, inverse, matrix


PARAMETERS = (
    ("tx", "Traslación X (px)", "0"), ("sx", "Escala X", "1"),
    ("shear_x", "Cizalla X (°)", "0"), ("angle", "Giro horario (°)", "0"),
    ("ty", "Traslación Y (px)", "0"), ("sy", "Escala Y", "1"),
    ("shear_y", "Cizalla Y (°)", "0"),
)


def display_number(value):
    """Deja margen para el exponente en campos de tamaño compacto."""
    if not value:
        return "0"
    return f"{value:.7g}" if 1e-4 <= abs(value) < 1e7 else f"{value:.4g}"


class Coefficient(QLineEdit):
    """Al editar muestra todos los dígitos que respaldan la vista abreviada."""

    def __init__(self):
        super().__init__()
        self.exact = None
        self.textChanged.connect(self._edited)

    def _edited(self):
        self.exact = None
        self.setToolTip("")

    def show_number(self, value):
        self.exact = float(value)
        self.setToolTip(repr(self.exact))
        with QSignalBlocker(self):
            self.setText(repr(self.exact) if self.hasFocus() else display_number(self.exact))
            self.setCursorPosition(0)

    def focusInEvent(self, event):
        super().focusInEvent(event)
        if self.exact is not None:
            self.show_number(self.exact)
            self.selectAll()

    def focusOutEvent(self, event):
        super().focusOutEvent(event)
        try:
            value = _number(self)
        except ValueError:
            return
        self.show_number(value)


def _number(field: QLineEdit) -> float:
    if isinstance(field, Coefficient) and field.exact is not None:
        return field.exact
    try:
        number = float(field.text().replace(",", "."))
        if isfinite(number):
            return number
    except ValueError:
        pass
    raise ValueError(f"Introduce un número finito en {field.accessibleName()}.")


class MatrixEditor(QDialog):
    def __init__(self, width: int, height: int, initial: Matrix, parent=None):
        super().__init__(parent)
        self.setModal(True)
        self.setWindowTitle("Editar transformación")
        self.setStyleSheet(STYLE + """
            QLineEdit { background:#253140; border:1px solid #39495c;
                        border-radius:5px; padding:6px; }
            QLineEdit:read-only { background:#111922; color:#91e5d7; }
            QLineEdit:focus { border-color:#75e2d3; }
            #error { color:#ffb199; }
        """)
        self._size = width, height
        self.value = initial
        layout = QVBoxLayout(self)
        layout.setSpacing(10)
        matrices = QHBoxLayout()
        matrices.setSpacing(18)
        layout.addLayout(matrices)
        self.direct = self._grid(matrices, "Directa · entrada → salida", False)
        self.reverse = self._grid(matrices, "Inversa · salida → entrada", True)
        hint = QLabel("Edita los nueve coeficientes o genera una nueva matriz con los controles inferiores.")
        hint.setObjectName("muted")
        layout.addWidget(hint)

        title = QLabel("Composición afín")
        title.setObjectName("heading")
        layout.addWidget(title)
        form = QGridLayout()
        layout.addLayout(form)
        self.params = {}
        for i, (key, label, default) in enumerate(PARAMETERS):
            row, col = divmod(i, 4)
            field = QLineEdit(default)
            field.setAccessibleName(label)
            self.params[key] = field
            form.addWidget(QLabel(label), row * 2, col)
            form.addWidget(field, row * 2 + 1, col)
            field.textChanged.connect(self._pending)
        self.pivot = QComboBox()
        self.pivot.setAccessibleName("Pivote")
        self.pivot.addItems(["Centro de imagen", "Origen (0, 0)"])
        self.pivot.currentIndexChanged.connect(self._pending)
        form.addWidget(QLabel("Pivote"), 2, 3)
        form.addWidget(self.pivot, 3, 3)
        compose = QHBoxLayout()
        layout.addLayout(compose)
        order = QLabel("Orden de aplicación · cizalla → escala → giro → traslación")
        order.setObjectName("muted")
        compose.addWidget(order)
        compose.addStretch()
        self.generate = QPushButton("Generar matriz")
        self.generate.clicked.connect(self._compose)
        compose.addWidget(self.generate)

        self.message = QLabel()
        self.message.setObjectName("error")
        self.message.setWordWrap(True)
        layout.addWidget(self.message)
        actions = QHBoxLayout()
        layout.addLayout(actions)
        self.reset = QPushButton("Restaurar identidad")
        self.reset.clicked.connect(self._reset)
        actions.addWidget(self.reset)
        actions.addStretch()
        cancel = QPushButton("Cancelar")
        cancel.clicked.connect(self.reject)
        actions.addWidget(cancel)
        self.confirm = QPushButton("Usar matriz")
        self.confirm.setObjectName("primary")
        self.confirm.clicked.connect(self.accept)
        actions.addWidget(self.confirm)
        self._load(initial)
        self.resize(840, self.sizeHint().height())
        self.confirm.setFocus()

    def _grid(self, layout, title, readonly):
        grid = QGridLayout()
        layout.addLayout(grid)
        heading = QLabel(title)
        heading.setObjectName("heading")
        grid.addWidget(heading, 0, 0, 1, 3)
        cells = []
        for i in range(9):
            row, col = divmod(i, 3)
            cell = QLineEdit() if readonly else Coefficient()
            cell.setAlignment(Qt.AlignmentFlag.AlignRight)
            cell.setReadOnly(readonly)
            cell.setAccessibleName(f"{title.split()[0]}, fila {row + 1}, columna {col + 1}")
            if not readonly:
                cell.textChanged.connect(cell.setToolTip)
                cell.textChanged.connect(self._validate)
            grid.addWidget(cell, row + 1, col)
            cells.append(cell)
        return cells

    def _load(self, value):
        for i, field in enumerate(self.direct):
            field.show_number(value[i // 3][i % 3])
        self._validate()

    def _reset(self):
        for key, _, default in PARAMETERS:
            self.params[key].setText(default)
        self.pivot.setCurrentIndex(0)
        self._load(IDENTITY)

    def _pending(self):
        self.confirm.setEnabled(False)
        self.generate.setDefault(True)
        self.message.setText("Pulsa «Generar matriz» para incorporar los parámetros o edita la matriz directa.")

    def _compose(self):
        try:
            values = {key: _number(field) for key, field in self.params.items()}
            result = affine(*self._size, centered=self.pivot.currentIndex() == 0, **values)
        except ValueError as error:
            self.message.setText(str(error))
            return
        self._load(result)
        self.confirm.setFocus()

    def _validate(self):
        self.confirm.setDefault(True)
        try:
            entries = [_number(field) for field in self.direct]
            candidate = matrix([entries[i:i + 3] for i in (0, 3, 6)])
            backward = inverse(candidate)
        except ValueError as error:
            self.message.setText(str(error))
            self.confirm.setEnabled(False)
            for cell in self.reverse:
                cell.clear()
                cell.setToolTip("")
            return None
        for i, cell in enumerate(self.reverse):
            number = backward[i // 3][i % 3]
            cell.setText(display_number(number))
            cell.setToolTip(repr(number))
        self.message.clear()
        self.confirm.setEnabled(True)
        return candidate

    def accept(self):
        if self.confirm.isEnabled():
            candidate = self._validate()
            if candidate is not None:
                self.value = candidate
                super().accept()
