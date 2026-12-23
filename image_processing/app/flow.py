"""Laboratorio de Lucas–Kanade sobre un par de fotogramas."""

from math import hypot
from pathlib import Path

from PyQt6.QtCore import QSignalBlocker, Qt, QTimer
from PyQt6.QtGui import QImage
from PyQt6.QtWidgets import (
    QComboBox, QDialog, QDoubleSpinBox, QFileDialog, QGridLayout, QHBoxLayout,
    QLabel, QProgressBar, QPushButton, QSlider, QSpinBox, QVBoxLayout, QWidget,
)

from image_processing.adapters import jobs
from image_processing.adapters.images import IMAGE_FILTER, to_qimage
from image_processing.adapters.sequence import MAX_FRAMES, ordered
from image_processing.app.canvas import canvas_pair
from image_processing.app.flow_canvas import FlowCanvas
from image_processing.app.flow_detail import FlowDetail
from image_processing.lab.flow import Options
from image_processing.lab.pairs import region
from image_processing.operations.matrix import affine


REASONS = {"texture": "Textura insuficiente", "border": "Ventana fuera del cuadro",
           "unsteady": "Ajuste inestable"}


class FlowDialog(QDialog):
    def __init__(self, image, worker, source, parent, *, experimenting):
        first = region(image)
        super().__init__(parent)
        self.setWindowTitle("Visión I · Flujo óptico")
        self.resize(1230, 790)
        self.worker = worker
        self.image = first
        self.original_size = image.shape[:2]
        h, w = first.shape[:2]
        full = (h, w) == self.original_size
        self.full = full
        self.can_chain = experimenting and full
        self.x, self.y = w // 2, h // 2
        self.paths = self.pairs = self.results = ()
        self.index = 0
        self.selected = self.chosen = None
        self.source = source
        self.player = QTimer(self)
        self.player.setInterval(450)
        self.player.timeout.connect(self._advance)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(10)
        top = QHBoxLayout()
        top.addWidget(QLabel("Flujo óptico", objectName="brand"))
        self.heading = QLabel(objectName="muted")
        self.heading.setTextFormat(Qt.TextFormat.PlainText)
        top.addWidget(self.heading)
        top.addStretch()
        open_file = QPushButton("Abrir fotogramas…")
        open_file.setToolTip("Varios archivos forman la secuencia. Uno solo se compara con la imagen actual.")
        open_file.clicked.connect(self._open)
        top.addWidget(open_file)
        self.truth = QPushButton("Campo conocido", checkable=True)
        self.background = QPushButton("Imagen", checkable=True, checked=True)
        self.rejected = QPushButton("Descartes", checkable=True)
        for button in (self.truth, self.background, self.rejected):
            button.clicked.connect(self._draw)
            top.addWidget(button)
        fit = QPushButton("Ajustar")
        fit.clicked.connect(self._fit)
        top.addWidget(fit)
        layout.addLayout(top)
        layout.addLayout(self._toolbar())

        body = QHBoxLayout()
        body.setSpacing(12)
        layout.addLayout(body, 1)
        field = QVBoxLayout()
        self.field_title = QLabel("Campo estimado", objectName="heading")
        field.addWidget(self.field_title)
        self.canvas = FlowCanvas()
        self.canvas.setAccessibleName("Campo vectorial")
        self.canvas.pixelSelected.connect(self._select)
        field.addWidget(self.canvas, 1)
        field.addWidget(self._navigation())
        body.addLayout(field, 2)
        grid = QGridLayout()
        grid.setSpacing(8)
        self.first, self.second = canvas_pair(
            grid, 0, "Primer fotograma", "Segundo fotograma", self._select
        )
        body.addLayout(grid, 1)
        body.addWidget(self._inspector())

        row = QHBoxLayout()
        self.progress = QProgressBar()
        self.progress.setRange(0, 0)
        self.progress.setMaximumWidth(90)
        row.addWidget(self.progress)
        self.status = QLabel(objectName="muted")
        self.status.setTextFormat(Qt.TextFormat.PlainText)
        self.status.setWordWrap(True)
        row.addWidget(self.status, 1)
        self.promote = QPushButton("Usar segundo en gris como entrada")
        self.promote.setVisible(self.can_chain)
        self.promote.setAutoDefault(False)
        self.promote.clicked.connect(self._promote)
        row.addWidget(self.promote)
        back = QPushButton("Volver")
        back.clicked.connect(self.reject)
        row.addWidget(back)
        layout.addLayout(row)
        self.clear("Pulsa Estimar para calcular el campo.")

    def _toolbar(self):
        row = QHBoxLayout()
        self.simulation = QWidget()
        sim = QHBoxLayout(self.simulation)
        sim.setContentsMargins(0, 0, 0, 0)
        self.tx, self.ty, self.angle = QDoubleSpinBox(), QDoubleSpinBox(), QDoubleSpinBox()
        for label, field, initial, limit in (("Δx", self.tx, 3, 32), ("Δy", self.ty, -2, 32),
                                              ("Giro", self.angle, 1, 10)):
            sim.addWidget(QLabel(label))
            field.setAccessibleName(label)
            field.setRange(-limit, limit)
            field.setSingleStep(0.25)
            field.setSuffix("°" if field is self.angle else " px")
            field.setValue(initial)
            field.setMinimumWidth(100)
            field.valueChanged.connect(self._new_pair)
            sim.addWidget(field)
        self.count = QSpinBox()
        self.count.setAccessibleName("Fotogramas")
        self.count.setRange(2, 12)
        self.count.setToolTip("El movimiento se repite entre cada fotograma y el siguiente")
        self.count.valueChanged.connect(self._new_pair)
        sim.addWidget(QLabel("Fotogramas"))
        sim.addWidget(self.count)
        row.addWidget(self.simulation)
        self.filename = QLabel(objectName="muted")
        self.filename.setTextFormat(Qt.TextFormat.PlainText)
        self.filename.hide()
        row.addWidget(self.filename)
        self.reset = QPushButton("Simular")
        self.reset.clicked.connect(lambda: self.set_files(()))
        self.reset.hide()
        row.addWidget(self.reset)
        row.addStretch()
        row.addWidget(QLabel("Longitud de flechas"))
        self.scale = QDoubleSpinBox()
        self.scale.setAccessibleName("Longitud de flechas")
        self.scale.setDecimals(1)
        self.scale.setRange(0.5, 10)
        self.scale.setSingleStep(0.5)
        self.scale.setValue(2)
        self.scale.setSuffix("×")
        self.scale.setMinimumWidth(85)
        self.scale.valueChanged.connect(self._draw)
        row.addWidget(self.scale)
        return row

    def _navigation(self):
        self.navigation = QWidget()
        row = QHBoxLayout(self.navigation)
        row.setContentsMargins(0, 0, 0, 0)
        self.previous, self.next = QPushButton("‹"), QPushButton("›")
        for control, name, step in ((self.previous, "Par anterior", -1), (self.next, "Par siguiente", 1)):
            control.setAccessibleName(name)
            control.setToolTip(name)
            control.setAutoDefault(False)
            control.clicked.connect(lambda _, step=step: self._go(self.index + step))
        self.slider = QSlider(Qt.Orientation.Horizontal)
        self.slider.setAccessibleName("Par de fotogramas")
        self.slider.valueChanged.connect(self._go)
        self.play = QPushButton("Reproducir", checkable=True)
        self.play.setAutoDefault(False)
        self.play.toggled.connect(self._play)
        self.position = QLabel(objectName="muted")
        row.addWidget(self.previous)
        row.addWidget(self.slider, 1)
        row.addWidget(self.next)
        row.addWidget(self.position)
        row.addWidget(self.play)
        return self.navigation

    @property
    def pair(self):
        return self.pairs[self.index] if self.pairs else None

    @property
    def data(self):
        return self.results[self.index] if self.results else None

    def _inspector(self):
        panel = QWidget()
        panel.setFixedWidth(268)
        box = QVBoxLayout(panel)
        box.setContentsMargins(4, 0, 0, 0)
        box.setSpacing(6)
        box.addWidget(QLabel("Lucas–Kanade", objectName="heading"))
        settings = QGridLayout()
        self.size = QComboBox()
        for n in range(5, 22, 2):
            self.size.addItem(f"{n} × {n}", n)
        self.size.setCurrentIndex(self.size.findData(11))
        self.size.setAccessibleName("Ventana")
        self.size.currentIndexChanged.connect(self._new_fit)
        settings.addWidget(QLabel("Ventana"), 0, 0)
        settings.addWidget(self.size, 0, 1)
        self.step, self.levels, self.iterations = QSpinBox(), QSpinBox(), QSpinBox()
        for i, (label, field, low, high, default) in enumerate((
            ("Paso de rejilla", self.step, 8, 64, 16), ("Niveles", self.levels, 1, 4, 3),
            ("Iteraciones", self.iterations, 1, 30, 12),
        ), start=1):
            field.setAccessibleName(label)
            field.setRange(low, high)
            field.setValue(default)
            field.valueChanged.connect(self._new_fit)
            settings.addWidget(QLabel(label), i, 0)
            settings.addWidget(field, i, 1)
        self.step.setSuffix(" px")
        self.iterations.setToolTip("Máximo por nivel y centro de la rejilla")
        box.addLayout(settings)
        buttons = QHBoxLayout()
        self.run = QPushButton("Estimar", objectName="primary")
        self.run.setDefault(True)
        self.run.clicked.connect(self.calculate)
        buttons.addWidget(self.run, 1)
        self.cancel = QPushButton("Cancelar")
        self.cancel.clicked.connect(self._stop)
        buttons.addWidget(self.cancel)
        box.addLayout(buttons)
        self.metrics = QLabel(objectName="note")
        self.sample = QLabel(objectName="note")
        for label, field in (("Campo estimado", self.metrics), ("Vector seleccionado", self.sample)):
            box.addWidget(QLabel(label, objectName="heading"))
            field.setWordWrap(True)
            box.addWidget(field)
        self.detail = QPushButton("Ver sistema e iteraciones…")
        self.detail.clicked.connect(self._detail)
        box.addWidget(self.detail)
        box.addStretch()
        return panel

    def _open(self):
        paths, _ = QFileDialog.getOpenFileNames(self, "Fotogramas de la secuencia", "", IMAGE_FILTER)
        if paths:
            self.set_files(paths)

    def set_files(self, paths):
        """Un archivo completa la imagen actual. Dos o más forman la secuencia."""
        paths = ordered(paths)
        if len(paths) > MAX_FRAMES:
            self.status.setText(f"Elige hasta {MAX_FRAMES} fotogramas.")
            return
        self.paths = paths
        self.simulation.setVisible(not paths)
        self.filename.setVisible(bool(paths))
        self.reset.setVisible(bool(paths))
        self.truth.setVisible(not paths)
        self._new_pair()
        self.calculate()

    def _new_pair(self):
        self.pairs = ()
        for view in (self.first, self.second, self.canvas):
            view.set_image(QImage())
        self._new_fit()

    def _new_fit(self):
        self.clear("Pulsa Estimar para aplicar los cambios.")

    def _busy(self, busy):
        self.progress.setVisible(busy)
        self.cancel.setEnabled(busy)
        self.run.setEnabled(not busy)
        self._controls()

    def _controls(self):
        data = self.data
        self.truth.setEnabled(data is not None and data.expected is not None)
        # Solo un par completo de la imagen activa puede pasar a la cadena.
        single = len(self.paths) == 1 or not self.paths and self.count.value() == 2
        self.promote.setVisible(self.can_chain and single)
        self.promote.setEnabled(self.can_chain and single and data is not None and data.valid > 0)
        self.navigation.setVisible(len(self.pairs) > 1)
        self.previous.setEnabled(self.index > 0)
        self.next.setEnabled(self.index + 1 < len(self.pairs))
        self.play.setEnabled(sum(result is not None for result in self.results) > 1)

    def clear(self, message):
        self.worker.discard()
        self.play.setChecked(False)
        self.results = ()
        self.index = 0
        self.selected = None
        self.truth.setChecked(False)
        self.status.setText(message)
        self._present()
        self._busy(False)

    def _stop(self):
        """Al cancelar una secuencia conserva los pares terminados."""
        done = sum(result is not None for result in self.results)
        if not done:
            self.clear("Cálculo cancelado. La entrada sigue intacta.")
            return
        self.worker.discard()
        self.status.setText(f"Cálculo detenido. Hay {done} de {len(self.pairs)} pares estimados.")
        self._busy(False)

    def calculate(self):
        self.clear("Preparando los fotogramas…")
        self._busy(True)
        if self.pairs:
            self._estimate()
            return
        h, w = self.image.shape[:2]
        motion = None if self.paths else affine(
            w, h, tx=self.tx.value(), ty=self.ty.value(), angle=self.angle.value(),
        )
        args = self.image, self.original_size, motion, self.count.value(), self.paths
        self.worker.submit(jobs.flow_frames, args, self._prepared)

    def _prepared(self, pairs):
        self.pairs = pairs
        h, w = pairs[0].reference.shape
        if not (self.x < w and self.y < h):
            self.x, self.y = w // 2, h // 2
        with QSignalBlocker(self.slider):
            self.slider.setRange(0, len(pairs) - 1)
        self._estimate()

    def _estimate(self):
        self.results = [None] * len(self.pairs)
        self._present()
        self._controls()
        self._next_pair(0)

    def _next_pair(self, i):
        text = "Estimando desplazamientos locales de grueso a fino…"
        if len(self.pairs) > 1:
            text = f"Estimando el par {i + 1} de {len(self.pairs)}. Puedes recorrer los terminados."
        self.status.setText(text)
        options = Options(self.size.currentData(), self.step.value(),
                          self.levels.value(), self.iterations.value())
        self.worker.submit(jobs.optical_flow, (self.pairs[i], options),
                           lambda result: self._receive(i, result))

    def _receive(self, i, result):
        self.results[i] = result
        if i == self.index:
            self._present()
        if i + 1 < len(self.pairs):
            self._controls()
            self._next_pair(i + 1)
            return
        self._busy(False)
        hint = "Amarillo · selección    Coral · descartes    La escala de las flechas solo cambia la vista."
        if not any(field.valid for field in self.results):
            hint = "Sin vectores fiables. Revisa la textura, el movimiento y los niveles."
        self.status.setText(hint)

    def _go(self, i):
        self.play.setChecked(False)
        self._show_pair(i)

    def _show_pair(self, i):
        if 0 <= i < len(self.pairs):
            self.index = i
            self._present()
            self._controls()

    def _play(self, active):
        self.play.setText("Pausar" if active else "Reproducir")
        if active:
            self.player.start()
        else:
            self.player.stop()

    def _advance(self):
        ready = [i for i, result in enumerate(self.results) if result is not None]
        if ready:
            self._show_pair(next((i for i in ready if i > self.index), ready[0]))

    def _describe(self):
        many = len(self.paths) > 1
        plane = self.pairs[0].reference if self.pairs else self.image
        h, w = plane.shape[:2]
        area = "Completa" if self.full else "Centro"
        source = f"Secuencia · {len(self.paths)} fotogramas" if many else f"{self.source}   ·   {area}"
        separator = "   ·   " if many else " "
        self.heading.setText(f"{source}{separator}{w} × {h}   ·   Gris")
        name = ""
        if many:
            name = f"{Path(self.paths[self.index]).name}  →  {Path(self.paths[self.index + 1]).name}"
        elif self.paths:
            name = f"Segundo    ·    {Path(self.paths[0]).name}"
        self.filename.setText(self.filename.fontMetrics().elidedText(
            name, Qt.TextElideMode.ElideMiddle, 420))
        self.position.setText(f"Par {self.index + 1} de {len(self.pairs)}")
        with QSignalBlocker(self.slider):
            self.slider.setValue(self.index)

    def _present(self):
        """Muestra el par actual sin perder el encuadre ni el centro elegido."""
        self._describe()
        if self.pair is not None:
            try:
                frame = to_qimage(self.pair.reference)
                self.canvas.set_image(frame, reset=False)
                self.first.set_image(frame, reset=False)
                self.second.set_image(to_qimage(self.pair.moving), reset=False)
            except (MemoryError, ValueError):
                self.status.setText("No se pudieron presentar los fotogramas.")
        self._draw()
        data = self.data
        self.selected = None
        if data is None:
            self.detail.setEnabled(False)
            self.metrics.setText("—")
            self.sample.setText("—")
            for view in (self.first, self.second, self.canvas):
                view.mark_source(None)
            return
        total = len(data.vectors)
        info = f"Válidos    {data.valid} / {total}   ·   {100*data.valid/total:.1f} %"
        if data.mean_speed is not None:
            info += f"\nMagnitud media    {data.mean_speed:.4g} px"
        if data.mean_error is not None:
            info += f"\nEPE    {data.mean_error:.4g} px  ·  {data.evaluated} puntos"
        self.metrics.setText(info)
        self._mark(min(range(total), key=lambda i: hypot(
            data.vectors[i].x - self.x, data.vectors[i].y - self.y)))

    def _fit(self):
        self.canvas.fit_image()
        self.first.fit_image()

    def _draw(self):
        known = self.truth.isChecked()
        self.field_title.setText("Campo conocido · simulación" if known else "Campo estimado")
        vectors = ()
        if self.data is not None:
            vectors = self.data.expected if known else self.data.vectors
        self.canvas.set_field(vectors, scale=self.scale.value(),
                              background=self.background.isChecked(), rejected=self.rejected.isChecked())

    def _select(self, x, y):
        if self.data is None:
            return
        vectors = self.data.vectors
        target = self.sender() is self.second
        if target and not self.data.valid:
            self.second.mark_source(None)
            return

        def cost(i):
            p = vectors[i]
            if target:
                return hypot(p.x + p.u - x, p.y + p.v - y) if p.status == "ok" else float("inf")
            return hypot(p.x - x, p.y - y)

        index = min(range(len(vectors)), key=cost)
        self._mark(index)
        self.canvas.select_pixel(self.x, self.y)
        self.first.select_pixel(self.x, self.y)

    def _mark(self, index):
        p = self.data.vectors[index]
        self.selected = p
        self.x, self.y = p.x, p.y
        self.canvas.mark_source((p.x, p.y))
        self.first.mark_source((p.x, p.y))
        self.first.set_window_size(self.size.currentData())
        self.second.set_window_size(self.size.currentData())
        ok = p.status == "ok"
        self.second.mark_source((p.x + p.u, p.y + p.v) if ok else None)
        text = f"(x, y) = ({p.x}, {p.y})"
        if ok:
            text += f"\nEstimado    ({p.u:+.3f}, {p.v:+.3f}) px\nRMSE    {p.rmse:.4g}"
        else:
            text += "\n" + REASONS[p.status]
        text += f"\nλ mín. / N    {p.eigen:.4g}"
        if self.data.expected is not None:
            q = self.data.expected[index]
            if q.status == "ok":
                text += f"\nSimulado    ({q.u:+.3f}, {q.v:+.3f}) px"
                if ok:
                    text += f"\nError    {hypot(p.u-q.u, p.v-q.v):.4g} px"
            else:
                text += "\nDestino fuera del cuadro"
        self.sample.setText(text)
        self.detail.setEnabled(bool(p.history))

    def _detail(self):
        dialog = FlowDetail(self.selected, self.size.currentData(), self)
        dialog.exec()
        dialog.deleteLater()

    def _promote(self):
        if self.can_chain and self.data is not None and self.data.valid > 0:
            self.chosen = self.pair.moving
            self.accept()
