"""Comparación de dos presupuestos de DCT y prácticas del capítulo 6."""

from functools import partial
from math import isinf
from time import perf_counter

from PyQt6.QtWidgets import (
    QDialog, QGridLayout, QHBoxLayout, QLabel, QPushButton, QStackedWidget,
    QVBoxLayout, QWidget,
)

from image_processing.adapters import jobs
from image_processing.adapters.images import to_qimage
from image_processing.app.canvas import ImageCanvas
from image_processing.app.cosine_examples import Examples
from image_processing.app.signal_controls import choice, number


TOPICS = (
    ("compare", "Global y bloques de 8 × 8"),
    ("figure", "Global · Figura 6.17"),
    ("odd", "Extensión par · 6.1.2"),
    ("profile", "DCT I–IV de una fila"),
    ("noise", "Filtrado con ruido · 6.2.3"),
    ("passes", "Dos pasadas · 6.2.4"),
)


def _metrics(result):
    energy = "—" if result.energy is None else f"{100 * result.energy:.5f} %"
    psnr = "∞" if isinf(result.psnr) else f"{result.psnr:.2f}"
    return (f"RMSE {result.rmse:.4g}    ·    PSNR {psnr} dB\n"
            f"Máximo {result.maximum:.4g}    ·    Energía retenida {energy}")


