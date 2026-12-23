"""Mediana y morfología con inspección de la ventana del píxel seleccionado."""

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QDialog, QGridLayout, QHBoxLayout, QLabel, QPushButton, QStackedWidget, QVBoxLayout, QWidget,
)

from image_processing.adapters import jobs
from image_processing.adapters.images import to_qimage
from image_processing.app.canvas import canvas_pair
from image_processing.app.signal_controls import choice, number
from image_processing.lab.fourier import center_region
from image_processing.operations.median import WINDOW_SIZES, window_values
from image_processing.operations.morphology import footprint


OPERATIONS = (("dilation", "Dilatación"), ("erosion", "Erosión"), ("opening", "Apertura"),
              ("closing", "Cierre"), ("edge", "Borde exterior"))


class LocalFiltersDialog(QDialog):
    def __init__(self, image, worker, source, parent, *, experimenting):
        super().__init__(parent)
        self.setWindowTitle("Visión I · Mediana y morfología")
        self.resize(1160, 790)
        h, w = image.shape[:2]
        self.image = center_region(image, (min(w, 512), min(h, 512)))
        full = self.image.shape == image.shape
        self.can_chain = experimenting and full
        self.chosen = self.data = None
        self.worker = worker
        h, w = self.image.shape[:2]
        self.pixel = w // 2, h // 2
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 14, 16, 14)
        head = QHBoxLayout()
        head.addWidget(QLabel("Filtros 9D", objectName="brand"))
        self.mode = choice("Estudio", (("median", "7.9 · Mediana y media"),
                                       ("binary", "7.10 · Morfología binaria")))
        head.addWidget(self.mode)
        area = "Completa" if full else "Recorte central"
        head.addWidget(QLabel(f"{source}   ·   {area}   ·   {w} × {h}", objectName="muted"))
        head.addStretch()
        for text, action in (("−", "zoom_out"), ("+", "zoom_in"), ("Ajustar", "fit_image")):
            button = QPushButton(text)
            button.setAutoDefault(False)
            button.clicked.connect(lambda checked, name=action: getattr(self.frames[0], name)())
            head.addWidget(button)
        layout.addLayout(head)
        layout.addLayout(self._controls())
        self.summary = QLabel(objectName="note", wordWrap=True)
        layout.addWidget(self.summary)
        self.stack = QStackedWidget()
        self.stack.addWidget(self._panels())
        self.stack.addWidget(QWidget())
        layout.addWidget(self.stack, 1)
        footer = QHBoxLayout()
        self.status = QLabel(objectName="muted", wordWrap=True)
        footer.addWidget(self.status, 1)
        self.cancel = QPushButton("Cancelar")
        self.cancel.clicked.connect(lambda: self.clear("Cálculo cancelado."))
        self.retry = QPushButton("Reintentar")
        self.retry.clicked.connect(self.calculate)
        self.output = choice("Resultado para la cadena", (("median", "Mediana"), ("mean", "Media")))
        self.promote = QPushButton("Usar como entrada", objectName="primary")
        self.promote.clicked.connect(self._use)
        self.promote.setVisible(self.can_chain)
        back = QPushButton("Volver")
        back.clicked.connect(self.reject)
        for field in (self.cancel, self.retry, self.output, self.promote, back):
            if isinstance(field, QPushButton):
                field.setAutoDefault(False)
            footer.addWidget(field)
        layout.addLayout(footer)
        for box in (self.mode, self.channel, self.size, self.shape, self.operation):
            box.currentIndexChanged.connect(self.calculate)
        for spin in (self.percent, self.seed, self.level):
            spin.valueChanged.connect(self.calculate)

    def _controls(self):
        row = QHBoxLayout()
        channels = [("gray", "Gris")]
        if self.image.ndim == 3:
            channels.extend((("r", "Rojo"), ("g", "Verde"), ("b", "Azul")))
        self.channel = choice("Canal", channels)
        self.size = choice("Ventana", [(n, f"{n} × {n}") for n in WINDOW_SIZES])
        self.size.setCurrentIndex(self.size.findData(3))
        self.percent = number("Sal y pimienta en porcentaje", 0, 100, 1, .5)
        self.seed = number("Semilla", 0, 999999, 79)
        self.level = number("Umbral inclusivo", 0, 255, 128)
        self.shape = choice("Elemento", (("square", "Cuadrado"), ("cross", "Cruz")))
        self.operation = choice("Operación", OPERATIONS)
        for label, widget in (("Canal", self.channel), ("Ventana", self.size)):
            row.addWidget(QLabel(label))
            row.addWidget(widget)
        self.controls = QStackedWidget()
        for controls in ((("Sal y pimienta (%)", self.percent), ("Semilla", self.seed)),
                         (("Umbral ≥", self.level), ("Elemento", self.shape),
                          ("Operación", self.operation))):
            page = QWidget()
            fields = QHBoxLayout(page)
            fields.setContentsMargins(4, 0, 0, 0)
            for label, widget in controls:
                fields.addWidget(QLabel(label))
                fields.addWidget(widget)
            fields.addStretch()
            self.controls.addWidget(page)
        row.addWidget(self.controls, 1)
        return row

    def _panels(self):
        page = QWidget()
        body = QHBoxLayout(page)
        body.setContentsMargins(0, 0, 0, 0)
        grid = QGridLayout()
        self.labels = [QLabel(objectName="heading") for _ in range(4)]
        a, c = canvas_pair(grid, 0, self.labels[0], self.labels[2], self._select)
        b, d = canvas_pair(grid, 1, self.labels[1], self.labels[3], self._select)
        self.frames = a, b, c, d
        for i in (0, 1):
            grid.setColumnStretch(i, 1)
        for left in (a, c):
            for right in (b, d):
                left.viewportChanged.connect(right.sync_viewport)
                right.viewportChanged.connect(left.sync_viewport)
        body.addLayout(grid, 1)
        side = QWidget()
        side.setFixedWidth(297)
        column = QVBoxLayout(side)
        self.point = QLabel(objectName="heading")
        column.addWidget(self.point)
        self.readout = QLabel(objectName="note", wordWrap=True)
        column.addWidget(self.readout)
        self.caption = QLabel(objectName="heading")
        column.addWidget(self.caption)
        cells = QGridLayout()
        cells.setSpacing(3)
        cells.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.cells = []
        for i in range(49):
            cell = QLabel(alignment=Qt.AlignmentFlag.AlignCenter)
            cell.setFixedSize(35, 26)
            cells.addWidget(cell, i // 7, i % 7)
            self.cells.append(cell)
        column.addLayout(cells)
        self.detail = QLabel(wordWrap=True)
        column.addWidget(self.detail)
        column.addStretch()
        body.addWidget(side)
        return page

    @property
    def binary(self):
        return self.mode.currentData() == "binary"

    def clear(self, message):
        self.worker.discard()
        self.data = None
        self.stack.setCurrentIndex(1)
        self.summary.setText(message)
        self.promote.setEnabled(False)
        self.output.setEnabled(False)
        self.status.clear()
        self.retry.show()
        self.cancel.hide()

    def calculate(self):
        self.clear("Procesando la entrada…")
        self.controls.setCurrentIndex(int(self.binary))
        self.output.setVisible(self.can_chain and not self.binary)
        self.retry.hide()
        self.cancel.show()
        args = self.image, self.channel.currentData(), self.size.currentData()
        if self.binary:
            task = jobs.binary_study
            args += self.level.value(), self.operation.currentData(), self.shape.currentData()
        else:
            task = jobs.median_study
            args += self.percent.value() / 100, self.seed.value()
        self.worker.submit(task, args, self._receive)

    def _receive(self, data):
        self.data = data
        if self.binary:
            op = self.operation.currentData()
            step = {"opening": "1 · Erosión", "closing": "1 · Dilatación",
                    "edge": "Dilatación"}.get(op, "Píxeles modificados")
            third = data.changes if data.intermediate is None else data.intermediate
            titles = ("Entrada", "Máscara binaria", step, self.operation.currentText())
            arrays = data.plane, data.mask, third, data.result
            self.summary.setText(f"Píxeles blancos   {data.before} → {data.after}   ·   "
                                 f"{data.changed} cambios   ·   Exterior negro en cada pasada")
            self.status.setText("Los puntos grises quedan fuera del elemento. "
                                "El borde exterior muestra la magnitud de máscara − dilatación."
                                if op == "edge" else
                                "Los puntos grises quedan fuera del elemento. El blanco equivale a 1.")
        else:
            titles = ("Referencia", "Sal y pimienta", "Media", "Mediana")
            arrays = data.plane, data.noisy, data.mean_view, data.median
            self.summary.setText(f"RMSE   ·   Ruido {data.noisy_rmse:.3f}   ·   "
                                 f"Media {data.mean_rmse:.3f}   ·   Mediana {data.median_rmse:.3f}"
                                 f"       |       Impulsos   ·   Sal {data.salt}   ·   Pimienta {data.pepper}")
            self.status.setText("Ventana recortada en el borde. El RMSE se calcula antes de "
                                "redondear. Los impulsos cuentan también los valores coincidentes.")
        try:
            for i, frame in enumerate(self.frames):
                self.labels[i].setText(titles[i])
                frame.setAccessibleName(titles[i])
                frame.set_image(to_qimage(arrays[i]), reset=False)
                frame.set_window_size(self.size.currentData() if i == 1 else 0)
        except (ValueError, MemoryError):
            self.clear("No se pudo mostrar el resultado.")
            return
        self.stack.setCurrentIndex(0)
        self.cancel.hide()
        self.promote.setEnabled(self.can_chain)
        self.output.setEnabled(self.can_chain)
        self._select(*self.pixel)

    def _select(self, x, y):
        if self.data is None:
            return
        self.pixel = x, y
        for frame in self.frames:
            frame.select_pixel(x, y)
        self.point.setText(f"Píxel   ({x}, {y})")
        d, n = self.data, self.size.currentData()
        if self.binary:
            self.caption.setText("Máscara y elemento activo")
            self._grid(d.mask, x, y, n, footprint(self.shape.currentData(), n))
            intermediate = "" if d.intermediate is None else f"Intermedio {d.intermediate[y, x]}\n"
            self.readout.setText(f"Entrada {d.plane[y, x]}   ·   Máscara {d.mask[y, x]}\n"
                                 f"{intermediate}Salida {d.result[y, x]}")
            messages = {
                "erosion": "AND · Todos los vecinos activos deben ser blancos.",
                "dilation": "OR · Basta un vecino activo blanco.",
                "opening": "Apertura · Erosión seguida de dilatación.",
                "closing": "Cierre · Dilatación seguida de erosión.",
            }
            if self.operation.currentData() == "edge":
                delta = int(d.mask[y, x]) - int(d.intermediate[y, x])
                self.detail.setText(f"Máscara − dilatación = {delta}")
            else:
                self.detail.setText(messages[self.operation.currentData()])
        else:
            self.caption.setText("Ventana con ruido")
            self._grid(d.noisy, x, y, n)
            values = window_values(d.noisy, x, y, n)
            middle = len(values) // 2
            self.readout.setText(f"Referencia {d.plane[y, x]}   ·   Ruido {d.noisy[y, x]}\n"
                                 f"Media {d.mean[y, x]:.3f}   ·   Mediana {d.median[y, x]}")
            ordered = " · ".join(f'<b style="color:#65e3cc">[{v}]</b>' if i == middle else str(v)
                                 for i, v in enumerate(values))
            self.detail.setText(f"Orden descendente · {len(values)} valores<br>{ordered}<br>"
                                f"Índice central ⌊{len(values)}/2⌋ = {middle}")

    def _grid(self, plane, x, y, n, offsets=None):
        h, w = plane.shape
        for i, cell in enumerate(self.cells):
            dx, dy = i % 7 - 3, i // 7 - 3
            if max(abs(dx), abs(dy)) > n // 2:
                cell.hide()
                continue
            inside = 0 <= x+dx < w and 0 <= y+dy < h
            active = offsets is None or (dx, dy) in offsets
            value = int(plane[y+dy, x+dx]) if inside else 0
            label = str(value) if inside or offsets is not None else "—"
            cell.setText(label if active else "·")
            color = "#253140" if not active or not inside else f"rgb({value},{value},{value})"
            ink = "#10151d" if inside and active and value >= 128 else "#eff5fa"
            border = "2px solid #38d5b7" if dx == dy == 0 else "1px solid #435364"
            cell.setStyleSheet(f"background:{color};color:{ink};border:{border};border-radius:4px")
            cell.show()

    def _use(self):
        if self.data is None or not self.can_chain:
            return
        if self.binary:
            self.chosen = self.data.result
        else:
            self.chosen = self.data.median if self.output.currentData() == "median" else self.data.mean_view
        self.accept()
