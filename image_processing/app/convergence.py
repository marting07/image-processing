"""Curvas de convergencia y vistas por método, compartidas por las prácticas iterativas."""

from math import ceil, log10

from PyQt6.QtCore import QPointF, Qt
from PyQt6.QtGui import QColor, QPainter, QPen
from PyQt6.QtWidgets import QLabel, QWidget

from image_processing.adapters.images import to_qimage
from image_processing.app.canvas import ImageCanvas
from image_processing.app.scene_dialog import SceneDialog
from image_processing.app.signal_controls import choice, number
from image_processing.lab.fourier import center_region
from image_processing.lab.regularization import region


NAMES = {"seidel": "Gauss–Seidel", "conjugate": "Gradiente conjugado", "fourier": "Fourier"}
COLORS = {"seidel": "#ffb057", "conjugate": "#65e3cc"}


class ConvergencePlot(QWidget):
    """Residuo relativo de cada iteración en escala logarítmica."""

    def __init__(self, colors=COLORS):
        super().__init__()
        self.colors = colors
        self.setFixedHeight(220)
        self.setAccessibleName("Residuo relativo por iteración")
        self.curves, self.tolerance = {}, 1e-4

    def set_curves(self, curves, tolerance):
        self.curves, self.tolerance = curves, tolerance
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.fillRect(self.rect(), QColor("#10151d"))
        if not self.curves:
            return
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        left, right, top, bottom = 40, self.width() - 12, 14, self.height() - 24
        # Al empezar en la solución el residuo puede ser cero.
        floor = self.tolerance / 10
        curves = {name: [log10(max(v, floor)) for v in history]
                  for name, history in self.curves.items()}
        low = log10(floor)
        high = max(0, ceil(max(max(values) for values in curves.values())))
        last = max(1, max(len(values) for values in curves.values()) - 1)

        def place(k, value):
            return QPointF(left + k * (right - left) / last,
                           top + (high - value) * (bottom - top) / (high - low))

        for power in range(high, round(low) - 1, -1):
            painter.setPen(QPen(QColor("#263342"), 1))
            painter.drawLine(place(0, power), place(last, power))
            painter.setPen(QColor("#aebdd1"))
            painter.drawText(QPointF(4, place(0, power).y() + 4), f"1e{power}" if power else "1")
        painter.setPen(QPen(QColor("#82aaff"), 1.2, Qt.PenStyle.DashLine))
        limit = log10(self.tolerance)
        painter.drawLine(place(0, limit), place(last, limit))
        painter.setPen(QColor("#aebdd1"))
        painter.drawText(QPointF(left, self.height() - 7), "0")
        text = f"{last} iteraciones" if last > 1 else "1 iteración"
        painter.drawText(QPointF(right - painter.fontMetrics().horizontalAdvance(text),
                                 self.height() - 7), text)
        for name, values in curves.items():
            painter.setPen(QPen(QColor(self.colors[name]), 2))
            points = [place(k, value) for k, value in enumerate(values)]
            painter.drawPolyline(points)
            painter.drawEllipse(points[-1], 3, 3)


class IterativeDialog(SceneDialog):
    """Práctica con dos métodos iterativos y un método mostrado a elección."""

    largest = 256

    def _region(self, image):
        """Potencias de dos dentro del recorte común. Cada lado puede tener una distinta."""
        image = super()._region(image)
        height, width = region(image.shape[:2])
        return center_region(image, (width, height))

    def _stopping(self, starts, limit):
        """Controles de inicio, parada y método, ya conectados."""
        self.start = choice("Inicio", starts)
        self.tolerance = choice("Tolerancia", ((1e-4, "1e-4"), (1e-2, "1e-2"), (1e-6, "1e-6")))
        self.limit = number("Máximo de iteraciones", 1, 500, limit)
        self.method = choice("Método mostrado", tuple(NAMES.items()))
        for box in (self.start, self.tolerance):
            box.currentIndexChanged.connect(self.detect)
        self.limit.valueChanged.connect(self.detect)
        self.method.currentIndexChanged.connect(self._show_method)
        return (("Inicio", self.start), ("Tolerancia", self.tolerance), ("Máximo", self.limit),
                ("Ver", self.method))

    def _canvas(self):
        return ImageCanvas()

    def _fill_side(self, column):
        column.addWidget(QLabel("Residuo relativo", objectName="heading"))
        self.plot = ConvergencePlot()
        column.addWidget(self.plot)
        column.addWidget(QLabel("Naranja · Gauss–Seidel       Azul · Tolerancia\n"
                                "Verde · Gradiente conjugado", objectName="muted"))

    @property
    def estimate(self):
        return self.data.estimates[self.method.currentData()]

    def _show_method(self):
        if self.data is None:
            return
        for frame, label, (title, array) in zip(self.frames, self.labels, self._views(), strict=True):
            label.setText(title)
            frame.setAccessibleName(title)
            frame.set_image(to_qimage(array), reset=False)
        self._inspect(*self.pixel)

    def _show_convergence(self):
        """Actualiza las curvas y devuelve el resumen de iteraciones."""
        estimates = self.data.estimates
        self.plot.set_curves({name: estimates[name].history for name in COLORS},
                             self.tolerance.currentData())
        parts = []
        for name in COLORS:
            e, count = estimates[name], len(estimates[name].history) - 1
            text = f"{NAMES[name]} · {count} iteraci{'ón' if count == 1 else 'ones'}"
            parts.append(text if e.converged else f"{text} sin alcanzar la tolerancia")
        return "   ·   ".join(parts)
