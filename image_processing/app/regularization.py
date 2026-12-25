"""Membrana resuelta por Gauss–Seidel, gradiente conjugado y Fourier."""

from math import ceil, log10

from PyQt6.QtCore import QPointF, Qt
from PyQt6.QtGui import QColor, QPainter, QPen
from PyQt6.QtWidgets import QLabel, QWidget

from image_processing.adapters import jobs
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

    def __init__(self):
        super().__init__()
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
            painter.setPen(QPen(QColor(COLORS[name]), 2))
            points = [place(k, value) for k, value in enumerate(values)]
            painter.drawPolyline(points)
            painter.drawEllipse(points[-1], 3, 3)


class RegularizationDialog(SceneDialog):
    """Compara los métodos. La membrana se encadena desde 9E."""

    title = "Visión II · Regularización y métodos de solución"
    brand = "Regularización 15A"
    known_label = "Escena conocida"
    preparing = "Resolviendo con Fourier…"
    detecting = "Iterando con Gauss–Seidel y gradiente conjugado…"

    def _region(self, image):
        height, width = region(image.shape[:2])
        return center_region(image, (width, height))

    def _controls(self):
        self.noise.setValue(20)
        self.weight = number("Peso λ de la suavidad", 0, 1000, 2, 0.5)
        self.border = choice("Borde", ((False, "Libre"), (True, "Periódico")))
        self.start = choice("Inicio", (("zero", "Cero"), ("data", "Observación g")))
        self.tolerance = choice("Tolerancia", ((1e-4, "1e-4"), (1e-2, "1e-2"), (1e-6, "1e-6")))
        self.limit = number("Máximo de iteraciones", 1, 500, 200)
        self.method = choice("Método mostrado", tuple(NAMES.items()))
        self.weight.valueChanged.connect(self.calculate)
        self.border.currentIndexChanged.connect(self.calculate)
        for box in (self.start, self.tolerance):
            box.currentIndexChanged.connect(self.detect)
        self.limit.valueChanged.connect(self.detect)
        self.method.currentIndexChanged.connect(self._show_method)
        return (self._row((*self.input_fields, ("λ", self.weight), ("Borde", self.border),
                           ("Inicio", self.start), ("Tolerancia", self.tolerance),
                           ("Máximo", self.limit), ("Ver", self.method))),)

    def _canvas(self):
        return ImageCanvas()

    def _fill_side(self, column):
        column.addWidget(QLabel("Residuo relativo", objectName="heading"))
        self.plot = ConvergencePlot()
        column.addWidget(self.plot)
        column.addWidget(QLabel("Naranja · Gauss–Seidel       Azul · Tolerancia\n"
                                "Verde · Gradiente conjugado", objectName="muted"))

    def _field_job(self):
        return jobs.regularization_field, (
            self.image, self.channel.currentData(), self.scene.currentData(), self.noise.value(),
            self.weight.value(), self.border.currentData(),
        )

    def _detection_job(self):
        return jobs.regularization_runs, (
            self.field, self.start.currentData(), self.tolerance.currentData(), self.limit.value(),
        )

    @property
    def estimate(self):
        return self.data.estimates[self.method.currentData()]

    def _views(self):
        e, name = self.estimate, NAMES[self.method.currentData()]
        gap = f"Blanco = {e.peak:.2g} niveles" if e.peak else "Sin diferencia"
        return (("Observación g", self.field.plane), (f"Solución · {name}", e.image),
                (f"Distancia a Fourier · {gap}", e.gap_view),
                ("Error frente a la escena ×4" if self.known else "Cambio |f − g| ×4", e.change_view))

    def _show_method(self):
        if self.data is None:
            return
        for frame, label, (title, array) in zip(self.frames, self.labels, self._views(), strict=True):
            label.setText(title)
            frame.setAccessibleName(title)
            frame.set_image(to_qimage(array), reset=False)
        self._inspect(*self.pixel)

    def _show_result(self):
        estimates = self.data.estimates
        self.plot.set_curves({name: estimates[name].history for name in COLORS},
                             self.tolerance.currentData())
        parts = []
        for name in COLORS:
            e, count = estimates[name], len(estimates[name].history) - 1
            text = f"{NAMES[name]} · {count} iteraci{'ón' if count == 1 else 'ones'}"
            parts.append(text if e.converged else f"{text} sin alcanzar la tolerancia")
        text = "   ·   ".join(parts)
        text += (f"\nEnergía   ·   En g {self.field.initial.total:.4g}   ·   "
                 f"Mínima {estimates['fourier'].energy.total:.4g}")
        if self.data.noisy is not None:
            text += (f"   ·   RMSE con ruido {self.data.noisy:.2f}   ·   "
                     f"Restaurado {estimates['fourier'].rmse:.2f}")
        self.summary.setText(text)
        self.status.setText("Pulsa un píxel para revisar su ecuación. Los tres métodos resuelven "
                            "(I + λL) f = g.")

    def _inspect(self, x, y):
        e, system = self.estimate, self.field.system
        i = y * self.field.plane.shape[1] + x
        near = system.near[i]
        around = sum(e.values[j] for j in near)
        self.point.setText(f"{NAMES[self.method.currentData()]}   ·   ({x}, {y})")
        text = (f"g {system.data[i]:.0f}   ·   f {e.values[i]:.4f}\n"
                f"{len(near)} vecinos con suma {around:.4f}\n"
                f"(g + λ · suma) / (1 + {len(near)}λ) = "
                f"{(system.data[i] + system.weight * around) / (1 + len(near) * system.weight):.4f}\n"
                f"Residuo del píxel {e.residual[i]:.2e}\n"
                f"Residuo relativo {e.history[-1]:.2e}\n"
                f"Energía {e.energy.total:.6g}\n"
                f"RMS a Fourier {e.gap:.2e} niveles")
        if e.rmse is not None:
            text += f"\nRMSE frente a la escena {e.rmse:.3f}"
        self.readout.setText(text)
