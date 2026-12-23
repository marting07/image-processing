"""Prácticas interactivas sobre una entrada explícita."""

from functools import partial

from PyQt6.QtCore import QSignalBlocker, Qt, QTimer, pyqtSignal
from PyQt6.QtGui import QImage
from PyQt6.QtWidgets import (
    QComboBox, QHBoxLayout, QLabel, QPushButton, QSlider, QSpinBox, QVBoxLayout, QWidget,
)

from image_processing.adapters import jobs
from image_processing.adapters.images import to_qimage
from image_processing.app.canvas import ImageCanvas
from image_processing.app.geometry import GeometryControls, SamplingDialog, source_at
from image_processing.app.histogram import HistogramView
from image_processing.app.kernel_controls import KernelControls
from image_processing.app.kernel_detail import KernelDetail
from image_processing.app.mapping_dialog import MappingDialog
from image_processing.app.neighborhood import NeighborhoodDialog
from image_processing.lab.experiment import (
    BORDERS, NEIGHBORHOODS, OPERATIONS, Experiment,
)
from image_processing.lab.geometry import PRESETS
from image_processing.operations.geometry import nearest_index
from image_processing.operations.matrix import project
from image_processing.operations.neighborhood import WINDOW_SIZES, normalization, weights


def _value(image, x, y):
    sample = image[y, x]
    return str(int(sample)) if image.ndim == 2 else str(tuple(map(int, sample)))


def _formula(operation, value):
    return {
        "brightness": f"limitar(v {value:+d}, 0, 255)",
        "negative": "255 − v",
        "contrast": f"limitar(128 + (v − 128) × {value} / 100, 0, 255)",
        "range": "10 + 40 × v / 255",
        "sigmoid": f"255 / (1 + exp(−{value} × (2v / 255 − 1)))",
        "threshold": f"255 si v ≥ {value}, 0 en otro caso",
        "gray": "(R + G + B) / 3",
    }[operation]


