"""Selección del operador, núcleo y extensión de borde."""

from PyQt6.QtCore import QSignalBlocker, pyqtSignal
from PyQt6.QtWidgets import QComboBox, QHBoxLayout, QLabel, QPushButton, QWidget

from image_processing.app.kernel_editor import KernelEditor
from image_processing.lab.experiment import BORDERS
from image_processing.lab.kernels import METHODS, PRESETS, kernel_name


class KernelControls(QWidget):
    changed = pyqtSignal(str, object, str)

    def __init__(self):
        super().__init__()
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        self.method = QComboBox()
        self.preset = QComboBox()
        self.border = QComboBox()
        for key, name in METHODS.items():
            self.method.addItem(name, key)
        for name in PRESETS:
            self.preset.addItem(name)
        for key, name in BORDERS.items():
            self.border.addItem(name, key)
        for title, box in (("Operación", self.method), ("Núcleo", self.preset), ("Borde", self.border)):
            box.setAccessibleName(title)
            layout.addWidget(QLabel(title))
            layout.addWidget(box)
            layout.addSpacing(8)
            box.currentIndexChanged.connect(self._change)
        self.edit_button = QPushButton("Editar 3 × 3…")
        self.edit_button.clicked.connect(self._edit)
        layout.addWidget(self.edit_button)
        self.reset()

    def reset(self):
        self._custom = None
        with QSignalBlocker(self.preset):
            if self.preset.count() > len(PRESETS):
                self.preset.removeItem(len(PRESETS))

    def sync(self, state):
        self._kernel = state.kernel
        name = kernel_name(state.kernel)
        with QSignalBlocker(self.method), QSignalBlocker(self.preset), QSignalBlocker(self.border):
            if name not in PRESETS:
                self._custom = state.kernel
                if self.preset.findText(name) < 0:
                    self.preset.addItem(name)
            self.method.setCurrentIndex(self.method.findData(state.kernel_method))
            self.preset.setCurrentText(name)
            self.border.setCurrentIndex(self.border.findData(state.border))

    def _change(self):
        kernel = PRESETS.get(self.preset.currentText(), self._custom)
        self.changed.emit(self.method.currentData(), kernel, self.border.currentData())

    def _edit(self):
        operation = self.method.currentData()
        dialog = KernelEditor(self._kernel, operation, self)
        if dialog.exec():
            self.changed.emit(operation, dialog.kernel, self.border.currentData())
        dialog.deleteLater()