class CosineDialog(QDialog):
    def __init__(self, plane, x, y, channel, parent):
        super().__init__(parent)
        self.setWindowTitle("Visión I · Transformada discreta del coseno")
        self.resize(1160, 790)
        self.plane, self.x, self.y = plane, x, y
        self.worker = parent.worker
        self.can_chain = parent.experimenting and plane.shape == parent.image.shape[:2]
        self.prepared = self.data = self.chosen = None
        self._shape = None
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 14, 16, 14)
        header = QHBoxLayout()
        header.addWidget(QLabel("Coseno 8D", objectName="brand"))
        self.topic = choice("Práctica", TOPICS)
        header.addWidget(self.topic)
        header.addStretch()
        h, w = plane.shape
        header.addWidget(QLabel(f"{channel}   ·   {w} × {h} px", objectName="muted"))
        back = QPushButton("Volver a Fourier")
        back.clicked.connect(self.reject)
        header.addWidget(back)
        layout.addLayout(header)
        self.stack = QStackedWidget()
        self.stack.addWidget(self._comparison())
        self.examples = Examples(plane, x, y)
        self.stack.addWidget(self.examples)
        layout.addWidget(self.stack, 1)
        self.topic.currentIndexChanged.connect(self._change)
        self._change()

    def _comparison(self):
        page = QWidget()
        body = QVBoxLayout(page)
        body.setContentsMargins(0, 0, 0, 0)
        bar = QHBoxLayout()
        bar.addWidget(QLabel("Retener"))
        self.percent = number("Porcentaje solicitado", 1, 100, 10)
        self.percent.setSuffix(" %")
        self.percent.valueChanged.connect(self._change)
        bar.addWidget(self.percent)
        for value in (10, 25, 80, 100):
            preset = QPushButton(f"{value} %")
            preset.clicked.connect(partial(self.percent.setValue, value))
            bar.addWidget(preset)
        bar.addStretch()
        self.mode = choice("Vista", (("image", "Reconstrucción"), ("mask", "Máscara"),
                                     ("error", "Error absoluto ×4")))
        self.mode.currentIndexChanged.connect(self._paint)
        bar.addWidget(self.mode)
        self.images = ImageCanvas(), ImageCanvas()
        for label, action in (("−", "zoom_out"), ("+", "zoom_in"), ("Ajustar", "fit_image")):
            control = QPushButton(label)
            control.clicked.connect(getattr(self.images[0], action))
            bar.addWidget(control)
        body.addLayout(bar)
        self.summary = QLabel(objectName="note", wordWrap=True)
        body.addWidget(self.summary)
        self.maps = QStackedWidget()
        maps = QWidget()
        grid = QGridLayout(maps)
        grid.setContentsMargins(0, 0, 0, 0)
        grid.setHorizontalSpacing(16)
        self.titles = QLabel(objectName="heading"), QLabel(objectName="heading")
        self.metrics = QLabel(), QLabel()
        for i, view in enumerate(self.images):
            view.viewportChanged.connect(self.images[1-i].sync_viewport)
            view.pixelSelected.connect(self._select)
            grid.addWidget(self.titles[i], 0, i)
            grid.addWidget(view, 1, i)
            grid.addWidget(self.metrics[i], 2, i)
            grid.setColumnStretch(i, 1)
        grid.setRowStretch(1, 1)
        self.maps.addWidget(maps)
        self.maps.addWidget(QWidget())
        body.addWidget(self.maps, 1)
        self.readout = QLabel(objectName="note", wordWrap=True)
        body.addWidget(self.readout)
        bottom = QHBoxLayout()
        self.status = QLabel(objectName="muted", wordWrap=True)
        bottom.addWidget(self.status, 1)
        self.cancel = QPushButton("Cancelar")
        self.cancel.clicked.connect(lambda: self.clear("Cálculo cancelado."))
        self.retry = QPushButton("Reintentar")
        self.retry.clicked.connect(self._change)
        self.promote = QPushButton("Usar global"), QPushButton("Usar bloques")
        for i, button in enumerate(self.promote):
            button.clicked.connect(partial(self._use, i))
            button.setVisible(self.can_chain)
            bottom.addWidget(button)
        bottom.addWidget(self.cancel)
        bottom.addWidget(self.retry)
        body.addLayout(bottom)
        return page

    def clear(self, message):
        self.worker.discard()
        self.data = None
        self.maps.setCurrentIndex(1)
        self.readout.clear()
        self.summary.setText(message)
        self.status.clear()
        self.cancel.hide()
        self.retry.show()
        for button in self.promote:
            button.setEnabled(False)

    def _change(self):
        self.clear("Calculando las dos DCT…" if self.prepared is None else "Reconstruyendo…")
        key = self.topic.currentData()
        if key not in ("compare", "figure"):
            self.stack.setCurrentIndex(1)
            self.examples.show_topic(key)
            return
        self.stack.setCurrentIndex(0)
        self.promote[1].setVisible(self.can_chain and key == "compare")
        self.cancel.show()
        self.retry.hide()
        self.started = perf_counter()
        if self.prepared is None:
            self.worker.submit(jobs.cosine_prepare, (self.plane,), self._render)
        else:
            self._render(self.prepared)

    def _render(self, prepared):
        self.prepared = prepared
        args = prepared, self.percent.value(), self.topic.currentData() == "figure"
        self.worker.submit(jobs.cosine_render, args, self._receive)

    def _receive(self, views):
        self.data = views
        self.cancel.hide()
        count = views[0].result.count
        h, w = views[0].result.mask.shape
        total = w * h
        detail = ("Figura 6.17 · redondeo global" if len(views) == 1 else
                  f"{count * 64 // total} de 64 por bloque · mismo total en ambos métodos")
        self.summary.setText(f"{count} / {total} coeficientes   ·   {count/total:.4%} efectivo"
                             f"   ·   Soporte {w} × {h}   ·   {detail}")
        self.status.setText(f"{perf_counter() - self.started:.2f} s   ·   "
                            "Métricas antes de redondear. La retención mide posiciones, no bytes.")
        self.maps.setCurrentIndex(0)
        self._paint()

    def _paint(self):
        if self.data is None:
            return
        mode = self.mode.currentData()
        single = len(self.data) == 1
        panels = (None, self.data[0]) if single else self.data
        shape = self.data[0].result.mask.shape if mode == "mask" else self.plane.shape
        for i, panel in enumerate(panels):
            if panel is None:
                array = self.plane
                title = "Entrada"
                text = "Plano seleccionado en Fourier"
            else:
                array = {"image": panel.image, "mask": panel.result.mask, "error": panel.error}[mode]
                title = "DCT global" if single or i == 0 else "DCT por bloques · 8 × 8"
                text = _metrics(panel.result)
            self.titles[i].setText(title)
            self.metrics[i].setText(text)
            try:
                self.images[i].set_image(to_qimage(array), reset=shape != self._shape)
            except (ValueError, MemoryError):
                self.clear("No se pudo mostrar la imagen. Prueba una región menor.")
                return
        self._shape = shape
        for i, button in enumerate(self.promote):
            button.setEnabled(self.can_chain and mode == "image" and i < len(self.data))
        self._select(self.x, self.y)

    def _select(self, x, y):
        if self.data is None:
            return
        h, w = self._shape
        self.x, self.y = x, y = min(x, w-1), min(y, h-1)
        for image in self.images:
            image.select_pixel(x, y)
        if self.mode.currentData() == "mask":
            parts = ["Blanco = retenido"]
            for view, coeff, name in zip(self.data, self.prepared[1:],
                                         (f"Global [{y}, {x}]", f"Bloque [{y%8}, {x%8}]")):
                state = "sí" if view.result.mask[y, x] else "no"
                parts.append(f"{name} = {coeff[y, x]:+.6g} ({state})")
        else:
            source = int(self.plane[y, x])
            parts = [f"({x}, {y})   ·   Entrada {source}"]
            for name, view in zip(("Global", "Bloques"), self.data):
                value = float(view.result.restored[y, x])
                parts.append(f"{name} {value:.4f}   |Δ| {abs(value-source):.4g}")
        self.readout.setText("      ·      ".join(parts))

    def _use(self, index):
        if self.data and self.promote[index].isEnabled():
            self.chosen = self.data[index].image
            self.accept()