class ExperimentPanel(QWidget):
    message = pyqtSignal(str)

    def __init__(self, worker):
        super().__init__()
        self.worker = worker
        self.state = None
        self._busy = False
        self._counting = False
        self.counts = None
        self._stride = 1
        self._timer = QTimer(self, singleShot=True, interval=100)
        self._timer.timeout.connect(lambda: self._submit(preview=True))
        self._build_controls()

    def _build_controls(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 16, 18, 14)
        layout.setSpacing(10)
        groups = QHBoxLayout()
        self.intensity_button = QPushButton("Intensidad", checkable=True)
        self.neighborhood_button = QPushButton("Vecindades", checkable=True)
        self.geometry_button = QPushButton("Geometría", checkable=True)
        self.kernel_button = QPushButton("Convolución y correlación", checkable=True)
        for button, group in ((self.intensity_button, "intensity"),
                              (self.neighborhood_button, "neighborhood"),
                              (self.geometry_button, "geometry"),
                              (self.kernel_button, "kernel")):
            button.clicked.connect(partial(self._select_group, group))
            groups.addWidget(button)
        groups.addStretch()
        self.histogram_button = QPushButton("Histogramas", checkable=True)
        self.histogram_button.toggled.connect(self._toggle_histograms)
        self.channel = QComboBox()
        self.channel.setAccessibleName("Canal del histograma")
        for name, key in (("RGB", "all"), ("Rojo", "r"), ("Verde", "g"), ("Azul", "b")):
            self.channel.addItem(name, key)
        self.channel.currentIndexChanged.connect(self._draw_counts)
        self.channel.hide()
        groups.addWidget(self.histogram_button)
        groups.addWidget(self.channel)
        self.log_button = QPushButton("Log", checkable=True)
        self.log_button.setToolTip("Escala logarítmica en ambos histogramas. Conserva los conteos.")
        self.log_button.hide()
        groups.addWidget(self.log_button)
        layout.addLayout(groups)
        layout.addLayout(self._build_methods())

        tools = QHBoxLayout()
        self.formula = QLabel(objectName="note")
        self.formula.setTextFormat(Qt.TextFormat.PlainText)
        tools.addWidget(self.formula, 1)
        self.slider = QSlider(Qt.Orientation.Horizontal)
        self.delta = QSpinBox()
        self.delta.setKeyboardTracking(False)
        self.delta.setMinimumWidth(92)
        for control in (self.slider, self.delta):
            tools.addWidget(control, 1 if control is self.slider else 0)
        self.slider.valueChanged.connect(self.delta.setValue)
        self.delta.valueChanged.connect(self._change_delta)
        self.detail_button = QPushButton("Ver cálculo")
        self.detail_button.clicked.connect(self._show_detail)
        tools.addWidget(self.detail_button)
        tools.addSpacing(14)
        self.cancel_button = QPushButton("Cancelar")
        self.cancel_button.clicked.connect(self.cancel)
        self.apply_button = QPushButton("Aplicar", objectName="primary")
        self.apply_button.clicked.connect(lambda: self._submit(preview=False))
        self.apply_button.setToolTip("Procesar a resolución completa")
        tools.addWidget(self.cancel_button)
        tools.addWidget(self.apply_button)
        layout.addLayout(tools)

        self.charts = (HistogramView(), HistogramView())
        self.charts[0].levelChanged.connect(self.charts[1].inspect)
        self.charts[1].levelChanged.connect(self.charts[0].inspect)
        pair = QHBoxLayout()
        pair.setSpacing(14)
        self.left, self.right = ImageCanvas(), ImageCanvas()
        self.input_title, self.output_title = QLabel(), QLabel()
        self.input_value, self.output_value = QLabel(), QLabel()
        for canvas, title, value, chart in (
            (self.left, self.input_title, self.input_value, self.charts[0]),
            (self.right, self.output_title, self.output_value, self.charts[1]),
        ):
            column = QVBoxLayout()
            column.setSpacing(8)
            title.setObjectName("heading")
            value.setObjectName("value")
            column.addWidget(title)
            column.addWidget(canvas, 1)
            column.addWidget(value)
            column.addWidget(chart)
            chart.hide()
            self.log_button.toggled.connect(chart.set_logarithmic)
            pair.addLayout(column, 1)
            canvas.pixelSelected.connect(self._select)
        self.left.viewportChanged.connect(self.right.sync_viewport)
        self.right.viewportChanged.connect(self.left.sync_viewport)
        layout.addLayout(pair, 1)

        actions = QHBoxLayout()
        fit = QPushButton("Ajustar")
        fit.clicked.connect(self.left.fit_image)
        actual = QPushButton("1:1")
        actual.clicked.connect(self.left.actual_size)
        self.dimensions = QLabel(objectName="muted")
        actions.addWidget(fit)
        actions.addWidget(actual)
        actions.addSpacing(8)
        actions.addWidget(self.dimensions)
        actions.addStretch()
        self.reset_button = QPushButton("Restablecer")
        self.reset_button.clicked.connect(self._reset)
        self.promote_button = QPushButton("Usar resultado como entrada")
        self.promote_button.clicked.connect(self._promote)
        actions.addWidget(self.reset_button)
        actions.addWidget(self.promote_button)
        layout.addLayout(actions)

    def _build_methods(self):
        methods = QHBoxLayout()
        self.buttons = {}
        for key, spec in OPERATIONS.items():
            button = QPushButton(spec.name, checkable=True)
            button.clicked.connect(partial(self._choose, key))
            self.buttons[key] = button
            methods.addWidget(button)
        self.brightness_button = self.buttons["brightness"]
        self.negative_button = self.buttons["negative"]
        self.contrast_button = self.buttons["contrast"]
        self.threshold_button = self.buttons["threshold"]

        self.size_box = QComboBox()
        self.border_box = QComboBox()
        for size in WINDOW_SIZES:
            self.size_box.addItem(f"{size} × {size}", size)
        for key, name in BORDERS.items():
            self.border_box.addItem(name, key)
        self.window_options = QWidget()
        options = QHBoxLayout(self.window_options)
        options.setContentsMargins(12, 0, 0, 0)
        for title, box in (("Ventana", self.size_box), ("Borde", self.border_box)):
            box.setAccessibleName(title)
            box.currentIndexChanged.connect(self._change_window)
            options.addWidget(QLabel(title))
            options.addWidget(box)
            options.addSpacing(10)
        methods.addWidget(self.window_options)
        self.mapping_dialog = None
        self.geometry_controls = GeometryControls()
        self.geometry_controls.explore.clicked.connect(self._explore)
        self.geometry_controls.changed.connect(self._configure_geometry)
        methods.addWidget(self.geometry_controls)
        self.kernel_controls = KernelControls()
        self.kernel_controls.changed.connect(self._configure_kernel)
        methods.addWidget(self.kernel_controls)
        methods.addStretch()
        return methods

    def _select_group(self, group):
        if group == "kernel":
            self._configure_kernel(self.state.kernel_method, self.state.kernel, self.state.border)
            return
        if group == "geometry":
            self._configure_geometry(self.state.geometry)
            return
        active = "neighborhood" if self.state.neighborhood else "intensity"
        if self.state.operation not in ("geometry", "kernel") and group == active:
            self._controls()
            return
        self._choose("mean" if group == "neighborhood" else "brightness")

    def _configure_kernel(self, method, kernel, border):
        self._schedule(self.state.configure_kernel(method, kernel, border))

    def _change_window(self):
        self._configure(self.state.operation, self.size_box.currentData(), self.border_box.currentData())

    def _show_detail(self):
        # La selección de la vista previa se expresa en coordenadas de la entrada.
        x, y = self._selected_center()
        state = self.state
        if state.operation == "geometry":
            dialog = SamplingDialog(state.input, state.geometry, x, y, self)
        elif state.operation == "kernel":
            dialog = KernelDetail(
                state.input, x, y, state.kernel, state.kernel_method, state.border, self,
            )
        else:
            dialog = NeighborhoodDialog(
                state.input, x, y, state.operation, state.delta, state.border, self,
            )
        dialog.exec()
        dialog.deleteLater()

    def clear(self):
        self.stop()
        self._clear_counts()
        self.state = self._output = None
        self._original_frame = self._input_frame = self._result_frame = None
        self.left.set_image(QImage())
        self.right.set_image(QImage())

    def load(self, original, x, y, frame=None):
        """Una nueva fuente elimina la cadena solo tras validar y preparar la imagen."""
        state = Experiment(original)
        if frame is None:
            frame = to_qimage(state.input)
        self._original_frame = frame
        self.stop()
        self.state = state
        self.geometry_controls.reset()
        self.kernel_controls.reset()
        self._x, self._y = x, y
        self._base(frame)

    def _controls(self):
        key = self.state.operation
        geometry = key == "geometry"
        rgb = self.state.input.ndim == 3
        local = self.state.neighborhood
        kernel = key == "kernel"
        self.kernel_button.setChecked(kernel)
        self.kernel_controls.setVisible(kernel)
        if kernel:
            self.kernel_controls.sync(self.state)
        self.intensity_button.setChecked(not (local or geometry or kernel))
        self.geometry_button.setChecked(geometry)
        self.geometry_controls.setVisible(geometry)
        if geometry:
            self.geometry_controls.sync(self.state)
        self.neighborhood_button.setChecked(local)
        self.window_options.setVisible(local)
        self.detail_button.setVisible(local or geometry or kernel)
        self.detail_button.setToolTip("Inspeccionar el origen y los pesos de interpolación" if geometry
                                      else "Examinar las muestras, pesos y productos del píxel seleccionado")
        current = self.state.result if self.state.can_promote else self.state.preview
        self.detail_button.setEnabled(not self._busy and current is not None and self._output is current)
        self.left.set_window_size(self.state.delta if (local or kernel) and self._stride == 1 else 0)
        if local:
            with QSignalBlocker(self.size_box), QSignalBlocker(self.border_box):
                self.size_box.setCurrentIndex(self.size_box.findData(self.state.delta))
                self.border_box.setCurrentIndex(self.border_box.findData(self.state.border))
        for name, button in self.buttons.items():
            button.setVisible(not (geometry or kernel) and (name in NEIGHBORHOODS) == local)
            button.setChecked(name == key)
        self.buttons["gray"].setEnabled(rgb)
        self.channel.setVisible(self.histogram_button.isChecked() and rgb)
        self._adjustment(key)
        self.cancel_button.setEnabled(self._busy)
        self.promote_button.setEnabled(self.state.can_promote and not self._busy)
        if geometry:
            self.formula.setText(self.state.geometry.formula)
            self.formula.setToolTip("Recorrido inverso · Lienzo fijo, fondo negro fuera de la imagen")
        elif kernel:
            current = self.state.kernel
            orientation = "Giro de 180°" if self.state.kernel_method == "convolution" else "Sin giro"
            self.formula.setText(
                f"{orientation}     ·     Σ (peso × v) / {current.divisor} {current.offset:+d}"
            )
            self.formula.setToolTip("Redondeo al entero más cercano y saturación entre 0 y 255 por canal.")
        elif local:
            vector = weights(key, self.state.delta)
            divisor = normalization(vector)
            numerator = "Σ v" if key == "mean" else "Σ (peso × v)"
            self.formula.setText(f"Salida = {numerator} / {divisor}     ·     Por canal")
            self.formula.setToolTip("Cada peso es el producto de los coeficientes de fila y columna.")
        else:
            self.formula.setText("Salida = " + _formula(key, self.state.delta))
            self.formula.setToolTip("v representa la intensidad de cada canal de entrada.")

    def _adjustment(self, key):
        if key == "kernel":
            self.slider.hide()
            self.delta.hide()
            return
        if key == "geometry":
            spec = PRESETS[self.state.geometry.key]
            suffix = spec.unit
            adjustable = bool(spec.unit)
        else:
            spec = OPERATIONS[key]
            suffix = " %" if key == "contrast" else ""
            adjustable = bool(spec.parameter)
        with QSignalBlocker(self.delta), QSignalBlocker(self.slider):
            self.delta.setSuffix(suffix)
            self.delta.setPrefix("β " if key == "sigmoid" else "")
            for control in (self.slider, self.delta):
                control.setVisible(adjustable)
                control.setEnabled(adjustable)
                control.setAccessibleName(spec.name)
                control.setRange(spec.low, spec.high)
                control.setValue(self.state.delta)

    def _toggle_histograms(self, visible):
        for chart in self.charts:
            chart.setVisible(visible)
        self.log_button.setVisible(visible)
        self.channel.setVisible(visible and self.state.input.ndim == 3)
        self._clear_counts()
        self.refresh_histograms()

    def _clear_counts(self):
        if self._counting:
            self.worker.discard()
            self._counting = False
        self.counts = None
        for chart in self.charts:
            chart.clear()

    def refresh_histograms(self):
        """Cuenta la pareja visible sin interrumpir una transformación pendiente."""
        if (not self.histogram_button.isChecked() or self._busy
                or self._counting or self.counts is not None):
            return
        self._counting = True
        source = self.state.sample() if self._stride > 1 else self.state.input
        self.worker.submit(jobs.histograms, (source, self._output), self._receive_counts)

    def _receive_counts(self, pair):
        self._counting = False
        first, second = pair
        self.counts = first, first if second is None else second
        self._draw_counts()

    def _draw_counts(self):
        if self.counts is not None:
            for chart, counts in zip(self.charts, self.counts, strict=True):
                chart.set_counts(counts, self.channel.currentData())

    def _base(self, frame):
        self._clear_counts()
        self._stride = 1
        self._output = None
        self._displayed_label = ""
        self._mapping = self._result_mapping = None
        self._result_frame = None
        self._input_frame = frame
        self.left.set_image(frame)
        self.right.set_image(frame)
        self.input_title.setText("Entrada  ·  Original" if not self.state.steps
                                 else f"Entrada  ·  Paso {self.state.steps}")
        self.output_title.setText("Referencia  ·  Sin aplicar")
        self._select(self._x, self._y)
        self._controls()
        self.refresh_histograms()
        self.message.emit("Elige una operación y ajusta sus parámetros. Aplicar calcula la imagen completa.")

    def _select(self, x, y):
        if self._mapping and self.sender() is self.left:
            target = project(self._mapping.direct, x * self._stride, y * self._stride)
            h, w = self._output.shape[:2]
            if target is not None:
                x, y = (nearest_index(v / self._stride) for v in target)
            if target is None or not (0 <= x < w and 0 <= y < h):
                self._readout()
                self.message.emit("El punto elegido se proyecta fuera de la salida visible.")
                return
        self._x, self._y = x * self._stride, y * self._stride
        if not self._mapping:
            self.left.select_pixel(x, y)
        self.right.select_pixel(x, y)
        self._readout()

    @property
    def selected_pixel(self):
        return self._x, self._y

    def _selected_center(self):
        step = self._stride
        return self._x // step * step, self._y // step * step

    def _readout(self):
        column, row = self._selected_center()
        x, y = column // self._stride, row // self._stride
        pos = f"[{row}, {column}]"
        before = _value(self.state.input, column, row)
        after = before if self._output is None else _value(self._output, x, y)
        if self._mapping:
            uv, points = source_at(self.state.input, self._mapping, column, row)
            marker = (uv[0] / self._stride, uv[1] / self._stride) if points else None
            self.left.mark_source(marker)
            text = f"Origen (x, y) = ({uv[0]:.3f}, {uv[1]:.3f})" if points else "Sin muestra · Fondo negro"
            self.input_value.setText(text)
        else:
            self.input_value.setText(f"{pos}     {before}")
        self.output_value.setText(f"{pos}     {after}")
        h, w = self.state.input.shape[:2]
        size = f"{w} × {h} px"
        if self._stride > 1:
            size += f"   ·   Muestreo cada {self._stride} px"
        self.dimensions.setText(size)

    def _change_delta(self, delta):
        if self.state.operation == "geometry":
            self.geometry_controls.adjust(delta)
        else:
            self._configure(self.state.operation, delta)

    def _choose(self, operation):
        self._configure(operation, self.state.setting(operation))

    def _configure(self, operation, delta, border=None):
        self._schedule(self.state.configure(operation, delta, border=border))

    def _explore(self):
        self.stop()
        try:
            dialog = MappingDialog(self.state.input, self.state.geometry, self.worker, self)
        except (ValueError, MemoryError) as error:
            self.message.emit(str(error) or "Memoria insuficiente para explorar la imagen.")
            self.refresh_histograms()
            return
        self.mapping_dialog = dialog
        dialog.finished.connect(self._finish_study)
        dialog.open()

    def _finish_study(self):
        self.worker.discard()
        dialog, self.mapping_dialog = self.mapping_dialog, None
        dialog.deleteLater()
        if dialog.transfer is not None:
            self.geometry_controls.use_matrix(dialog.transfer, dialog.interpolation.currentData())
        elif dialog.chosen is not None:
            try:
                frame = to_qimage(dialog.chosen)
                self.state.use_mapped_image(dialog.chosen)
                self._base(frame)
            except (ValueError, MemoryError) as error:
                self.message.emit(str(error) or "Memoria insuficiente para encadenar el resultado.")
                self.refresh_histograms()
        else:
            self.refresh_histograms()

    def _configure_geometry(self, geometry):
        self._schedule(self.state.configure_geometry(geometry))

    def _schedule(self, changed):
        if not changed:
            self._controls()
            return
        self._timer.stop()
        if self._busy:
            self.worker.discard()
        self._clear_counts()
        if self._output is not None:
            self.output_title.setText(f"Anterior  ·  {self._displayed_label}")
        self._busy = True
        self._controls()
        self._timer.start()
        self.message.emit("Preparando vista previa…")

    def _submit(self, preview):
        self._clear_counts()
        self._timer.stop()
        state = self.state
        token = state.begin(preview)
        self._busy = True
        self._controls()
        if not preview:
            self.message.emit("Aplicando a resolución completa…")
        receive = partial(self._receive, token, preview)
        stride = state.stride if preview else 1
        if state.operation == "geometry":
            args = (state.input, state.geometry.direct, state.geometry.interpolation, stride)
            self.worker.submit(jobs.geometry, args, receive)
        elif state.operation == "kernel":
            args = (state.input, state.kernel, state.kernel_method, state.border, stride)
            self.worker.submit(jobs.kernel_filter, args, receive)
        elif state.neighborhood:
            args = (state.input, state.operation, state.delta, state.border, stride)
            self.worker.submit(jobs.neighborhood, args, receive)
        else:
            source = state.sample() if preview else state.input
            self.worker.submit(jobs.transform, (source, state.operation, state.delta), receive)

    def _receive(self, token, preview, image):
        state = self.state
        stride = state.stride if preview else 1
        try:
            output = to_qimage(image)
            source = to_qimage(state.sample()) if stride > 1 else self._input_frame
            if not state.complete(token, image):
                return
        except (TypeError, ValueError, MemoryError) as error:
            self.cancel()
            self.message.emit(f"Error · {error or 'Memoria insuficiente.'}")
            return
        self._busy = False
        self._mapping = state.geometry if state.operation == "geometry" else None
        self._output = state.preview if preview else state.result
        self._show_pair(source, output, stride)
        if not preview:
            self._result_frame = output
            self._result_mapping = self._mapping
        self._displayed_label = state.label
        kind = "Vista previa" if preview else "Resultado"
        self.output_title.setText(f"{kind}  ·  {self._displayed_label}")
        self._controls()
        self.refresh_histograms()
        self.message.emit("Vista previa. Pulsa Aplicar para poder encadenar el resultado."
                          if preview else "Cálculo completo. La entrada sigue intacta hasta que elijas usar el resultado.")

    def _show_pair(self, source, output, stride):
        reset = self._stride != stride
        self._stride = stride
        self.left.set_image(source, reset=reset)
        self.right.set_image(output, reset=reset)
        if reset:
            self.right.select_pixel(self._x // stride, self._y // stride)
        if not self._mapping:
            self.left.mark_source((self._x // stride, self._y // stride))
        self._readout()

    def stop(self):
        if self._counting:
            self._clear_counts()
        self._timer.stop()
        if self._busy:
            self.worker.discard()
            self.state.cancel()
            self._busy = False
            if self.state.result is not None and not self.state.can_promote:
                self._mapping = self._result_mapping
                self._output = self.state.result
                self._displayed_label = self.state.result_label
                self._show_pair(self._input_frame, self._result_frame, 1)
                self.output_title.setText(f"Anterior  ·  {self._displayed_label}")
            self._controls()

    def handle_error(self):
        if self._counting:
            self.histogram_button.setChecked(False)
        else:
            self.stop()
            if self.state is not None and self.isVisible():
                self.refresh_histograms()

    def cancel(self):
        self.stop()
        self.refresh_histograms()
        self.message.emit("Cálculo cancelado. Se conserva la entrada.")

    def _promote(self):
        if not self._busy and self.state.promote():
            self._base(self._result_frame)

    def use_complete_plane(self, plane):
        frame = to_qimage(plane)
        self.state.use_complete_plane(plane)
        self._base(frame)

    def _reset(self):
        self.stop()
        self.state.reset()
        self.geometry_controls.reset()
        self.kernel_controls.reset()
        self._base(self._original_frame)
