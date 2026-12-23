"""Laboratorio de recorrido directo, log-polar y homografía por correspondencias."""

from math import hypot

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QImage
from PyQt6.QtWidgets import (
    QComboBox, QDialog, QFileDialog, QHBoxLayout, QLabel, QPushButton,
    QStackedWidget, QVBoxLayout, QWidget,
)

from image_processing.adapters import jobs
from image_processing.adapters.images import IMAGE_FILTER, to_qimage
from image_processing.app.map_canvas import MapCanvas
from image_processing.app.point_table import PointTable
from image_processing.lab.geometry import INTERPOLATIONS
from image_processing.lab.mappings import Correspondence, example_pairs, scale_example
from image_processing.operations.geometry import nearest_index, sampled_values, sampling_points
from image_processing.operations.log_polar import LogPolarGrid
from image_processing.operations.matrix import inverse, project


def _label(text="", style="muted"):
    label = QLabel(text, objectName=style)
    label.setWordWrap(True)
    label.setTextFormat(Qt.TextFormat.PlainText)
    return label


def _numbers(values):
    return "   ".join(f"{v:.6g}" for v in values)


def _matrix(h):
    return "\n".join(_numbers(row) for row in h)


def _button(text, action, *, toggle=False):
    button = QPushButton(text, checkable=toggle)
    button.setAutoDefault(False)
    button.clicked.connect(action)
    return button


