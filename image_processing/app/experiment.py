"""Práctica interactiva de operadores puntuales sobre una entrada explícita."""

from functools import partial

from PyQt6.QtCore import QSignalBlocker, Qt, QTimer, pyqtSignal
from PyQt6.QtGui import QImage
from PyQt6.QtWidgets import (
    QHBoxLayout, QLabel, QPushButton, QSlider, QSpinBox, QVBoxLayout, QWidget,
)

from image_processing.adapters import jobs
from image_processing.adapters.images import to_qimage
from image_processing.app.canvas import ImageCanvas
from image_processing.lab.experiment import Experiment


def _value(image, x, y):
    sample = image[y, x]
    return str(int(sample)) if image.ndim == 2 else str(tuple(map(int, sample)))


class ExperimentPanel(QWidget):
    message = pyqtSignal(str)

    def __init__(self, worker):
        super().__init__()
        self.worker = worker
        self.state = None
        self._busy = False
        self._stride = 1
        self._timer = QTimer(self, singleShot=True, interval=100)
        self._timer.timeout.connect(lambda: self._submit(preview=True))
        self._build_controls()

    def _build_controls(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 16, 18, 14)
        layout.setSpacing(14)
        tools = QHBoxLayout()
        self.brightness_button = QPushButton("Brillo", checkable=True)
        self.negative_button = QPushButton("Negativo", checkable=True)
        self.brightness_button.clicked.connect(lambda: self._configure("brightness"))
        self.negative_button.clicked.connect(lambda: self._configure("negative"))
        tools.addWidget(self.brightness_button)
        tools.addWidget(self.negative_button)
        tools.addSpacing(14)
        self.slider = QSlider(Qt.Orientation.Horizontal)
        self.delta = QSpinBox()
        self.delta.setKeyboardTracking(False)
        self.delta.setMinimumWidth(92)
        for control in (self.slider, self.delta):
            control.setRange(-255, 255)
            control.setAccessibleName("Ajuste de brillo")
            tools.addWidget(control)
        self.slider.valueChanged.connect(self.delta.setValue)
        self.delta.valueChanged.connect(self._change_delta)
        tools.addSpacing(14)
        self.cancel_button = QPushButton("Cancelar")
        self.cancel_button.clicked.connect(self.cancel)
        self.apply_button = QPushButton("Aplicar", objectName="primary")
        self.apply_button.clicked.connect(lambda: self._submit(preview=False))
        self.apply_button.setToolTip("Procesar a resolución completa")
        tools.addWidget(self.cancel_button)
        tools.addWidget(self.apply_button)
        layout.addLayout(tools)

        self.formula = QLabel(objectName="note")
        layout.addWidget(self.formula)
        pair = QHBoxLayout()
        pair.setSpacing(14)
        self.left, self.right = ImageCanvas(), ImageCanvas()
        self.input_title, self.output_title = QLabel(), QLabel()
        self.input_value, self.output_value = QLabel(), QLabel()
        for canvas, title, value in (
            (self.left, self.input_title, self.input_value),
            (self.right, self.output_title, self.output_value),
        ):
            column = QVBoxLayout()
            column.setSpacing(8)
            title.setObjectName("heading")
            value.setObjectName("value")
            column.addWidget(title)
            column.addWidget(canvas, 1)
            column.addWidget(value)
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

    def clear(self):
        self.stop()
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
        self._x, self._y = x, y
        self._restore_controls()
        self._base(frame)

    def _restore_controls(self):
        with QSignalBlocker(self.delta), QSignalBlocker(self.slider):
            self.delta.setValue(0)
            self.slider.setValue(0)

    def _controls(self):
        brightness = self.state.operation == "brightness"
        self.brightness_button.setChecked(brightness)
        self.negative_button.setChecked(not brightness)
        self.slider.setEnabled(brightness)
        self.delta.setEnabled(brightness)
        self.cancel_button.setEnabled(self._busy)
        self.promote_button.setEnabled(self.state.can_promote and not self._busy)
        rule = (f"Brillo     ·     salida = limitar(entrada {self.state.delta:+d}, 0, 255)"
                if brightness else "Negativo     ·     salida = 255 − entrada")
        self.formula.setText(rule + "     ·     Por canal" if self.state.input.ndim == 3 else rule)

    def _base(self, frame):
        self._stride = 1
        self._output = None
        self._result_frame = None
        self._input_frame = frame
        self.left.set_image(frame)
        self.right.set_image(frame)
        self.input_title.setText("Entrada  ·  Original" if not self.state.steps
                                 else f"Entrada  ·  Paso {self.state.steps}")
        self.output_title.setText("Referencia  ·  Sin aplicar")
        self._select(self._x, self._y)
        self._controls()
        self.message.emit("Ajusta el brillo o elige Negativo. Aplicar calcula la imagen completa.")

    def _select(self, x, y):
        self._x, self._y = x * self._stride, y * self._stride
        self.left.select_pixel(x, y)
        self.right.select_pixel(x, y)
        self._readout()

    def _readout(self):
        x, y = self._x // self._stride, self._y // self._stride
        row, column = y * self._stride, x * self._stride
        pos = f"[{row}, {column}]"
        before = _value(self.state.input, column, row)
        after = before if self._output is None else _value(self._output, x, y)
        self.input_value.setText(f"{pos}     {before}")
        self.output_value.setText(f"{pos}     {after}")
        h, w = self.state.input.shape[:2]
        size = f"{w} × {h} px"
        if self._stride > 1:
            size += f"   ·   Muestreo cada {self._stride} px"
        self.dimensions.setText(size)

    def _change_delta(self, delta):
        self.slider.setValue(delta)
        self._configure("brightness")

    def _configure(self, operation):
        delta = self.delta.value() if operation == "brightness" else 0
        if (operation, delta) == (self.state.operation, self.state.delta):
            self._controls()
            return
        self._timer.stop()
        if self._busy:
            self.worker.discard()
        self.state.configure(operation, delta)
        if self._output is not None:
            self.output_title.setText(f"Anterior  ·  {self._displayed_label}")
        self._busy = True
        self._controls()
        self._timer.start()
        self.message.emit("Preparando vista previa…")

    def _submit(self, preview):
        self._timer.stop()
        state = self.state
        token = state.begin(preview)
        source = state.sample() if preview else state.input
        self._busy = True
        self._controls()
        if not preview:
            self.message.emit("Aplicando a resolución completa…")
        self.worker.submit(
            jobs.transform, (source, state.operation, state.delta),
            partial(self._receive, token, preview),
        )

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
        self._output = state.preview if preview else state.result
        self._show_pair(source, output, stride)
        if not preview:
            self._result_frame = output
        self._displayed_label = state.label
        kind = "Vista previa" if preview else "Resultado"
        self.output_title.setText(f"{kind}  ·  {self._displayed_label}")
        self._controls()
        self.message.emit("Vista previa. Pulsa Aplicar para poder encadenar el resultado."
                          if preview else "Cálculo completo. La entrada sigue intacta hasta que elijas usar el resultado.")

    def _show_pair(self, source, output, stride):
        reset = self._stride != stride
        self._stride = stride
        self.left.set_image(source, reset=reset)
        self.right.set_image(output, reset=reset)
        if reset:
            for canvas in (self.left, self.right):
                canvas.select_pixel(self._x // stride, self._y // stride)
        self._readout()

    def stop(self):
        self._timer.stop()
        if self._busy:
            self.worker.discard()
            self.state.cancel()
            self._busy = False
            if self.state.result is not None and not self.state.can_promote:
                self._output = self.state.result
                self._displayed_label = self.state.result_label
                self._show_pair(self._input_frame, self._result_frame, 1)
                self.output_title.setText(f"Anterior  ·  {self._displayed_label}")
            self._controls()

    def cancel(self):
        self.stop()
        self.message.emit("Cálculo cancelado. Se conserva la entrada.")

    def _promote(self):
        if not self._busy and self.state.promote():
            self._base(self._result_frame)

    def _reset(self):
        self.stop()
        self.state.reset()
        self._restore_controls()
        self._base(self._original_frame)
