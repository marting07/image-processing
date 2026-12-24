"""Segmentación por umbral con histograma, regiones y medidas de la selección."""

from PyQt6.QtCore import QPointF, QSignalBlocker, Qt
from PyQt6.QtGui import QColor, QPainter, QPen
from PyQt6.QtWidgets import (
    QDialog, QGridLayout, QHBoxLayout, QLabel, QPushButton, QStackedWidget, QVBoxLayout, QWidget,
)

from image_processing.adapters import jobs
from image_processing.adapters.images import to_qimage
from image_processing.app.histogram import HistogramView
from image_processing.app.region_canvas import RegionCanvas, linked_grid
from image_processing.app.region_growing import RegionGrowingDialog
from image_processing.app.signal_controls import choice, number
from image_processing.lab.fourier import center_region


class ThresholdHistogram(HistogramView):
    """Añade el umbral vigente y la varianza entre clases a los conteos."""

    def __init__(self):
        super().__init__()
        self.setFixedHeight(170)
        self._between = ()
        self._threshold = None

    def set_threshold(self, level, between):
        self._threshold = level
        self._between = between
        self.update()

    def paintEvent(self, event):
        super().paintEvent(event)
        if not self._series or self._threshold is None:
            return
        plot = self._plot()
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        step = plot.width() / 256
        peak = max(self._between, default=0)
        if peak:
            painter.setPen(QPen(QColor("#ffb057"), 1.5))
            points = [QPointF(plot.left() + (t + .5) * step,
                              plot.bottom() - value * (plot.height() - 1) / peak)
                      for t, value in enumerate(self._between)]
            painter.drawPolyline(points)
        painter.setPen(QPen(QColor("#65e3cc"), 2, Qt.PenStyle.DashLine))
        # El límite queda a la izquierda de T porque T pertenece a la clase alta.
        x = plot.left() + self._threshold * step
        painter.drawLine(QPointF(x, plot.top()), QPointF(x, plot.bottom()))


