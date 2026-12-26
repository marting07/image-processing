"""Base de las prácticas de Visión II con una imagen o una escena conocida.

El cálculo tiene dos pasos. El primero prepara un campo costoso y el segundo
detecta sobre él. Un control de detección repite solo el segundo.
"""

from PyQt6.QtWidgets import (
    QDialog, QGridLayout, QHBoxLayout, QLabel, QPushButton, QStackedWidget, QVBoxLayout, QWidget,
)

from image_processing.adapters import jobs
from image_processing.adapters.images import to_qimage
from image_processing.app.region_canvas import linked_grid
from image_processing.app.signal_controls import choice, number
from image_processing.lab.fourier import center_region


class SceneDialog(QDialog):
    title = brand = known_label = ""
    preparing = "Preparando la entrada…"
    detecting = "Detectando…"
    # Vistas con las coordenadas de la imagen. Con tres queda libre la última celda.
    linked = 4
    # Lado máximo del recorte que se analiza.
    largest = 512
    # Una imagen con un lado mayor se abre reducida.
    photo = 1024

    def __init__(self, image, worker, source, parent, *, experimenting):
        super().__init__(parent)
        self.setWindowTitle(self.title)
        self.resize(1160, 790)
        self.original, self.reduced, self.shrunk = image, None, False
        self.image = self._region(image)
        self.fits = self.image.shape == image.shape
        self.can_chain = experimenting and self.fits
        self.source, self.experimenting = source, experimenting
        self.worker = worker
        self.chosen = self.field = self.data = self.pixel = self.shown = self.study = None
        self._inputs()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.addLayout(self._header())
        for row in self._controls():
            layout.addLayout(row)
        self.summary = QLabel(objectName="note", wordWrap=True)
        layout.addWidget(self.summary)
        self.stack = QStackedWidget()
        self.stack.addWidget(self._panels())
        self.stack.addWidget(QWidget())
        layout.addWidget(self.stack, 1)
        layout.addLayout(self._footer())
        for box in (self.scene, self.channel, self.framing):
            box.currentIndexChanged.connect(self.calculate)
        self.noise.valueChanged.connect(self.calculate)

    # Cada práctica define sus controles, sus trabajos y sus vistas.

    def _region(self, image):
        height, width = image.shape[:2]
        return center_region(image, (min(width, self.largest), min(height, self.largest)))

    @property
    def whole(self):
        return self.framing.currentData() == "whole"

    @property
    def origin(self):
        height, width = self.image.shape[:2]
        if self.fits:
            part = "Completa"
        elif not self.shrunk:
            part = "Recorte central"
        else:
            part = "Reducida" if self.image.shape == self.reduced.shape else "Parte reducida"
        return f"{self.source}   ·   {part}   ·   {width} × {height}"

    def _controls(self):
        raise NotImplementedError

    def _canvas(self):
        raise NotImplementedError

    def _fill_side(self, column):
        raise NotImplementedError

    def _fill_grid(self, grid):
        """Ocupa la celda libre cuando hay menos de cuatro vistas enlazadas."""

    def _share(self, study):
        """Pasa a otra práctica los parámetros comunes antes de su primer cálculo."""

    def _sync_controls(self):
        """Ajusta la disponibilidad de los controles a la selección."""

    def _field_job(self):
        raise NotImplementedError

    def _detection_job(self):
        raise NotImplementedError

    def _views(self):
        raise NotImplementedError

    def _show_result(self):
        raise NotImplementedError

    def _shape(self):
        """Alto y ancho comunes de las vistas enlazadas."""
        return self.field.plane.shape

    def _start_pixel(self, size):
        return size[0] // 2, size[1] // 2

    def _inspect(self, x, y):
        raise NotImplementedError

    def _inputs(self):
        self.scene = choice("Escena", (("image", "Imagen"), ("figures", self.known_label)))
        channels = [("gray", "Gris")]
        if self.image.ndim == 3:
            channels.extend((("r", "Rojo"), ("g", "Verde"), ("b", "Azul")))
        self.channel = choice("Canal", channels)
        self.framing = choice("Encuadre", (("crop", "Recorte"), ("whole", "Reducida")))
        if max(self.original.shape[:2]) > self.photo:
            self.framing.setCurrentIndex(1)
        self.noise = number("Ruido σ en niveles", 0, 50, 10)
        self.channel_label, self.noise_label = QLabel("Canal"), QLabel("Ruido σ")
        self.input_fields = ((self.channel_label, self.channel), (self.noise_label, self.noise))

    def _header(self):
        self.head = head = QHBoxLayout()
        head.addWidget(QLabel(self.brand, objectName="brand"))
        head.addWidget(self.scene)
        head.addWidget(self.framing)
        self.info = QLabel(objectName="muted")
        head.addWidget(self.info)
        head.addStretch()
        for text, action in (("−", "zoom_out"), ("+", "zoom_in"), ("Ajustar", "fit_image")):
            button = QPushButton(text)
            button.setAutoDefault(False)
            button.clicked.connect(lambda checked, name=action: getattr(self.frames[0], name)())
            head.addWidget(button)
        return head

    @staticmethod
    def _row(fields):
        row = QHBoxLayout()
        for text, widget in fields:
            row.addWidget(text if isinstance(text, QLabel) else QLabel(text))
            row.addWidget(widget)
        row.addStretch()
        return row

    def _panels(self):
        page = QWidget()
        body = QHBoxLayout(page)
        body.setContentsMargins(0, 0, 0, 0)
        grid = QGridLayout()
        self.labels = [QLabel(objectName="heading") for _ in range(self.linked)]
        self.frames = tuple(self._canvas() for _ in range(self.linked))
        linked_grid(grid, self.labels, self.frames)
        self._fill_grid(grid)
        for frame in self.frames:
            frame.pixelSelected.connect(self._select)
        body.addLayout(grid, 1)
        side = QWidget()
        side.setFixedWidth(320)
        column = QVBoxLayout(side)
        self._fill_side(column)
        self.point = QLabel(objectName="heading")
        column.addWidget(self.point)
        self.readout = QLabel(objectName="note", wordWrap=True)
        column.addWidget(self.readout)
        column.addStretch()
        body.addWidget(side)
        return page

    def _footer(self):
        self.foot = footer = QHBoxLayout()
        self.status = QLabel(objectName="muted", wordWrap=True)
        footer.addWidget(self.status, 1)
        self.cancel = QPushButton("Cancelar")
        self.cancel.clicked.connect(lambda: self.clear("Cálculo cancelado."))
        self.retry = QPushButton("Reintentar")
        self.retry.clicked.connect(self.calculate)
        self.back = QPushButton("Volver")
        self.back.clicked.connect(self.reject)
        for button in (self.cancel, self.retry, self.back):
            button.setAutoDefault(False)
            footer.addWidget(button)
        return footer

    @property
    def known(self):
        return self.scene.currentData() == "figures"

    def clear(self, message):
        self.worker.discard()
        self.field = self.data = None
        self.stack.setCurrentIndex(1)
        self.summary.setText(message)
        self.status.clear()
        self.retry.show()
        self.cancel.hide()

    def _wait(self, message):
        self.clear(message)
        self._sync_controls()
        self.retry.hide()
        self.cancel.show()

    def calculate(self):
        self._wait(self.preparing)
        for widget in (self.channel_label, self.channel):
            widget.setVisible(not self.known)
        for widget in (self.noise_label, self.noise):
            widget.setVisible(self.known)
        framed = self.scene.currentData() == "image" and not self.fits
        self.framing.setVisible(framed)
        self.shrunk = framed and self.whole
        if self.shrunk and self.reduced is None:
            # Al terminar se repite el cálculo con los controles vigentes.
            self.worker.submit(jobs.reduce_photo, (self.original, self.largest), self._receive_photo)
            return
        self.image = self._region(self.reduced if self.shrunk else self.original)
        self.info.setText("Escena sintética   ·   256 × 256" if self.known else self.origin)
        self.worker.submit(*self._field_job(), self._receive_field)

    def _receive_photo(self, image):
        self.reduced = image
        self.calculate()

    def _receive_field(self, field):
        self.field = field
        self.detect()

    def detect(self):
        """Conserva el campo vigente. Si aún se calcula, la detección lo seguirá."""
        field = self.field
        if field is None:
            self._sync_controls()
            # Tras cancelar no hay campo ni cálculo pendiente que lo entregue.
            if not self.retry.isHidden():
                self.calculate()
            return
        self._wait(self.detecting)
        self.field = field
        self.worker.submit(*self._detection_job(), self._receive)

    def _receive(self, data):
        self.data = data
        size = self._shape()[::-1]
        # Cambiar de escena cambia las dimensiones y exige volver a encuadrar.
        resized = size != self.shown
        try:
            for frame, label, (title, array) in zip(self.frames, self.labels, self._views(),
                                                    strict=True):
                label.setText(title)
                frame.setAccessibleName(title)
                frame.set_image(to_qimage(array), reset=resized)
        except (ValueError, MemoryError):
            self.clear("No se pudo mostrar el resultado.")
            return
        self.shown = size
        self._show_result()
        self.stack.setCurrentIndex(0)
        self.cancel.hide()
        if resized:
            self.pixel = self._start_pixel(size)
        self._select(*self.pixel)

    def _select(self, x, y):
        if self.data is None:
            return
        self.pixel = x, y
        for frame in self.frames:
            frame.select_pixel(x, y)
        self._inspect(x, y)

    def _open_practice(self, dialog_type):
        """Abre otra práctica con la misma imagen, escena, canal, encuadre y ruido."""
        self.study = dialog_type(self.original, self.worker, self.source, self,
                                 experimenting=self.can_chain)
        for name in ("scene", "channel", "framing"):
            getattr(self.study, name).setCurrentIndex(getattr(self, name).currentIndex())
        self.study.noise.setValue(self.noise.value())
        self._share(self.study)
        self.study.finished.connect(self._finish_practice)
        self.study.open()
        self.study.calculate()

    def _finish_practice(self):
        self.worker.discard()
        self.chosen = self.study.chosen
        self.study.deleteLater()
        self.study = None
        if self.chosen is not None:
            self.accept()

    def done(self, result):
        if self.study is not None:
            self.study.reject()
        super().done(result)


class ModelSwitch:
    """Varios modelos se calculan a la vez. El selector model solo cambia la vista."""

    @property
    def estimate(self):
        return self.data.estimates[self.model.currentData()]

    def _show_model(self):
        if self.data is None:
            return
        for frame, label, (title, array) in zip(self.frames, self.labels, self._views(), strict=True):
            label.setText(title)
            frame.setAccessibleName(title)
            frame.set_image(to_qimage(array), reset=False)
        self._show_result()
        self._inspect(*self.pixel)
