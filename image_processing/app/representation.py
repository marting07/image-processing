"""Inspector de tripletas y representación PPM del original RGB."""

from functools import partial
from io import BytesIO
from re import finditer

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QApplication, QDialog, QGridLayout, QHBoxLayout, QLabel, QPushButton, QSpinBox, QVBoxLayout,
)

from image_processing.adapters.images import to_qimage
from image_processing.adapters.ppm import read_p3
from image_processing.app.canvas import ImageCanvas
from image_processing.lab.representation import EXAMPLE_P3, patch_text, sample_p3
from image_processing.operations.color import gray_value


def _highlight(text, index):
    """Resalta una tripleta en el P3 canónico generado por sample_p3."""
    header, width_height, maximum, data = text.split("\n", 3)
    tokens = list(finditer(r"[0-9]+", data))
    start, end = tokens[3 * index].start(), tokens[3 * index + 2].end()
    return (
        f"<pre style='margin:0'>{header}\n{width_height}\n{maximum}\n{data[:start]}"
        f"<span style='background:#68e4cd;color:#102a29'>{data[start:end]}</span>"
        f"{data[end:].rstrip()}</pre>"
    )


class RepresentationDialog(QDialog):
    """El usuario edita una copia de seis píxeles como máximo."""

    def __init__(self, image, x, y, parent):
        super().__init__(parent)
        self.setWindowTitle("Visión I · Representación de imágenes")
        self.resize(1080, 690)
        self.source = None
        self.image = image
        self.original_frame = to_qimage(image)
        self.position = x, y
        self.example = read_p3(BytesIO(EXAMPLE_P3.encode("ascii")), max_pixels=6)
        self.example_frame = to_qimage(self.example)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 16, 18, 16)
        layout.setSpacing(14)
        top = QHBoxLayout()
        top.addWidget(QLabel("Matriz RGB y PPM", objectName="brand"))
        top.addStretch()
        self.original_button = QPushButton("Imagen original", checkable=True)
        self.example_button = QPushButton("Seis colores", checkable=True)
        for button in (self.original_button, self.example_button):
            button.setAutoDefault(False)
            top.addWidget(button)
        self.original_button.clicked.connect(lambda: self._source(False))
        self.example_button.clicked.connect(lambda: self._source(True))
        layout.addLayout(top)

        body = QHBoxLayout()
        body.setSpacing(18)
        layout.addLayout(body, 1)
        left = QVBoxLayout()
        left.setSpacing(8)
        self.shape = QLabel(objectName="heading")
        left.addWidget(self.shape)
        self.canvas = ImageCanvas()
        self.canvas.setAccessibleName("Elegir píxel en la fuente RGB")
        self.canvas.setMinimumSize(340, 320)
        self.canvas.pixelSelected.connect(self._sample)
        left.addWidget(self.canvas, 1)
        nav = QHBoxLayout()
        self.location = QLabel(objectName="muted")
        nav.addWidget(self.location, 1)
        for name, action in (("−", self.canvas.zoom_out), ("+", self.canvas.zoom_in),
                             ("Ajustar", self.canvas.fit_image)):
            button = QPushButton(name)
            button.setAutoDefault(False)
            button.clicked.connect(action)
            nav.addWidget(button)
        left.addLayout(nav)
        body.addLayout(left, 1)

        right = QVBoxLayout()
        right.setSpacing(9)
        body.addLayout(right)
        self.title = QLabel(objectName="heading")
        right.addWidget(self.title)
        colors = QGridLayout()
        colors.setSpacing(6)
        self.cells = []
        for i in range(6):
            cell = QPushButton()
            cell.setAutoDefault(False)
            cell.setMinimumSize(142, 76)
            cell.clicked.connect(partial(self._select, i))
            self.cells.append(cell)
            colors.addWidget(cell, *divmod(i, 3))
        right.addLayout(colors)
        self.address = QLabel(objectName="heading")
        right.addWidget(self.address)
        controls = QHBoxLayout()
        self.channels = []
        for name, color in zip("RGB", ("#ff807c", "#5ee2b4", "#78abff"), strict=True):
            label = QLabel(name)
            label.setStyleSheet(f"font-weight:bold;color:{color}")
            controls.addWidget(label)
            box = QSpinBox()
            box.setAccessibleName(f"Canal {name}")
            box.setRange(0, 255)
            box.valueChanged.connect(self._edit)
            controls.addWidget(box, 1)
            self.channels.append(box)
        self.reset = QPushButton("Restaurar")
        self.reset.setAutoDefault(False)
        self.reset.clicked.connect(self._restore)
        controls.addWidget(self.reset)
        right.addLayout(controls)
        self.gray = QLabel(objectName="note")
        right.addWidget(self.gray)
        tools = QHBoxLayout()
        tools.addWidget(QLabel("PPM de la muestra · P3 ASCII", objectName="heading"))
        tools.addStretch()
        self.copy = QPushButton("Copiar P3")
        self.copy.setAutoDefault(False)
        self.copy.clicked.connect(self._copy)
        tools.addWidget(self.copy)
        right.addLayout(tools)
        self.code = QLabel()
        self.code.setTextFormat(Qt.TextFormat.RichText)
        self.code.setStyleSheet("background:#101821;border-radius:6px;padding:12px;"
                                "color:#d6edf5;font-family:monospace;font-size:15px")
        self.code.setMinimumHeight(124)
        right.addWidget(self.code)
        self.storage = QLabel(objectName="muted")
        right.addWidget(self.storage)
        right.addStretch()
        bottom = QHBoxLayout()
        self.hint = QLabel(objectName="muted")
        self.hint.setWordWrap(True)
        bottom.addWidget(self.hint, 1)
        close = QPushButton("Volver")
        close.clicked.connect(self.reject)
        bottom.addWidget(close)
        layout.addLayout(bottom)
        self._source(False)

    def _source(self, example):
        self.original_button.setChecked(not example)
        self.example_button.setChecked(example)
        source = self.example if example else self.image
        if source is self.source:
            return
        self.source = source
        h, w = self.source.shape[:2]
        self.shape.setText(f"Fuente RGB    ·    {w} × {h} px    ·    {w*h*3:,} bytes".replace(",", " "))
        self.canvas.set_image(self.example_frame if example else self.original_frame)
        x, y = (0, 0) if example else self.position
        self._sample(x, y)

    def _sample(self, x, y):
        self.patch = sample_p3(self.source, x, y)
        self.pixels = self.patch.pixels.copy()
        h, w = self.pixels.shape[:2]
        self.title.setText(f"Muestra    ·    {h} × {w} × 3    ·    filas, columnas, canales")
        self._select((y - self.patch.y) * 3 + x - self.patch.x)

    def _select(self, index):
        self.row, self.column = divmod(index, 3)
        x, y = self.patch.x + self.column, self.patch.y + self.row
        self.canvas.select_pixel(x, y)
        if self.source is self.image:
            self.position = x, y
        self.location.setText(f"Fuente [fila, columna] = [{y}, {x}]")
        self.address.setText(f"Muestra [{self.row}, {self.column}]    ·    Editar copia")
        for box, value in zip(self.channels, self.pixels[self.row, self.column], strict=True):
            box.blockSignals(True)
            box.setValue(int(value))
            box.blockSignals(False)
        self._render()

    def _edit(self):
        self.pixels[self.row, self.column] = [box.value() for box in self.channels]
        self._render()

    def _restore(self):
        self.pixels = self.patch.pixels.copy()
        self._select(self.row * 3 + self.column)

    def _render(self):
        h, w = self.pixels.shape[:2]
        for i, cell in enumerate(self.cells):
            row, col = divmod(i, 3)
            cell.setVisible(row < h and col < w)
            if row >= h or col >= w:
                continue
            r, g, b = map(int, self.pixels[row, col])
            cell.setText(f"[{row}, {col}]\n{r}   {g}   {b}")
            fg = "#10151d" if 299*r + 587*g + 114*b >= 130000 else "#ffffff"
            edge = f"3px solid {fg}" if (row, col) == (self.row, self.column) else "none"
            cell.setStyleSheet(f"QPushButton{{color:{fg};background:rgb({r},{g},{b});"
                               f"font-weight:bold;border:{edge};border-radius:6px}}"
                               "QPushButton:focus{border:3px dashed #68e4cd}")
        r, g, b = (box.value() for box in self.channels)
        self.gray.setText(f"#{r:02X}{g:02X}{b:02X}    ·    Gris = ({r} + {g} + {b}) / 3 ≈ {gray_value(r, g, b)}")
        self.text = patch_text(self.pixels)
        self.code.setText(_highlight(self.text, self.row * w + self.column))
        self.storage.setText(f"{h*w} píxeles    ·    {h*w*3} bytes RGB    ·    {len(self.text)} bytes en P3")
        self.reset.setEnabled(self.text != self.patch.text)
        self.hint.setText("Haz clic en la fuente para tomar otra muestra. Al cambiar de muestra se descartan las ediciones.")

    def _copy(self):
        QApplication.clipboard().setText(self.text)
        self.hint.setText("PPM P3 copiado. Puedes guardarlo como texto ASCII con extensión .ppm.")
