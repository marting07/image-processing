"""Semillas elegidas con el ratón y regiones que crecen por semejanza."""

from PyQt6.QtCore import QPointF, Qt
from PyQt6.QtGui import QColor, QPainter, QPen
from PyQt6.QtWidgets import (
    QDialog, QGridLayout, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget,
)

from image_processing.adapters import jobs
from image_processing.adapters.images import to_qimage
from image_processing.app.region_canvas import RegionCanvas, linked_grid
from image_processing.app.signal_controls import choice, number
from image_processing.lab.region_growing import MAX_SEEDS, SHAPE_SEEDS
from image_processing.lab.segmentation import PALETTE
from image_processing.operations.median import WINDOW_SIZES


class SeedCanvas(RegionCanvas):
    """Numera las semillas con el color de su región."""

    seeds = ()

    def paintEvent(self, event):
        super().paintEvent(event)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        font = painter.font()
        font.setPixelSize(11)
        font.setBold(True)
        painter.setFont(font)
        for i, (x, y) in enumerate(self.seeds):
            center = self._origin() + QPointF(x + .5, y + .5) * self.zoom_factor
            painter.setPen(QPen(QColor("#111922"), 2))
            painter.setBrush(QColor(*PALETTE[i]))
            painter.drawEllipse(center, 9.0, 9.0)
            painter.drawText(int(center.x()) - 9, int(center.y()) - 9, 19, 19,
                             Qt.AlignmentFlag.AlignCenter, str(i + 1))