class SegmentationDialog(QDialog):
    def __init__(self, image, worker, source, parent, *, experimenting):
        super().__init__(parent)
        self.setWindowTitle("Visión I · Segmentación por umbral y regiones")
        self.resize(1160, 790)
        h, w = image.shape[:2]
        self.image = center_region(image, (min(w, 512), min(h, 512)))
        full = self.image.shape == image.shape
        self.can_chain = experimenting and full
        self.chosen = self.data = None
        self.worker = worker
        self.pixel = self.shown = self.study = None
        h, w = self.image.shape[:2]
        area = "Completa" if full else "Recorte central"
        self.origin = f"{source}   ·   {area}   ·   {w} × {h}"
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.addLayout(self._header())
        layout.addLayout(self._controls())
        self.summary = QLabel(objectName="note", wordWrap=True)
        layout.addWidget(self.summary)
        self.stack = QStackedWidget()
        self.stack.addWidget(self._panels())
        self.stack.addWidget(QWidget())
        layout.addWidget(self.stack, 1)
        layout.addLayout(self._footer())
        for box in (self.scene, self.channel, self.method, self.side, self.connectivity):
            box.currentIndexChanged.connect(self.calculate)
        for spin in (self.level, self.minimum, self.noise, self.slope):
            spin.valueChanged.connect(self.calculate)

    def _header(self):
        head = QHBoxLayout()
        head.addWidget(QLabel("Segmentación", objectName="brand"))
        self.scene = choice("Escena", (("image", "Imagen"), ("shapes", "Figuras conocidas")))
        head.addWidget(self.scene)
        self.info = QLabel(objectName="muted")
        head.addWidget(self.info)
        head.addStretch()
        self.seeds = QPushButton("Semillas 13B…")
        self.seeds.setAutoDefault(False)
        self.seeds.clicked.connect(self._open_seeds)
        head.addWidget(self.seeds)
        for text, action in (("−", "zoom_out"), ("+", "zoom_in"), ("Ajustar", "fit_image")):
            button = QPushButton(text)
            button.setAutoDefault(False)
            button.clicked.connect(lambda checked, name=action: getattr(self.frames[0], name)())
            head.addWidget(button)
        return head

    def _controls(self):
        row = QHBoxLayout()
        channels = [("gray", "Gris")]
        if self.image.ndim == 3:
            channels.extend((("r", "Rojo"), ("g", "Verde"), ("b", "Azul")))
        self.channel = choice("Canal", channels)
        self.noise = number("Ruido σ en niveles", 0, 50, 20)
        self.slope = number("Cambio de luz de izquierda a derecha", 0, 150, 0, 10)
        self.method = choice("Umbral", (("otsu", "Otsu"), ("manual", "Manual")))
        self.level = number("Umbral inclusivo T", 0, 255, 128)
        self.side = choice("Objeto", (("light", "Claro · v ≥ T"), ("dark", "Oscuro · v < T")))
        self.connectivity = choice("Vecinos", ((8, "8"), (4, "4")))
        self.minimum = number("Área mínima en píxeles", 1, 100000, 30, 10)
        self.sources = QStackedWidget()
        for fields in ((("Canal", self.channel),), (("Ruido σ", self.noise), ("Luz", self.slope))):
            page = QWidget()
            line = QHBoxLayout(page)
            line.setContentsMargins(0, 0, 0, 0)
            for label, widget in fields:
                line.addWidget(QLabel(label))
                line.addWidget(widget)
            line.addStretch()
            self.sources.addWidget(page)
        row.addWidget(self.sources)
        for label, widget in (("Umbral", self.method), ("T", self.level), ("Objeto", self.side),
                              ("Vecinos", self.connectivity), ("Área mínima", self.minimum)):
            row.addWidget(QLabel(label))
            row.addWidget(widget)
        row.addStretch()
        return row

    def _panels(self):
        page = QWidget()
        body = QHBoxLayout(page)
        body.setContentsMargins(0, 0, 0, 0)
        grid = QGridLayout()
        self.labels = [QLabel(objectName="heading") for _ in range(4)]
        self.frames = tuple(RegionCanvas() for _ in range(4))
        linked_grid(grid, self.labels, self.frames)
        for frame in self.frames:
            frame.pixelSelected.connect(self._select)
        body.addLayout(grid, 1)
        side = QWidget()
        side.setFixedWidth(320)
        column = QVBoxLayout(side)
        column.addWidget(QLabel("Histograma y umbral", objectName="heading"))
        self.histogram = ThresholdHistogram()
        column.addWidget(self.histogram)
        self.legend = QLabel(objectName="muted", wordWrap=True)
        column.addWidget(self.legend)
        self.classes = QLabel(wordWrap=True)
        column.addWidget(self.classes)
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
        self.promote = QPushButton("Usar máscara como entrada", objectName="primary")
        self.promote.clicked.connect(self._use)
        back = QPushButton("Volver")
        back.clicked.connect(self.reject)
        for button in (self.cancel, self.retry, self.promote, back):
            button.setAutoDefault(False)
            footer.addWidget(button)
        return footer

    @property
    def known(self):
        return self.scene.currentData() == "shapes"

    def clear(self, message):
        self.worker.discard()
        self.data = None
        self.stack.setCurrentIndex(1)
        self.summary.setText(message)
        self.promote.setEnabled(False)
        self.seeds.setEnabled(False)
        self.status.clear()
        self.retry.show()
        self.cancel.hide()

    def calculate(self):
        self.clear("Procesando la entrada…")
        self.sources.setCurrentIndex(int(self.known))
        self.info.setText("Escena sintética   ·   256 × 256" if self.known else self.origin)
        self.promote.setVisible(self.can_chain and not self.known)
        manual = self.method.currentData() == "manual"
        self.level.setEnabled(manual)
        self.retry.hide()
        self.cancel.show()
        self.worker.submit(jobs.segmentation, (
            self.image, self.channel.currentData(), self.scene.currentData(),
            self.noise.value(), self.slope.value(), self.level.value() if manual else None,
            self.side.currentData() == "dark", self.connectivity.currentData(),
            self.minimum.value(),
        ), self._receive)

    def _receive(self, data):
        self.data = data
        titles = ("Entrada", f"Máscara del umbral · T = {data.level}", "Regiones",
                  "Comparación con la máscara conocida" if self.known else "Objeto sobre fondo vacío")
        size = data.plane.shape[::-1]
        # Cambiar de escena cambia las dimensiones y exige volver a encuadrar.
        resized = size != self.shown
        try:
            for frame, label, title, array in zip(
                self.frames, self.labels, titles,
                (data.plane, data.threshold_mask, data.region_view, data.detail_view), strict=True,
            ):
                label.setText(title)
                frame.setAccessibleName(title)
                frame.set_image(to_qimage(array), reset=resized)
        except (ValueError, MemoryError):
            self.clear("No se pudo mostrar el resultado.")
            return
        self.shown = size
        # Al pasar a Manual se parte del último umbral calculado.
        with QSignalBlocker(self.level):
            self.level.setValue(data.level)
        self._summarize(data)
        self._describe_classes(data)
        self.stack.setCurrentIndex(0)
        self.cancel.hide()
        self.promote.setEnabled(self.can_chain and not self.known)
        self.seeds.setEnabled(True)
        if resized:
            self.pixel = size[0] // 2, size[1] // 2
        self._select(*self.pixel)

    def _summarize(self, data):
        kept = len(data.components.regions)
        covered = sum(region.area for region in data.components.regions)
        text = (f"T = {data.level}   ·   {data.found} regiones encontradas   ·   "
                f"{kept} con al menos {self.minimum.value()} px   ·   "
                f"Cobertura {100 * covered / data.plane.size:.1f} %")
        if data.score is not None:
            s = data.score
            text += (f"       |       IoU {s.iou:.4f}   ·   {s.common} comunes   ·   "
                     f"{s.extra} sobrantes   ·   {s.missing} faltantes")
            self.status.setText("Blanco · Acierto       Naranja · Sobra       Azul · Falta")
        else:
            self.status.setText("Los colores distinguen regiones y se repiten cada diez. "
                                "Las regiones menores que el área mínima se descartan.")
        self.summary.setText(text)

    def _describe_classes(self, data):
        self.histogram.set_counts((data.counts,), "gray")
        o = data.otsu
        self.histogram.set_threshold(data.level, o.between if o else ())
        if o is None:
            self.legend.setText("Línea verde · Umbral T")
            self.classes.setText("Hay un solo nivel de gris y no existen dos clases que separar.")
            return
        self.legend.setText("Línea verde · Umbral T\nCurva naranja · Varianza entre clases")
        if self.method.currentData() == "otsu":
            tie = f"\nEmpate de T = {o.first} a {o.last}. Se toma el centro." if o.last > o.first else ""
            self.classes.setText(
                f"v < T   ·   n {o.counts[0]}   ·   μ {o.means[0]:.1f}   ·   σ {o.deviations[0]:.1f}\n"
                f"v ≥ T   ·   n {o.counts[1]}   ·   μ {o.means[1]:.1f}   ·   σ {o.deviations[1]:.1f}\n"
                f"Separabilidad η = {o.separability:.3f}{tie}")
        else:
            ratio = o.between[data.level] / o.between[o.level]
            self.classes.setText(f"Otsu elegiría T = {o.level}.\n"
                                 f"Este umbral alcanza el {100 * ratio:.1f} % de su varianza entre clases.")

    def _select(self, x, y):
        if self.data is None:
            return
        self.pixel = x, y
        d = self.data
        label = int(d.components.labels[y, x])
        region = d.components.regions[label - 1] if label else None
        for frame in self.frames:
            frame.region = region
            frame.select_pixel(x, y)
            frame.update()
        value = int(d.plane[y, x])
        self.point.setText(f"Píxel   ({x}, {y})")
        relation = "≥" if value >= d.level else "<"
        text = f"Nivel {value} {relation} {d.level}\n"
        if region is not None:
            r = region
            width, height = r.right - r.left + 1, r.bottom - r.top + 1
            text += (f"Región {r.label} de {len(d.components.regions)}\n"
                     f"Área {r.area} px\n"
                     f"Caja x {r.left}–{r.right}, y {r.top}–{r.bottom}\n"
                     f"Ocupa el {100 * r.area / (width * height):.1f} % de {width} × {height}\n"
                     f"Centroide ({r.x:.2f}, {r.y:.2f})")
        elif d.threshold_mask[y, x]:
            text += "Descartado por el área mínima"
        else:
            text += "Fondo"
        self.readout.setText(text)

    def _use(self):
        if self.data is None or not self.promote.isEnabled():
            return
        self.chosen = self.data.mask
        self.accept()

    def _open_seeds(self):
        if self.known:
            source = f"Figuras conocidas   ·   Ruido σ {self.noise.value()}   ·   Luz {self.slope.value()}"
        else:
            source = f"{self.channel.currentText()}   ·   {self.origin.rpartition('   ·   ')[0]}"
        self.study = RegionGrowingDialog(self.data.plane, self.data.expected, source, self.worker,
                                         self.can_chain and not self.known, self)
        self.study.finished.connect(self._finish_seeds)
        self.study.open()
        self.study.calculate()

    def _finish_seeds(self):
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
