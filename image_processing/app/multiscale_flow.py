"""Horn multiescala y error de cada pasada."""

from math import hypot

from PyQt6.QtCore import QPointF, Qt
from PyQt6.QtGui import QColor, QPainter, QPen
from PyQt6.QtWidgets import QLabel, QWidget

from image_processing.adapters import jobs
from image_processing.app.dense_flow import DenseFlowDialog
from image_processing.app.signal_controls import choice, number


class ProgressPlot(QWidget):
    """Medida de cada pasada, del nivel más grueso al original."""

    def __init__(self):
        super().__init__()
        self.setFixedHeight(190)
        self.setAccessibleName("Medida tras cada pasada")
        self.values, self.levels, self.unit = (), (), "px"

    def set_progress(self, values, levels, unit):
        """El primer valor corresponde al campo nulo y levels, a las pasadas."""
        self.values, self.levels, self.unit = values, levels, unit
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.fillRect(self.rect(), QColor("#10151d"))
        points = [(k, v) for k, v in enumerate(self.values) if v is not None]
        if not points:
            return
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        left, right, top, bottom = 40, self.width() - 14, 26, self.height() - 24
        high = max(v for _, v in points) or 1.0
        last = max(1, len(self.values) - 1)

        def place(k, value):
            return QPointF(left + k * (right - left) / last, bottom - value * (bottom - top) / high)

        for value in (0, high / 2, high):
            painter.setPen(QPen(QColor("#263342"), 1))
            painter.drawLine(place(0, value), place(last, value))
            painter.setPen(QColor("#aebdd1"))
            painter.drawText(QPointF(4, place(0, value).y() + 4), f"{value:.3g}")
        for k, level in enumerate(self.levels):
            if k == 0 or level != self.levels[k - 1]:
                x = place(k + .5, 0).x()
                painter.setPen(QPen(QColor("#82aaff"), 1, Qt.PenStyle.DashLine))
                painter.drawLine(QPointF(x, top), QPointF(x, bottom))
                painter.setPen(QColor("#82aaff"))
                painter.drawText(QPointF(x + 3, top - 8), f"N{level}")
        painter.setPen(QColor("#aebdd1"))
        painter.drawText(QPointF(left, self.height() - 7), "Campo nulo")
        text = f"{len(self.levels)} pasadas   ·   {self.unit}"
        painter.drawText(QPointF(right - painter.fontMetrics().horizontalAdvance(text),
                                 self.height() - 7), text)
        painter.setPen(QPen(QColor("#65e3cc"), 2))
        painter.drawPolyline([place(*p) for p in points])
        for p in points:
            painter.drawEllipse(place(*p), 3, 3)


class MultiscaleDialog(DenseFlowDialog):
    title = "Visión II · Flujo de Horn multiescala"
    brand = "Horn multiescala 16B"
    preparing = "Preparando el par…"
    detecting = "Refinando de grueso a fino…"

    def _controls(self):
        motion = self._motion((8, -5, 2), 12)
        self.alpha = number("Peso α de la suavidad en niveles", 0.5, 200, 10, 1.0)
        self.levels = number("Niveles de la pirámide", 1, 4, 3)
        self.warps = number("Pasadas por nivel", 1, 5, 2)
        self.passes = number("Suavizado previo en pasadas", 0, 20, 2)
        self.tolerance = choice("Tolerancia", ((1e-3, "1e-3"), (1e-2, "1e-2"), (1e-4, "1e-4")))
        for spin in (self.alpha, self.levels, self.warps, self.passes):
            spin.valueChanged.connect(self.detect)
        self.tolerance.currentIndexChanged.connect(self.detect)
        return (self._row((*self.input_fields, *motion, ("Flechas ×", self.arrows))),
                self._row((("Niveles", self.levels), ("Pasadas", self.warps), ("α", self.alpha),
                           ("Suavizado previo", self.passes), ("Tolerancia", self.tolerance))))

    def _fill_side(self, column):
        self.plot_title = QLabel(objectName="heading")
        column.addWidget(self.plot_title)
        self.plot = ProgressPlot()
        column.addWidget(self.plot)
        self._add_wheel(column)

    def _field_job(self):
        return jobs.multiscale_field, (self.image, self.scene.currentData(), self.paths, self.whole,
                                       self.noise.value(), self.motion_values())

    def _detection_job(self):
        return jobs.multiscale_flow, (
            self.field, self.alpha.value(), self.levels.value(), self.warps.value(),
            self.passes.value(), self.tolerance.currentData(), 400,
        )

    def _views(self):
        d = self.data
        known = self.field.truth is not None
        return (("Primer fotograma y campo", self.field.plane),
                ("Campo estimado · Negro sin movimiento", d.flow_view),
                ("Campo conocido" if known else "Segundo fotograma llevado al primero", d.other_view),
                ("Error · Blanco desde 1 px" if known else "Diferencia de brillo ×4", d.error_view))

    def _show_result(self):
        self._describe()
        d, known = self.data, self.field.truth is not None
        name, unit = ("Error medio", "px") if known else ("RMSE de brillo", "niveles")
        self.plot_title.setText(f"{name} por pasada")
        self.plot.set_progress((d.still, *d.progress), tuple(s.level for s in d.stages), unit)
        used = d.stages[0].level + 1
        text = f"{used} nivel{'' if used == 1 else 'es'}"
        if used < self.levels.value():
            text += " por el tamaño de la imagen"
        text += (f"   ·   {len(d.stages)} pasada{'' if len(d.stages) == 1 else 's'}   ·   "
                 f"{sum(s.iterations for s in d.stages)} iteraciones")
        if not all(s.converged for s in d.stages):
            text += "   ·   Alguna pasada no alcanzó la tolerancia"
        if d.still is not None and d.progress[-1] is not None:
            text += f"\n{name}   ·   Con campo nulo {d.still:.3f} {unit}   ·   Final {d.progress[-1]:.3f} {unit}"
        self.summary.setText(text)
        self.status.setText("Cada nivel parte del anterior con los vectores duplicados. "
                            "N0 es la resolución original.")

    def _inspect(self, x, y):
        self._draw()
        d, i = self.data, y * self.field.plane.shape[1] + x
        u, v = d.flow[i]
        self.point.setText(f"Píxel   ·   ({x}, {y})")
        text = (f"Estimado ({u:+.3f}, {v:+.3f}) px\n"
                f"I₁(p) {self.field.plane[y, x]}   ·   I₂(p) {self.field.second[y, x]}\n")
        text += f"I₂(p + w) {d.moved[i]:.2f}" if d.inside[i] else "p + w sale del cuadro"
        if self.field.truth is not None:
            a, b = self.field.truth[i]
            text += f"\nConocido ({a:+.3f}, {b:+.3f}) px\nError {hypot(u - a, v - b):.3f} px"
            if not self.field.visible[i]:
                text += "\nSale del cuadro y no se mide."
        self.readout.setText(text)
