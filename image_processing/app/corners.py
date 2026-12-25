"""Puntos de interés por tensor de estructura, con lectura de cada ventana."""

from math import sqrt

from PyQt6.QtWidgets import (
    QDialog, QGridLayout, QHBoxLayout, QLabel, QPushButton, QStackedWidget, QVBoxLayout, QWidget,
)

from image_processing.adapters import jobs
from image_processing.adapters.images import to_qimage
from image_processing.app.corner_canvas import EXTRA, FOUND, MISSING, GradientCloud, PointCanvas
from image_processing.app.region_canvas import linked_grid
from image_processing.app.signal_controls import choice, number
from image_processing.lab.corners import RATIO, classify
from image_processing.lab.fourier import center_region
from image_processing.operations.spatial_kernels import smooth_kernel
from image_processing.operations.structure_tensor import direction, support


class CornersDialog(QDialog):
    # La salida es una lista de puntos y no se encadena como imagen.
    chosen = None

    def __init__(self, image, worker, source, parent, *, experimenting):
        super().__init__(parent)
        self.setWindowTitle("Visión II · Puntos y tensor de estructura")
        self.resize(1160, 790)
        h, w = image.shape[:2]
        self.image = center_region(image, (min(w, 512), min(h, 512)))
        h, w = self.image.shape[:2]
        area = "Completa" if self.image.shape == image.shape else "Recorte central"
        self.origin = f"{source}   ·   {area}   ·   {w} × {h}"
        self.worker = worker
        self.field = self.data = self.pixel = self.shown = None
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.addLayout(self._header())
        layout.addLayout(self._tensor_controls())
        layout.addLayout(self._point_controls())
        self.summary = QLabel(objectName="note", wordWrap=True)
        layout.addWidget(self.summary)
        self.stack = QStackedWidget()
        self.stack.addWidget(self._panels())
        self.stack.addWidget(QWidget())
        layout.addWidget(self.stack, 1)
        layout.addLayout(self._footer())
        for box in (self.scene, self.channel):
            box.currentIndexChanged.connect(self.calculate)
        for spin in (self.noise, self.derivative, self.window_sigma):
            spin.valueChanged.connect(self.calculate)
        self.method.currentIndexChanged.connect(self.detect)
        for spin in (self.k, self.fraction, self.radius, self.contrast):
            spin.valueChanged.connect(self.detect)

    def _header(self):
        head = QHBoxLayout()
        head.addWidget(QLabel("Puntos", objectName="brand"))
        self.scene = choice("Escena", (("image", "Imagen"), ("figures", "Esquinas conocidas")))
        head.addWidget(self.scene)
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

    def _tensor_controls(self):
        channels = [("gray", "Gris")]
        if self.image.ndim == 3:
            channels.extend((("r", "Rojo"), ("g", "Verde"), ("b", "Azul")))
        self.channel = choice("Canal", channels)
        self.noise = number("Ruido σ en niveles", 0, 50, 10)
        self.channel_label, self.noise_label = QLabel("Canal"), QLabel("Ruido σ")
        self.derivative = number("σ de la derivada en píxeles", 0.6, 2.5, 1.0, 0.1)
        self.window_sigma = number("σ de la ventana en píxeles", 0.6, 2.5, 1.5, 0.1)
        return self._row(((self.channel_label, self.channel), (self.noise_label, self.noise),
                          ("Derivada σ", self.derivative), ("Ventana σ", self.window_sigma)))

    def _point_controls(self):
        self.method = choice("Respuesta", (("minimum", "Shi–Tomasi · λ₂"), ("harris", "Harris · R")))
        self.k = number("Constante k de Harris", 0.02, 0.2, 0.05, 0.01)
        self.fraction = number("Umbral en porcentaje del máximo", 1, 100, 20)
        self.fraction.setSuffix(" %")
        self.radius = number("Separación en píxeles", 1, 30, 5)
        self.contrast = number("Contraste mínimo en niveles por píxel", 1, 60, 6)
        return self._row((("Respuesta", self.method), ("k", self.k), ("Umbral", self.fraction),
                          ("Separación", self.radius), ("Contraste mín.", self.contrast)))

    def _panels(self):
        page = QWidget()
        body = QHBoxLayout(page)
        body.setContentsMargins(0, 0, 0, 0)
        grid = QGridLayout()
        self.labels = [QLabel(objectName="heading") for _ in range(4)]
        self.frames = tuple(PointCanvas() for _ in range(4))
        linked_grid(grid, self.labels, self.frames)
        for frame in self.frames:
            frame.pixelSelected.connect(self._select)
        body.addLayout(grid, 1)
        side = QWidget()
        side.setFixedWidth(320)
        column = QVBoxLayout(side)
        column.addWidget(QLabel("Gradientes de la ventana", objectName="heading"))
        self.cloud = GradientCloud()
        column.addWidget(self.cloud)
        column.addWidget(QLabel("Azul · Gradiente de cada píxel\nNaranja · √λ₁       Verde · √λ₂",
                                objectName="muted"))
        self.point = QLabel(objectName="heading")
        column.addWidget(self.point)
        self.readout = QLabel(objectName="note", wordWrap=True)
        column.addWidget(self.readout)
        column.addStretch()
        body.addWidget(side)
        return page

    def _footer(self):
        footer = QHBoxLayout()
        self.status = QLabel(objectName="muted", wordWrap=True)
        footer.addWidget(self.status, 1)
        self.cancel = QPushButton("Cancelar")
        self.cancel.clicked.connect(lambda: self.clear("Cálculo cancelado."))
        self.retry = QPushButton("Reintentar")
        self.retry.clicked.connect(self.calculate)
        back = QPushButton("Volver")
        back.clicked.connect(self.reject)
        for button in (self.cancel, self.retry, back):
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
        self.k.setEnabled(self.method.currentData() == "harris")
        self.retry.hide()
        self.cancel.show()

    def calculate(self):
        self._wait("Calculando el tensor de estructura…")
        for widget in (self.channel_label, self.channel):
            widget.setVisible(not self.known)
        for widget in (self.noise_label, self.noise):
            widget.setVisible(self.known)
        self.info.setText("Escena sintética   ·   256 × 256" if self.known else self.origin)
        self.worker.submit(jobs.corner_field, (
            self.image, self.channel.currentData(), self.scene.currentData(), self.noise.value(),
            self.derivative.value(), self.window_sigma.value(),
        ), self._receive_field)

    def _receive_field(self, field):
        self.field = field
        self.detect()

    def detect(self):
        """Conserva el tensor vigente. Si aún se calcula, la detección lo seguirá."""
        field = self.field
        if field is None:
            self.k.setEnabled(self.method.currentData() == "harris")
            # Tras cancelar no hay tensor ni cálculo pendiente que lo entregue.
            if not self.retry.isHidden():
                self.calculate()
            return
        self._wait("Buscando máximos locales…")
        self.field = field
        self.worker.submit(jobs.corner_points, (
            field, self.method.currentData(), self.k.value(), self.fraction.value() / 100,
            self.radius.value(), self.contrast.value(),
        ), self._receive)

    def _receive(self, data):
        self.data = data
        field = self.field
        harris = self.method.currentData() == "harris"
        titles = ("Entrada y puntos", "Cambio máximo · √λ₁",
                  "Respuesta de Harris · R" if harris else "Respuesta · λ₂",
                  "Plano, borde y esquina")
        size = field.plane.shape[::-1]
        # Cambiar de escena cambia las dimensiones y exige volver a encuadrar.
        resized = size != self.shown
        try:
            for frame, label, title, array in zip(
                self.frames, self.labels, titles,
                (field.plane, field.major_view, data.response_view, data.class_view), strict=True,
            ):
                label.setText(title)
                frame.setAccessibleName(title)
                frame.set_image(to_qimage(array), reset=resized)
        except (ValueError, MemoryError):
            self.clear("No se pudo mostrar el resultado.")
            return
        self.shown = size
        self.frames[0].set_marks(self._marks())
        self._summarize()
        self.stack.setCurrentIndex(0)
        self.cancel.hide()
        if resized:
            self.pixel = size[0] // 2, size[1] // 2
            if data.points:
                self.pixel = data.points[0].x, data.points[0].y
        self._select(*self.pixel)

    def _marks(self):
        extra = set(self.data.match.extra) if self.data.match else ()
        marks = [(p.x, p.y, EXTRA if i in extra else FOUND, False)
                 for i, p in enumerate(self.data.points)]
        if self.data.match:
            missing = set(self.data.match.missing)
            marks.extend((x, y, MISSING if j in missing else "#ffffff", True)
                         for j, (x, y) in enumerate(self.field.expected))
        return marks

    def _summarize(self):
        d = self.data
        flat, edge, corner = (100 * n / self.field.plane.size for n in d.counts)
        text = (f"{len(d.points)} puntos   ·   Plano {flat:.1f} %   ·   Borde {edge:.1f} %   ·   "
                f"Esquina {corner:.1f} %")
        status = "Abajo a la derecha   ·   Oscuro · Plano       Azul · Borde       Naranja · Esquina"
        if d.match is not None:
            m = d.match
            mean = "—" if m.mean is None else f"{m.mean:.2f} px"
            text += (f"       |       {len(m.found)} de {len(self.field.expected)} esquinas   ·   "
                     f"{len(m.extra)} sobrantes   ·   {len(m.missing)} faltantes   ·   "
                     f"Distancia media {mean}")
            status = ("Aspa blanca · Esquina conocida       Aspa azul · Falta       "
                      "Círculo verde · Acierto       Círculo naranja · Sobra")
        self.summary.setText(text)
        self.status.setText(status)

    def _window(self, x, y):
        """Gradientes de la ventana dentro de la imagen, con peso relativo al centro."""
        t = self.field.tensor
        radius = support(self.window_sigma.value())
        weights = smooth_kernel("gaussian", radius, self.window_sigma.value())
        height, width = self.field.plane.shape
        peak = weights[radius] ** 2
        for j in range(max(0, y - radius), min(height, y + radius + 1)):
            for i in range(max(0, x - radius), min(width, x + radius + 1)):
                weight = weights[j - y + radius] * weights[i - x + radius] / peak
                yield float(t.dx[j, i]), float(t.dy[j, i]), weight

    def _select(self, x, y):
        if self.data is None:
            return
        self.pixel = x, y
        for frame in self.frames:
            frame.set_window_size(2 * support(self.window_sigma.value()) + 1)
            frame.select_pixel(x, y)
        t = self.field.tensor
        xx, xy, yy = (float(plane[y, x]) for plane in (t.xx, t.xy, t.yy))
        major, minor = float(t.major[y, x]), float(t.minor[y, x])
        angle = direction(xx, xy, yy)
        self.cloud.set_window(self._window(x, y), major, minor, angle)
        kind = classify(major, minor, self.contrast.value())
        height, width = self.field.plane.shape
        inside = t.margin <= x < width - t.margin and t.margin <= y < height - t.margin
        ratio = f"{minor / major:.3f}" if major > 1e-10 else "indefinido"
        turn = "sin dirección única" if angle is None else f"{angle:.1f}°"
        self.point.setText(f"{('Plano', 'Borde', 'Esquina')[kind]}   ·   ({x}, {y})")
        self.readout.setText(
            f"J = [ {xx:.2f}   {xy:.2f} ;   {xy:.2f}   {yy:.2f} ]\n"
            f"λ₁ {major:.2f}   ·   √λ₁ {sqrt(major):.2f} niveles/px\n"
            f"λ₂ {minor:.2f}   ·   √λ₂ {sqrt(minor):.2f} niveles/px\n"
            f"λ₂/λ₁ {ratio}   ·   Esquina desde {RATIO:g}\n"
            f"Dirección de cambio máximo · {turn}\n"
            f"Respuesta {float(self.data.response[y, x]):.4g}"
            + ("" if inside else "\nEn el margen del borde no se buscan puntos."))