class RegionGrowingDialog(QDialog):
    def __init__(self, plane, expected, source, worker, can_chain, parent):
        super().__init__(parent)
        self.setWindowTitle("Visión I · Crecimiento de regiones")
        self.resize(1160, 790)
        self.plane, self.expected = plane, expected
        self.worker = worker
        self.can_chain = can_chain
        self.chosen = self.data = None
        # La mediana solo depende del plano y de la ventana.
        self.smoothed = {}
        h, w = plane.shape
        self.pixel = w // 2, h // 2
        self.initial = [self.pixel] if expected is None else list(SHAPE_SEEDS)
        self.seeds = list(self.initial)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 14, 16, 14)
        head = QHBoxLayout()
        head.addWidget(QLabel("Semillas 13B", objectName="brand"))
        head.addWidget(QLabel(f"{source}   ·   {w} × {h}", objectName="muted"))
        head.addStretch()
        layout.addLayout(head)
        layout.addLayout(self._controls())
        self.summary = QLabel(objectName="note", wordWrap=True)
        layout.addWidget(self.summary)
        body = QHBoxLayout()
        self.frames = tuple(SeedCanvas() for _ in range(4))
        self.labels = [QLabel(text, objectName="heading") for text in (
            "Entrada · Pulsa para añadir una semilla", "Regiones", "Orden de crecimiento",
            "Objeto sobre fondo vacío" if expected is None else "Comparación con la máscara conocida")]
        grid = QGridLayout()
        linked_grid(grid, self.labels, self.frames)
        self.frames[0].pixelSelected.connect(self.add_seed)
        for frame in self.frames[1:]:
            frame.pixelSelected.connect(self._select)
        body.addLayout(grid, 1)
        body.addWidget(self._side())
        layout.addLayout(body, 1)
        layout.addLayout(self._footer())
        for text, action in (("−", "zoom_out"), ("+", "zoom_in"), ("Ajustar", "fit_image")):
            button = QPushButton(text)
            button.setAutoDefault(False)
            button.clicked.connect(lambda checked, name=action: getattr(self.frames[0], name)())
            head.addWidget(button)
        for box in (self.criterion, self.connectivity, self.median):
            box.currentIndexChanged.connect(self.calculate)
        self.tolerance.valueChanged.connect(self.calculate)

    def _controls(self):
        row = QHBoxLayout()
        self.criterion = choice("Comparar con", (
            ("mean", "Media de la región"), ("seed", "Nivel de la semilla"),
            ("neighbor", "Píxel vecino")))
        self.tolerance = number("Tolerancia en niveles", 0, 255, 30)
        self.connectivity = choice("Vecinos", ((8, "8"), (4, "4")))
        self.median = choice("Mediana previa", [
            (n, "Ninguna" if n == 1 else f"{n} × {n}") for n in WINDOW_SIZES])
        for label, widget in (("Comparar con", self.criterion), ("Tolerancia τ", self.tolerance),
                              ("Vecinos", self.connectivity), ("Mediana previa", self.median)):
            row.addWidget(QLabel(label))
            row.addWidget(widget)
        row.addStretch()
        self.undo = QPushButton("Quitar última")
        self.undo.clicked.connect(lambda: self._set_seeds(self.seeds[:-1]))
        self.empty = QPushButton("Vaciar")
        self.empty.clicked.connect(lambda: self._set_seeds([]))
        self.restore = QPushButton("Semillas iniciales")
        self.restore.clicked.connect(lambda: self._set_seeds(list(self.initial)))
        for button in (self.undo, self.empty, self.restore):
            button.setAutoDefault(False)
            row.addWidget(button)
        return row

    def _side(self):
        side = QWidget()
        side.setFixedWidth(270)
        column = QVBoxLayout(side)
        self.point = QLabel(objectName="heading")
        column.addWidget(self.point)
        self.readout = QLabel(objectName="note", wordWrap=True)
        column.addWidget(self.readout)
        column.addWidget(QLabel("Semillas", objectName="heading"))
        self.listing = QLabel(wordWrap=True)
        column.addWidget(self.listing)
        column.addStretch()
        return side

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
        self.back = QPushButton("Volver")
        self.back.clicked.connect(self.reject)
        for button in (self.cancel, self.retry, self.promote, self.back):
            button.setAutoDefault(False)
            footer.addWidget(button)
        return footer

    def add_seed(self, x, y):
        self.pixel = x, y
        if (x, y) in self.seeds:
            self._select(x, y)
        elif len(self.seeds) >= MAX_SEEDS:
            self._select(x, y)
            self.status.setText(f"Se admiten hasta {MAX_SEEDS} semillas. Quita una para añadir otra.")
        else:
            self._set_seeds([*self.seeds, (x, y)])

    def _set_seeds(self, seeds):
        self.seeds = seeds
        self.calculate()

    def _invalidate(self, message):
        """Las vistas anteriores se retiran, pero la entrada admite más semillas."""
        self.worker.discard()
        self.data = None
        self.summary.setText(message)
        self.status.clear()
        self.promote.hide()
        self.undo.setEnabled(bool(self.seeds))
        self.empty.setEnabled(bool(self.seeds))
        self.readout.clear()
        self.point.clear()
        self.listing.clear()
        for frame in self.frames:
            frame.region = None
            frame.seeds = tuple(self.seeds)
            frame.update()

    def clear(self, message):
        self._invalidate(message)
        self.frames[0].set_image(to_qimage(self.plane), reset=False)
        for frame in self.frames[1:]:
            frame.hide()
        self.cancel.hide()
        self.retry.show()

    def calculate(self):
        self._invalidate("Haciendo crecer las regiones…")
        self.retry.hide()
        self.cancel.show()
        size = self.median.currentData()
        self.worker.submit(jobs.region_growing, (
            self.plane, self.expected, self.smoothed.get(size), size, tuple(self.seeds),
            self.criterion.currentData(), self.tolerance.value(), self.connectivity.currentData(),
        ), lambda data: self._receive(size, data))

    def _receive(self, size, data):
        self.smoothed[size] = data.working
        try:
            for frame, array in zip(self.frames, (data.working, data.region_view, data.step_view,
                                                  data.detail_view), strict=True):
                frame.set_image(to_qimage(array), reset=False)
                frame.show()
        except (ValueError, MemoryError):
            self.clear("No se pudo mostrar el resultado.")
            return
        self.data = data
        self.cancel.hide()
        regions = data.growth.regions
        covered = sum(r.area for r in regions)
        if regions:
            text = (f"{len(regions)} {'semilla' if len(regions) == 1 else 'semillas'}   ·   "
                    f"Cobertura {100 * covered / self.plane.size:.1f} %   ·   {data.last_step} pasos")
        else:
            text = "Pulsa la entrada para colocar una semilla."
        if data.score is not None:
            s = data.score
            text += (f"       |       IoU {s.iou:.4f}   ·   {s.common} comunes   ·   "
                     f"{s.extra} sobrantes   ·   {s.missing} faltantes")
            self.status.setText("Blanco · Acierto       Naranja · Sobra       Azul · Falta")
        else:
            self.status.setText("Orden de crecimiento · Blanco en la semilla y más oscuro al alejarse.")
        self.summary.setText(text)
        self.listing.setText("\n".join(
            f"{r.label}   ·   ({r.seed[0]}, {r.seed[1]})   ·   {r.area} px   ·   μ {r.mean:.1f}"
            for r in regions) or "Ninguna")
        self.promote.setVisible(self.can_chain and bool(regions))
        self._select(*self.pixel)

    def _select(self, x, y):
        self.pixel = x, y
        if self.data is None:
            return
        d = self.data
        label = int(d.growth.labels[y, x])
        region = d.growth.regions[label - 1] if label else None
        for frame in self.frames:
            frame.region = region
            frame.select_pixel(x, y)
            frame.update()
        self.point.setText(f"Píxel   ({x}, {y})")
        value = int(d.working[y, x])
        if region is None:
            self.readout.setText(f"Nivel {value}\nSin región")
            return
        seed = int(d.working[region.seed[1], region.seed[0]])
        self.readout.setText(
            f"Nivel {value}\nRegión {label}, paso {d.growth.steps[y, x]}\n"
            f"Nivel de la semilla {seed}\nMedia final {region.mean:.2f}\n"
            f"Área {region.area} px\n"
            f"Caja x {region.left}–{region.right}, y {region.top}–{region.bottom}\n"
            f"Centroide ({region.x:.2f}, {region.y:.2f})")

    def _use(self):
        if self.data is None or not self.can_chain or not self.seeds:
            return
        self.chosen = self.data.mask
        self.accept()
