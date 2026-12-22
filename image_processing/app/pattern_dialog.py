"""Selección de patrones deterministas y sus dimensiones."""

from PyQt6.QtWidgets import (
    QComboBox, QDialog, QDialogButtonBox, QFormLayout, QSpinBox,
)

PATTERNS = {
    "waves": "Ondas RGB",
    "bars": "Barras RGB",
    "impulse": "Impulso",
    "ramp": "Rampa",
    "checkerboard": "Tablero",
}


class PatternDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Generar patrón")
        self.setMinimumWidth(340)
        layout = QFormLayout(self)
        layout.setSpacing(12)
        self.kind = QComboBox()
        for key, label in PATTERNS.items():
            self.kind.addItem(label, key)
        layout.addRow("Patrón", self.kind)
        self.width_px, self.height_px = QSpinBox(), QSpinBox()
        for name, box in (("Ancho", self.width_px), ("Alto", self.height_px)):
            box.setRange(1, 1024)
            box.setSuffix(" px")
            layout.addRow(name, box)
        self.kind.currentIndexChanged.connect(self._set_size)
        self._set_size()
        buttons = QDialogButtonBox()
        buttons.addButton("Cancelar", QDialogButtonBox.ButtonRole.RejectRole)
        buttons.addButton("Generar", QDialogButtonBox.ButtonRole.AcceptRole).setObjectName("primary")
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addRow(buttons)

    def _set_size(self):
        impulse = self.kind.currentData() == "impulse"
        self.width_px.setValue(5 if impulse else 640)
        self.height_px.setValue(5 if impulse else 448)

    def parameters(self):
        return self.kind.currentData(), self.width_px.value(), self.height_px.value()