class MappingDialog(QDialog):
    def __init__(self, image, geometry, worker, parent):
        super().__init__(parent)
        self.setWindowTitle("Visión I · Geometría 5B")
        self.resize(1280, 790)
        self.image, self.geometry, self.worker = image, geometry, worker
        self.frame = to_qimage(image)
        self.target = None
        self.data = self.chosen = self.transfer = None
        self.h, self.w = image.shape[:2]
        self.grid = LogPolarGrid(self.w, self.h)
        self.small, self.tiny_matrix = scale_example()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(10)
        top = QHBoxLayout()
        top.addWidget(QLabel("Geometría", objectName="brand"))
        self.mode = QComboBox()
        self.mode.setAccessibleName("Práctica de geometría")
        for key, text in (("mapping", "Directo e inverso"), ("polar", "Log-polar"),
                          ("points", "Homografía por puntos")):
            self.mode.addItem(text, key)
        top.addWidget(self.mode)
        top.addStretch()
        self.interpolation = QComboBox()
        self.interpolation.setAccessibleName("Interpolación inversa")
        for key, text in INTERPOLATIONS.items():
            self.interpolation.addItem(text, key)
        self.interpolation.setCurrentIndex(self.interpolation.findData(geometry.interpolation))
        top.addWidget(QLabel("Interpolación"))
        top.addWidget(self.interpolation)
        top.addWidget(_button("Ajustar", self._fit))
        self.run = _button("Calcular", self.calculate)
        self.run.setObjectName("primary")
        top.addWidget(self.run)
        self.cancel = _button("Cancelar", lambda: self.clear("Cálculo cancelado."))
        top.addWidget(self.cancel)
        layout.addLayout(top)

        body = QHBoxLayout()
        body.setSpacing(12)
        layout.addLayout(body, 1)
        self.left, self.right = MapCanvas(), MapCanvas()
        self.left_title, self.right_title = QLabel(objectName="heading"), QLabel(objectName="heading")
        for title, canvas in ((self.left_title, self.left), (self.right_title, self.right)):
            column = QVBoxLayout()
            column.addWidget(title)
            canvas.setMinimumSize(190, 185)
            canvas.pixelSelected.connect(self._select)
            column.addWidget(canvas, 1)
            body.addLayout(column, 1)

        self.left.viewportChanged.connect(lambda *args: self._sync(self.right, *args))
        self.right.viewportChanged.connect(lambda *args: self._sync(self.left, *args))

        panel = QWidget()
        panel.setFixedWidth(354)
        side = QVBoxLayout(panel)
        side.setSpacing(8)
        side.setContentsMargins(2, 0, 0, 0)
        self.options = QStackedWidget()
        self.options.addWidget(self._map_options())
        self.options.addWidget(self._polar_options())
        self.options.addWidget(self._point_options())
        side.addWidget(self.options, 1)
        self.metrics = _label(style="note")
        self.sample = _label(style="note")
        side.addWidget(self.metrics)
        side.addWidget(self.sample)
        body.addWidget(panel)

        footer = QHBoxLayout()
        self.status = _label()
        footer.addWidget(self.status, 1)
        self.use_h = _button("Usar H en Geometría", self._transfer)
        footer.addWidget(self.use_h)
        self.output = QComboBox()
        self.output.setMinimumWidth(148)
        self.output.setAccessibleName("Resultado para encadenar")
        self.output.currentIndexChanged.connect(self._show_output)
        footer.addWidget(self.output)
        self.promote = _button("Usar como entrada", self._promote)
        footer.addWidget(self.promote)
        footer.addWidget(_button("Volver", self.reject))
        layout.addLayout(footer)
        self.mode.currentIndexChanged.connect(self._change_mode)
        self.interpolation.currentIndexChanged.connect(self._invalidate)
        self._change_mode()

    @property
    def kind(self):
        return self.mode.currentData()

    def _map_options(self):
        panel = QWidget()
        box = QVBoxLayout(panel)
        box.setContentsMargins(0, 0, 0, 0)
        box.addWidget(_label("Recorrido del origen", "heading"))
        self.scene = QComboBox()
        self.scene.setAccessibleName("Fuente del mapeo")
        self.scene.addItem("Entrada · " + self.geometry.label.split(" · ")[0])
        self.scene.addItem("Ejemplo 4 × 6 · Escala 1,5")
        self.scene.currentIndexChanged.connect(self._invalidate)
        box.addWidget(self.scene)
        self.rounding = QComboBox()
        self.rounding.setAccessibleName("Asignación directa")
        self.rounding.addItem("Piso", "floor")
        self.rounding.addItem("Vecino más cercano", "nearest")
        self.rounding.currentIndexChanged.connect(self._invalidate)
        box.addWidget(self.rounding)
        self.mark = _button("Marcar huecos y colisiones", self._mark, toggle=True)
        self.mark.setChecked(True)
        box.addWidget(self.mark)
        box.addWidget(_label("Coral · hueco con origen inverso\nAmarillo · colisión de dos o más píxeles\nAzul · hueco fuera del soporte inverso"))
        self.matrix = _label(style="note")
        box.addWidget(self.matrix)
        box.addStretch()
        return panel

    def _polar_options(self):
        panel = QWidget()
        box = QVBoxLayout(panel)
        box.setContentsMargins(0, 0, 0, 0)
        box.addWidget(_label("Coordenadas log-polares", "heading"))
        self.reconstruction = _button("Mostrar reconstrucción", self._polar_view, toggle=True)
        box.addWidget(self.reconstruction)
        box.addWidget(_label("Columnas · radio creciente\nFilas · ángulo horario desde +X\nPrimera columna · centro de la imagen", "note"))
        box.addWidget(_label("Selecciona un punto en cualquier vista. Un giro horario de 90° desplaza el contenido un cuarto de vuelta hacia abajo en la vista polar."))
        box.addStretch()
        return panel

    def _point_options(self):
        panel = QWidget()
        box = QVBoxLayout(panel)
        box.setContentsMargins(0, 0, 0, 0)
        box.addWidget(_label("Correspondencias", "heading"))
        row = QHBoxLayout()
        self.open_target = _button("Abrir destino…", self._open_target)
        row.addWidget(self.open_target)
        self.preview = _button("Ver proyección", self._point_view, toggle=True)
        row.addWidget(self.preview)
        box.addLayout(row)
        box.addWidget(_label("Elige una fila y haz clic en cada imagen o edita las coordenadas. Los puntos amarillos solo miden el error."))
        self.pairs = PointTable(self.w, self.h)
        self.pairs.changed.connect(self._invalidate)
        self.pairs.selected.connect(self._markers)
        self.pairs.reset.clicked.connect(self._example)
        box.addWidget(self.pairs, 1)
        self.spectrum = _label()
        box.addWidget(self.spectrum)
        return panel

    def _change_mode(self):
        self.options.setCurrentIndex(self.mode.currentIndex())
        self.left.set_image(self.frame)
        self.right.set_image(QImage())
        self.data = None
        self.output.clear()
        names = {"mapping": ("Inverso", "Directo"), "polar": ("Log-polar", "Reconstrucción"),
                 "points": ("Proyección",)}
        self.output.addItems(names[self.kind])
        self.use_h.setVisible(self.kind == "points")
        self.output.setVisible(self.kind != "points")
        self._invalidate()
        if self.kind != "points" or self.target is None:
            self.calculate()

    def _sync(self, other, *args):
        if self.kind == "mapping" and self.data is not None:
            other.sync_viewport(*args)

    def _fit(self):
        self.left.fit_image()
        self.right.fit_image()

    def _busy(self, busy):
        self.run.setEnabled(not busy)
        self.cancel.setEnabled(busy)
        self.promote.setEnabled(self.data is not None and not self.tiny)
        self.output.setEnabled(self.promote.isEnabled())
        self.use_h.setEnabled(self.data is not None and self.kind == "points")
        self.preview.setEnabled(self.use_h.isEnabled())

    @property
    def tiny(self):
        return self.kind == "mapping" and self.scene.currentIndex() == 1

    def _invalidate(self):
        self.clear("Pulsa Calcular para aplicar los cambios.")

    def clear(self, message):
        self.worker.discard()
        self.data = None
        self._busy(False)
        self.polar_frame = self.restored_frame = self.projection = None
        self.metrics.hide()
        self.sample.hide()
        self.status.setText(message)
        self.spectrum.clear()
        self.left.show_mask(None)
        self.reconstruction.setEnabled(False)
        for view in (self.left, self.right):
            view.annotate()
            view.mark_source(None)
        self.preview.setChecked(False)
        self.left.set_image(to_qimage(self.small) if self.tiny else self.frame,
                            reset=self.kind == "mapping")
        if self.kind != "points":
            self.right.set_image(QImage())
        self.left_title.setText("Entrada")
        self.right_title.setText("Resultado")
        if self.kind == "mapping":
            self.h_matrix = self.tiny_matrix if self.tiny else self.geometry.direct
            self.matrix.setText("H · Origen a destino\n" + _matrix(self.h_matrix))
            if self.tiny:
                self.left.annotate(numbers=self.small)
        elif self.kind == "points":
            self._point_view()

    def calculate(self):
        self.clear("Calculando a resolución completa…")
        method = self.interpolation.currentData()
        if self.kind == "mapping":
            args = self.h_matrix, method, self.rounding.currentData()
        elif self.kind == "polar":
            args = (method,)
        else:
            try:
                args = self.pairs.pairs(), method
            except ValueError as error:
                self.status.setText(str(error))
                return
        self._busy(True)
        source = self.small if self.tiny else self.image
        self.worker.submit(jobs.geometry_study, (self.kind, source, args), self._receive)

    def _receive(self, data):
        self.data = data
        try:
            self._display(data)
        except (MemoryError, ValueError):
            self.clear("Memoria insuficiente para presentar el resultado.")
            return
        self.metrics.show()
        self.sample.show()
        self._busy(False)

    def _display(self, data):
        if self.kind == "mapping":
            self.left.set_image(to_qimage(data.direct.image))
            self.right.set_image(to_qimage(data.backward))
            self.left_title.setText("Directo · " + self.rounding.currentText())
            self.right_title.setText("Inverso · " + self.interpolation.currentText())
            if self.tiny:
                self.left.annotate(numbers=data.direct.image)
                self.right.annotate(numbers=data.backward)
            self._mark()
            f = data.direct
            self.metrics.setText(f"Destinos sin llegada    {f.holes}\n"
                                 f"Con origen inverso    {data.interior}\n"
                                 f"Destinos con colisión    {f.collisions}\n"
                                 f"Orígenes fuera    {f.outside}")
            self.status.setText("Selecciona el mismo destino en ambas vistas. Las marcas no alteran los valores.")
            x, y = (2, 0) if self.tiny else (self.w // 2, self.h // 2)
            self._inspect(x, y)
        elif self.kind == "polar":
            self.reconstruction.setEnabled(True)
            self.polar_frame = to_qimage(data.polar)
            self.restored_frame = to_qimage(data.restored)
            self.metrics.setText(f"Centro    ({self.grid.cx:g}, {self.grid.cy:g})\n"
                                 f"Radio máximo    {self.grid.max_radius:.4f} px\n"
                                 f"Error medio absoluto    {data.mae:.5g} niveles")
            self.status.setText("El error compara la entrada con la reconstrucción en todo el lienzo.")
            self._polar_view()
        else:
            self.projection = to_qimage(data.image)
            self.preview.setChecked(True)
            self._point_view()
            error = "Sin reserva" if data.check_rmse is None else f"{data.check_rmse:.5g} px"
            self.metrics.setText(f"RMSE de ajuste    {data.fit.rmse:.5g} px\nRMSE de reserva    {error}"
                                 f"\nH estimada\n{_matrix(data.fit.matrix)}")
            s = data.fit.singular_values
            self.spectrum.setText("Valores singulares · DLT normalizada\n" +
                                  "\n".join(_numbers(s[i:i+3]) for i in (0, 3, 6)))
            self.status.setText("H transforma origen en destino. Desactiva Ver proyección para comparar con la referencia.")

    def _mark(self):
        mask = self.data.mask if self.data is not None and self.mark.isChecked() else None
        self.left.show_mask(mask)

    def _show_output(self, index):
        if self.kind == "polar" and self.data is not None:
            if self.reconstruction.isChecked() != bool(index):
                self.reconstruction.setChecked(bool(index))
                self._polar_view()

    def _polar_view(self):
        if self.data is None:
            return
        restored = self.reconstruction.isChecked()
        self.left_title.setText("Entrada cartesiana")
        self.right_title.setText("Reconstrucción" if restored else "Log-polar · Radio × ángulo")
        self.right.set_image(self.restored_frame if restored else self.polar_frame)
        self.output.setCurrentIndex(int(restored))
        self._inspect(self.w//2, self.h//2)

    def _select(self, x, y):
        right = self.sender() is self.right
        if self.kind == "points":
            self.pairs.place(x, y, right)
        elif self.data is not None:
            if self.kind == "polar" and not right and not self.reconstruction.isChecked():
                u, v = self.grid.to_polar(x, y)
                x, y = nearest_index(u), nearest_index(v) % self.h
            self._inspect(x, y)

    def _inspect(self, x, y):
        method = self.interpolation.currentData()
        self.right.select_pixel(x, y)
        if self.kind == "mapping":
            self.left.select_pixel(x, y)
            image = self.small if self.tiny else self.image
            uv = project(inverse(self.h_matrix), x, y)
            h, w = image.shape[:2]
            points = sampling_points(*uv, w, h, method) if uv else ()
            n = self.data.direct.counts[y, x]
            lines = [f"Destino ({x}, {y})    ·    Llegadas {n}",
                     f"Directo    {self.data.direct.image[y,x]}"]
            source, output = image, self.data.backward
        else:
            restored = self.reconstruction.isChecked()
            uv = self.grid.to_polar(x, y) if restored else self.grid.to_cartesian(x, y)
            points = self.grid.source_points(x, y, inverse=restored, interpolation=method)
            self.left.mark_source((x, y) if restored else (uv if points else None))
            source = self.data.polar if restored else self.image
            output = self.data.restored if restored else self.data.polar
            u, v = uv if restored else (x, y)
            a, b = (x, y) if restored else uv
            r = hypot(a-self.grid.cx, b-self.grid.cy)
            lines = [f"Radio {r:.4g} px   ·   Ángulo {360*v/self.h:.4g}°",
                     f"Índices polares    ({u:.4g}, {v:.4g})"]
        if uv:
            lines.append(f"Origen    ({uv[0]:.5g}, {uv[1]:.5g})")
        lines.append("Suma    " + _numbers(sampled_values(source, points)) if points else "Fondo negro")
        lines.append(f"Salida    {output[y,x]}")
        self.sample.setText("\n".join(lines))

    def _example(self):
        self.target = None
        self._invalidate()

    def _open_target(self):
        path, _ = QFileDialog.getOpenFileName(self, "Imagen de destino", "", IMAGE_FILTER)
        if path:
            self.set_file(path)

    def set_file(self, path):
        self.clear("Abriendo destino…")
        self._busy(True)
        self.worker.submit(jobs.read_file, (str(path),), self._loaded)

    def _loaded(self, image):
        if image.shape[:2] != (self.h, self.w):
            self.clear("El destino debe tener el mismo ancho y alto que la entrada.")
            return
        try:
            self.target = to_qimage(image)
        except (MemoryError, ValueError):
            self.clear("No hay memoria para mostrar el destino.")
            return
        self.pairs.populate([Correspondence(p.source, p.source) for p in
                             example_pairs(self.w, self.h)[:4]])
        self.status.setText("Ajusta los cuatro pares iniciales a puntos correspondientes antes de calcular.")

    def _point_view(self):
        show = self.preview.isChecked() and self.data is not None
        self.right.set_image(self.projection if show else self.target or self.frame, reset=False)
        self.right_title.setText("Proyección estimada" if show else
                                 "Destino" if self.target is not None else "Lienzo de destino")
        self._markers()

    def _markers(self):
        index = self.pairs.table.currentRow()
        try:
            pairs = self.pairs.pairs()
        except ValueError:
            pairs = ()
        self.left.annotate([(*p.source, p.reserved) for p in pairs], index)
        self.right.annotate([(*p.target, p.reserved) for p in pairs], index)
        if self.data is not None and 0 <= index < len(pairs):
            p = pairs[index]
            q = project(self.data.fit.matrix, *p.source)
            if q is None:
                self.sample.setText("Punto en el horizonte.")
                return
            error = hypot(q[0]-p.target[0], q[1]-p.target[1])
            self.sample.setText(f"Par {index+1} · {'Reserva' if p.reserved else 'Ajuste'}\n"
                                f"Predicción    ({q[0]:.5g}, {q[1]:.5g})\nError    {error:.5g} px")

    def _transfer(self):
        if self.kind == "points" and self.data is not None:
            self.transfer = self.data.fit.matrix
            self.accept()

    def _promote(self):
        if self.data is None or self.tiny:
            return
        i = self.output.currentIndex()
        if self.kind == "points":
            self.chosen = self.data.image
        elif self.kind == "mapping":
            self.chosen = self.data.direct.image if i else self.data.backward
        else:
            self.chosen = self.data.restored if i else self.data.polar
        self.accept()
