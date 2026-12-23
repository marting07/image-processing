"""Imagen integral, cuatro prefijos y comprobación directa de la región."""

from PyQt6.QtCore import QSignalBlocker, Qt
from PyQt6.QtGui import QImage
from PyQt6.QtWidgets import (
    QComboBox, QDialog, QGridLayout, QHBoxLayout, QLabel, QProgressBar, QPushButton,
    QSpinBox, QVBoxLayout, QWidget,
)

from image_processing.adapters import jobs
from image_processing.adapters.images import to_qimage
from image_processing.app.integral_canvas import IntegralCanvas
from image_processing.lab.integral_study import inspect_region
from image_processing.operations.integral import clipped_box


def _spin(name):
    box = QSpinBox()
    box.setAccessibleName(name)
    box.setKeyboardTracking(False)
    box.setMinimumWidth(72)
    return box


class IntegralDialog(QDialog):
    def __init__(self, image, worker, source, parent, *, experimenting):
        super().__init__(parent)
        self.setWindowTitle("Visión I · Imágenes integrales")
        self.resize(1190, 800)
        self.worker = worker
        h, w = image.shape[:2]
        x, y = max(w - 512, 0) // 2, max(h - 512, 0) // 2
        self.image = image[y:y + 512, x:x + 512]
        self.full = image.shape == self.image.shape
        self.can_chain = experimenting and self.full
        self.chosen = self.data = self.result = self.anchor = None

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(10)
        bar = QHBoxLayout()
        bar.addWidget(QLabel("Imagen integral", objectName="brand"))
        self.scene = QComboBox()
        self.scene.setAccessibleName("Escena")
        self.scene.addItem(source, "image")
        self.scene.addItem("Ejemplo 4.7.1", "example")
        bar.addWidget(self.scene)
        self.area = QLabel(objectName="muted")
        bar.addWidget(self.area)
        bar.addStretch()
        self.rx, self.ry = _spin("Radio horizontal"), _spin("Radio vertical")
        for name, field in (("Radio X", self.rx), ("Radio Y", self.ry)):
            bar.addWidget(QLabel(name))
            bar.addWidget(field)
            field.valueChanged.connect(self._changed)
        self.run = QPushButton("Calcular", objectName="primary")
        self.run.clicked.connect(self.calculate)
        self.run.setDefault(True)
        bar.addWidget(self.run)
        layout.addLayout(bar)

        body = QHBoxLayout()
        grid = QGridLayout()
        self.frames = []
        self.labels = []
        for i, name in enumerate(("Entrada gris", "Prefijos", "Suma de caja", "Media de caja")):
            frame = IntegralCanvas()
            frame.setMinimumSize(160, 135)
            frame.setAccessibleName(name)
            frame.pixelSelected.connect(self._select)
            for other in self.frames:
                frame.viewportChanged.connect(other.sync_viewport)
                other.viewportChanged.connect(frame.sync_viewport)
            self.frames.append(frame)
            title = QLabel(name, objectName="heading")
            self.labels.append(title)
            row, col = divmod(i, 2)
            grid.addWidget(title, 2 * row, col)
            grid.addWidget(frame, 2 * row + 1, col)
            grid.setRowStretch(2 * row + 1, 1)
            grid.setColumnStretch(col, 1)
        body.addLayout(grid, 1)
        body.addWidget(self._panel())
        layout.addLayout(body, 1)

        bottom = QHBoxLayout()
        self.progress = QProgressBar()
        self.progress.setRange(0, 0)
        self.progress.setMaximumWidth(80)
        bottom.addWidget(self.progress)
        self.status = QLabel(objectName="muted")
        self.status.setTextFormat(Qt.TextFormat.PlainText)
        self.status.setWordWrap(True)
        bottom.addWidget(self.status, 1)
        self.cancel = QPushButton("Cancelar")
        self.cancel.clicked.connect(lambda: self.clear("Cálculo cancelado."))
        bottom.addWidget(self.cancel)
        self.promote = QPushButton("Usar media como entrada")
        self.promote.setAutoDefault(False)
        self.promote.clicked.connect(self._promote)
        bottom.addWidget(self.promote)
        back = QPushButton("Volver")
        back.clicked.connect(self.reject)
        bottom.addWidget(back)
        layout.addLayout(bottom)
        self.scene.currentIndexChanged.connect(self._configure)
        self._configure()

    def _panel(self):
        self.panel = QWidget()
        self.panel.setFixedWidth(278)
        box = QVBoxLayout(self.panel)
        box.setContentsMargins(10, 0, 0, 0)
        row = QHBoxLayout()
        self.mode = QComboBox()
        self.mode.setAccessibleName("Selección")
        self.mode.addItem("Caja centrada", "box")
        self.mode.addItem("Dos esquinas", "free")
        self.mode.addItem("Toda la imagen", "all")
        self.mode.currentIndexChanged.connect(self._mode_changed)
        row.addWidget(self.mode, 1)
        fit = QPushButton("Ajustar")
        fit.clicked.connect(self.frames[0].fit_image)
        row.addWidget(fit)
        box.addLayout(row)
        self.coords = QGridLayout()
        self.fields = []
        for i, name in enumerate(("X", "Y", "X final", "Y final")):
            spin = _spin(name)
            spin.valueChanged.connect(self._edited)
            label = QLabel(name)
            self.coords.addWidget(label, i // 2, i % 2 * 2)
            self.coords.addWidget(spin, i // 2, i % 2 * 2 + 1)
            self.fields.append(spin)
        box.addLayout(self.coords)
        self.region_label = QLabel(objectName="value")
        box.addWidget(self.region_label)
        box.addStretch()
        box.addWidget(QLabel("Cuatro lecturas", objectName="heading"))
        self.highlight = QComboBox()
        self.highlight.setAccessibleName("Resaltar un prefijo en la entrada")
        self.highlight.addItems(("Ver región", "+ A · Prefijo completo", "− B · Franja superior",
                                 "− C · Franja izquierda", "+ D · Intersección"))
        self.highlight.currentIndexChanged.connect(self._highlight)
        box.addWidget(self.highlight)
        self.terms = QLabel()
        box.addWidget(self.terms)
        self.equation = QLabel(objectName="note")
        self.equation.setWordWrap(True)
        box.addWidget(self.equation)
        self.check = QLabel(objectName="value")
        box.addWidget(self.check)
        box.addStretch()
        self.hint = QLabel("Los índices negativos de H valen cero. La media divide entre los píxeles dentro de la imagen.", objectName="muted")
        self.hint.setWordWrap(True)
        box.addWidget(self.hint)
        return self.panel

    def _configure(self):
        self._changed()
        example = self.scene.currentData() == "example"
        self.h, self.w = (5, 7) if example else self.image.shape[:2]
        area = "Ejemplo" if example else ("Completa" if self.full else "Recorte central")
        self.area.setText(f"{area}   ·   {self.w} × {self.h}")
        self.promote.setVisible(self.can_chain and not example)
        for spin, length, value in ((self.rx, self.w, 15), (self.ry, self.h, 10)):
            with QSignalBlocker(spin):
                spin.setMaximum(length - 1)
                spin.setValue(1 if example else min(length - 1, value))
        for i, spin in enumerate(self.fields):
            with QSignalBlocker(spin):
                spin.setMaximum((self.h if i % 2 else self.w) - 1)
        self.center = self.w // 2, self.h // 2
        self.free = self._box()
        self.mode.setCurrentIndex(0)
        self._mode_changed()

    def _box(self):
        return clipped_box(self.w, self.h, *self.center, self.rx.value(), self.ry.value())

    def _changed(self):
        self.clear("Pulsa Calcular para construir los prefijos y las sumas de caja.")

    def clear(self, message):
        self.worker.discard()
        self.data = self.result = self.anchor = self.bounds = None
        self.run.setEnabled(True)
        self.progress.hide()
        self.cancel.hide()
        self.status.setText(message)
        self.promote.setEnabled(False)
        self.panel.setEnabled(False)
        for frame in self.frames:
            frame.set_region(None)
            frame.set_image(QImage())
        self.frames[0].show_contribution()
        self.labels[0].setText("Entrada gris")
        self.labels[1].setText("Prefijos")
        self.labels[2].setText("Suma de caja")
        self.labels[3].setText("Media de caja")
        for label in (self.region_label, self.terms, self.equation, self.check):
            label.setText("—")

    def calculate(self):
        self.clear("Construyendo la imagen integral y las vistas…")
        self.run.setEnabled(False)
        self.progress.show()
        self.cancel.show()
        args = self.image, self.scene.currentData(), self.rx.value(), self.ry.value()
        self.worker.submit(jobs.integral_study, args, self._receive)

    def _receive(self, data):
        self.data = data
        self.run.setEnabled(True)
        self.progress.hide()
        self.cancel.hide()
        self.panel.setEnabled(True)
        self.promote.setEnabled(self.can_chain and self.scene.currentData() == "image")
        size = f"{2*self.rx.value()+1} × {2*self.ry.value()+1}"
        self.labels[1].setText(f"Prefijos H   ·   máx. {data.table[-1, -1]}")
        self.labels[2].setText(f"Suma {size}   ·   máx. {data.peak}")
        self.labels[3].setText(f"Media {size}   ·   área válida")
        try:
            views = (data.plane, data.prefix_view, data.sum_view, data.mean_view)
            for frame, view in zip(self.frames, views):
                frame.set_image(to_qimage(view))
        except (ValueError, MemoryError):
            self.clear("No se pudieron mostrar los resultados.")
            return
        self._inspect()

    def _mode_changed(self):
        self.anchor = None
        mode = self.mode.currentData()
        for i, field in enumerate(self.fields):
            visible = mode == "free" or (i < 2 and mode == "box")
            field.setVisible(visible)
            self.coords.itemAtPosition(i // 2, i % 2 * 2).widget().setVisible(visible)
        self._inspect()

    def _edited(self):
        x, y, x1, y1 = (field.value() for field in self.fields)
        self.anchor = None
        if self.mode.currentData() == "box":
            self.center = x, y
        else:
            self.free = x, y, x1, y1
        self._inspect()

    def _select(self, x, y):
        mode = self.mode.currentData()
        if mode == "box":
            self.center = x, y
        elif mode == "free":
            if self.anchor is None:
                self.anchor = x, y
                self.free = x, y, x, y
            else:
                self.free = *self.anchor, x, y
                self.anchor = None
        self._inspect()

    def _inspect(self):
        if self.data is None:
            return
        mode = self.mode.currentData()
        if mode == "box":
            rect = self._box()
            coords = self.center
            hint = "Haz clic en cualquier mapa para mover la caja. La rueda acerca y el arrastre desplaza."
        elif mode == "free":
            a, b, c, d = self.free
            rect = min(a, c), min(b, d), max(a, c), max(b, d)
            coords = self.free
            hint = "Elige la esquina opuesta." if self.anchor else "Marca dos esquinas en cualquier orden."
            hint += " Los mapas inferiores conservan la caja de los radios elegidos."
        else:
            rect = 0, 0, self.w - 1, self.h - 1
            coords = ()
            hint = "La suma total coincide con el último prefijo. Los mapas inferiores conservan su caja."
        self.status.setText(hint)
        for field, value in zip(self.fields, coords):
            with QSignalBlocker(field):
                field.setValue(value)
        self.bounds = rect
        data = self.data
        self.result = result = inspect_region(data, *rect)
        x0, y0, x1, y1 = rect
        self.region_label.setText(f"({x0}, {y0}) → ({x1}, {y1})\n"
                                  f"{x1-x0+1} × {y1-y0+1}   ·   {result.area} píxeles")
        rows = []
        self.corners = ((x1, y1), (x1, y0-1), (x0-1, y1), (x0-1, y0-1))
        for label, (x, y), value in zip(("+ A", "− B", "− C", "+ D"), self.corners, result.terms):
            color = "#7cebd4" if label.startswith("+") else "#ffbf75"
            rows.append(f'<tr><td style="color:{color}">{label}</td><td>H[{y}, {x}]</td>'
                        f'<td align="right">{value}</td></tr>')
        self.terms.setText('<table width="100%" cellpadding="3">' + "".join(rows) + "</table>")
        self.equation.setText(f"A − B − C + D  =  {result.total}\nMedia    {result.mean:.8g}")
        self.check.setText(f"Suma directa    {result.direct}\nDiferencia    {result.total-result.direct}")
        numbers = (data.plane, data.table[1:, 1:], data.sums, data.mean_view)
        for i, frame in enumerate(self.frames):
            frame.mark_source(self.center if mode == "box" and i != 1 else None)
            values = numbers[i] if self.scene.currentData() == "example" else None
            frame.set_region(rect if i < 2 else None, prefix=i == 1, numbers=values)

        self._highlight()

    def _highlight(self):
        if self.data is None:
            return
        index = self.highlight.currentIndex() - 1
        point = self.corners[index] if index >= 0 else None
        self.frames[0].show_contribution(point, add=index in (0, 3))
        label = "Entrada gris"
        if point is not None:
            label += "   ·   Prefijo " + "ABCD"[index]
            if min(point) < 0:
                label += " vacío"
        self.labels[0].setText(label)

    def _promote(self):
        if self.promote.isEnabled() and self.data is not None:
            self.chosen = self.data.mean_view
            self.accept()
