"""Lectura de coordenadas y vecindad del píxel seleccionado."""

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QGridLayout, QHBoxLayout, QLabel, QPushButton, QSpinBox, QVBoxLayout, QWidget,
)

from image_processing.lab.session import Session
from image_processing.operations.color import gray_value


class Inspector(QWidget):
    selected = pyqtSignal(int, int)

    def __init__(self):
        super().__init__()
        self.setFixedWidth(284)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 14, 18, 14)
        layout.setSpacing(12)
        layout.addWidget(QLabel("Inspector de píxel", objectName="heading"))
        coords = QHBoxLayout()
        self.x, self.y = QSpinBox(), QSpinBox()
        for name, box in (("X", self.x), ("Y", self.y)):
            box.setAccessibleName("Columna X" if name == "X" else "Fila Y")
            box.setKeyboardTracking(False)
            box.valueChanged.connect(self._move)
            coords.addWidget(QLabel(name))
            coords.addWidget(box, 1)
        layout.addLayout(coords)
        sample = QHBoxLayout()
        self.swatch = QLabel()
        self.swatch.setFixedSize(40, 40)
        self.sample = QLabel("Sin selección", objectName="value")
        sample.addWidget(self.swatch)
        sample.addWidget(self.sample, 1)
        layout.addLayout(sample)
        self.channels = []
        bars = QGridLayout()
        for i, (name, color) in enumerate(zip(("R", "G", "B"), ("#ff807c", "#5ee2b4", "#78abff"))):
            value = QLabel()
            value.setFixedWidth(32)
            value.setAlignment(Qt.AlignmentFlag.AlignRight)
            rail = QWidget()
            rail.setFixedSize(180, 6)
            rail.setStyleSheet("background:#303b4a; border-radius:3px")
            fill = QWidget(rail)
            fill.setStyleSheet(f"background:{color}; border-radius:2px")
            label = QLabel(name)
            label.setStyleSheet(f"color:{color};font-weight:bold")
            bars.addWidget(label, i, 0)
            bars.addWidget(rail, i, 1)
            bars.addWidget(value, i, 2)
            self.channels.append((label, fill, value))
        layout.addLayout(bars)
        self.formula = QLabel(objectName="note")
        self.formula.setWordWrap(True)
        layout.addWidget(self.formula)
        layout.addSpacing(6)
        self.title = QLabel("Matriz local · 5 × 5", objectName="heading")
        layout.addWidget(self.title)
        cells = QGridLayout()
        cells.setSpacing(4)
        self.cells = []
        for i in range(25):
            label = QLabel("–")
            label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            label.setFixedSize(46, 30)
            cells.addWidget(label, *divmod(i, 5))
            self.cells.append(label)
        layout.addLayout(cells)
        self.hint = QLabel(objectName="muted")
        self.hint.setMinimumHeight(20)
        layout.addWidget(self.hint)
        self.representation = QPushButton("Matriz RGB y PPM…")
        self.representation.setToolTip("Explorar las tripletas de la imagen original y su representación P3")
        layout.addWidget(self.representation)
        layout.addStretch()

    def _move(self):
        self.selected.emit(self.x.value(), self.y.value())

    def inspect(self, session: Session):
        x, y = session.x, session.y
        original = session.original
        h, w = original.shape[:2]
        for box, n, pos in ((self.x, w, x), (self.y, h, y)):
            box.blockSignals(True)
            box.setRange(0, n - 1)
            box.setValue(pos)
            box.blockSignals(False)
        rgb = original.ndim == 3
        self.representation.setEnabled(rgb)
        color = tuple(map(int, original[y, x])) if rgb else (int(original[y, x]),) * 3
        hex_color = "#%02X%02X%02X" % color
        self.swatch.setStyleSheet(f"background:{hex_color};border-radius:8px;border:1px solid #566271")
        self.sample.setText(f"{hex_color}   ·   Original")
        for i, (label, fill, number) in enumerate(self.channels):
            label.setText("RGB"[i] if rgb else ("I" if i == 0 else ""))
            enabled = rgb or i == 0
            number.setText(str(color[i]) if enabled else "")
            fill.setFixedSize(round(180 * color[i] / 255) if enabled else 0, 6)
            label.setVisible(enabled)
            number.setVisible(enabled)
            fill.parentWidget().setVisible(enabled)
        gray = gray_value(*color)
        self.formula.setText(
            f"Gris = ({color[0]} + {color[1]} + {color[2]}) / 3 ≈ {gray}"
            if rgb else f"Intensidad en [{y}, {x}] = {gray}"
        )
        self.hint.setText("Promedio RGB · [fila, columna]" if session.view.ndim == 3
                          else "Intensidad · [fila, columna]")
        for i, cell in enumerate(self.cells):
            row, col = y + i // 5 - 2, x + i % 5 - 2
            if not (0 <= row < h and 0 <= col < w):
                cell.setText("–")
                cell.setStyleSheet("color:#708096;background:#1b2430;border-radius:4px")
                continue
            pixel = session.view[row, col]
            v = int(pixel) if session.view.ndim == 2 else gray_value(*pixel)
            fg = "#10151d" if v > 140 else "#ffffff"
            border = "2px solid #25d7c2" if i == 12 else "none"
            cell.setText(str(v))
            cell.setStyleSheet(f"color:{fg};background:rgb({v},{v},{v});border:{border};border-radius:4px")
