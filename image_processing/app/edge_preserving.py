"""Suavidad que cede en los saltos y conexiones de un píxel con sus vecinos."""

from PyQt6.QtCore import QPointF, Qt
from PyQt6.QtGui import QColor, QPainter, QPen
from PyQt6.QtWidgets import QLabel, QWidget

from image_processing.adapters import jobs
from image_processing.app.canvas import ImageCanvas
from image_processing.app.scene_dialog import SceneDialog
from image_processing.app.signal_controls import choice, number
from image_processing.operations.edge_preserving import link


MODELS = (("convex", "Convexo"), ("redescending", "No convexo"), ("quadratic", "Cuadrático"))
COLORS = {"convex": "#65e3cc", "redescending": "#ffb057", "quadratic": "#aebdd1"}


class LinkPlot(QWidget):
    """Factor de la conexión según el salto, con los vecinos del píxel elegido."""

    def __init__(self):
        super().__init__()
        self.setFixedHeight(200)
        self.setAccessibleName("Factor de la conexión según el salto")
        self.kind, self.scale, self.jumps = "convex", 1.0, ()

    def set_links(self, kind, scale, jumps):
        self.kind, self.scale, self.jumps = kind, scale, tuple(abs(j) for j in jumps)
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.fillRect(self.rect(), QColor("#10151d"))
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        left, right, top, bottom = 30, self.width() - 12, 16, self.height() - 24
        reach = max([4 * self.scale, *(1.05 * j for j in self.jumps)])

        def place(jump, value):
            return QPointF(left + jump * (right - left) / reach, bottom - value * (bottom - top))

        painter.setPen(QPen(QColor("#263342"), 1))
        for value in (0, .5, 1):
            painter.drawLine(place(0, value), place(reach, value))
        painter.setPen(QPen(QColor("#82aaff"), 1.2, Qt.PenStyle.DashLine))
        painter.drawLine(place(self.scale, 0), place(self.scale, 1))
        painter.setPen(QColor("#aebdd1"))
        for value in (0, .5, 1):
            painter.drawText(QPointF(6, place(0, value).y() + 4), f"{value:g}")
        painter.drawText(QPointF(left, self.height() - 7), "0")
        text = f"Salto de {reach:.0f} niveles"
        painter.drawText(QPointF(right - painter.fontMetrics().horizontalAdvance(text),
                                 self.height() - 7), text)
        painter.setPen(QPen(QColor(COLORS[self.kind]), 2))
        painter.drawPolyline([place(k * reach / 120, link(self.kind, k * reach / 120, self.scale))
                              for k in range(121)])
        painter.setPen(QPen(QColor("#ffe05a"), 2))
        for jump in self.jumps:
            painter.drawEllipse(place(jump, link(self.kind, jump, self.scale)), 4, 4)


class EdgePreservingDialog(SceneDialog):
    """La salida se inspecciona aquí y no se encadena."""

    title = "Visión II · Regularización que conserva los bordes"
    brand = "Bordes 15C"
    known_label = "Escena conocida"
    preparing = "Calculando la membrana…"
    detecting = "Ajustando conexiones y solución…"
    largest = 256

    def _controls(self):
        self.model = choice("Modelo de suavidad", MODELS)
        self.weight = number("Peso λ de la suavidad", 0, 100, 5, 0.5)
        self.scale = number("Escala δ del salto en niveles", 0.5, 100, 5, 0.5)
        self.start = choice("Inicio", (("membrane", "Membrana"), ("data", "Observación g")))
        self.limit = number("Máximo de pasos", 1, 50, 30)
        self.weight.valueChanged.connect(self.calculate)
        for box in (self.model, self.start):
            box.currentIndexChanged.connect(self.detect)
        for spin in (self.scale, self.limit):
            spin.valueChanged.connect(self.detect)
        return (self._row((*self.input_fields, ("Modelo", self.model), ("λ", self.weight),
                           ("δ", self.scale), ("Inicio", self.start), ("Pasos", self.limit))),)

    def _sync_controls(self):
        self.scale.setEnabled(self.model.currentData() != "quadratic")

    def _canvas(self):
        return ImageCanvas()

    def _fill_side(self, column):
        column.addWidget(QLabel("Factor de la conexión", objectName="heading"))
        self.plot = LinkPlot()
        column.addWidget(self.plot)
        column.addWidget(QLabel("Amarillo · Vecinos del píxel       Azul · δ", objectName="muted"))

    def _field_job(self):
        return jobs.edge_preserving_field, (
            self.image, self.channel.currentData(), self.scene.currentData(), self.noise.value(),
            self.weight.value(),
        )

    def _detection_job(self):
        return jobs.edge_preserving_result, (
            self.field, self.model.currentData(), self.scale.value(), self.start.currentData(),
            self.limit.value(),
        )

    def _views(self):
        d = self.data
        return (("Observación g", self.field.plane), ("Resultado f", d.image),
                ("Conexiones · Negro si se cortan", d.link_view),
                ("Error frente a la escena ×4" if self.known else "Cambio |f − g| ×4",
                 d.change_view))

    def _show_result(self):
        r = self.data.result
        steps = len(r.changes)
        text = f"{steps} paso{'' if steps == 1 else 's'}"
        if not r.converged:
            text += " sin alcanzar la tolerancia"
        text += (f"   ·   {r.inner} iteraciones interiores   ·   Energía {r.energies[0].total:.4g} "
                 f"→ {r.energies[-1].total:.4g}")
        if self.data.errors is not None:
            text += "\nRMSE"
            for name, errors in (("Con ruido", self.field.noisy_errors),
                                 ("Membrana", self.field.membrane_errors),
                                 ("Resultado", self.data.errors)):
                text += f"   ·   {name} {errors.total:.2f}"
        self.summary.setText(text)
        self.status.setText("Un salto grande debilita su conexión. La membrana de comparación "
                            "usa el mismo λ.")

    def _inspect(self, x, y):
        d, system = self.data, self.field.system
        values, i = d.result.values, y * self.field.plane.shape[1] + x
        jumps = [values[i] - values[j] for j in system.near[i]]
        self.plot.set_links(d.kind, d.scale, jumps)
        self.point.setText(f"Píxel   ·   ({x}, {y})")
        text = (f"g {system.data[i]:.0f}   ·   f {values[i]:.2f}\n"
                f"Membrana {self.field.membrane[i]:.2f}\n"
                "Salto → factor")
        for jump in jumps:
            text += f"\n{jump:+.2f} → {link(d.kind, jump, d.scale):.3f}"
        if d.errors is not None:
            m = self.field.membrane_errors
            text += (f"\nRMSE junto a contornos {d.errors.edge:.2f}\n"
                     f"RMSE en el resto {d.errors.flat:.2f}\n"
                     f"Membrana {m.edge:.2f} y {m.flat:.2f}")
        self.readout.setText(text)
