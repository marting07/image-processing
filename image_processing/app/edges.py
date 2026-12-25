"""Bordes con histéresis y perfil de la magnitud a través de cada uno."""

from math import atan2, degrees, dist

from PyQt6.QtCore import QPointF, Qt
from PyQt6.QtGui import QColor, QPainter, QPen
from PyQt6.QtWidgets import QLabel, QPushButton, QWidget

from image_processing.adapters import jobs
from image_processing.app.canvas import ImageCanvas
from image_processing.app.circles import CirclesDialog
from image_processing.app.lines import LinesDialog
from image_processing.app.scene_dialog import SceneDialog
from image_processing.app.signal_controls import choice, number
from image_processing.lab.edges import normal_profile
from image_processing.operations.edges import across


class NormalProfile(QWidget):
    """Magnitud a ambos lados del píxel, con los dos umbrales."""

    def __init__(self):
        super().__init__()
        self.setFixedHeight(190)
        self.setAccessibleName("Perfil de la magnitud a través del borde")
        self.points, self.low, self.high = (), 0.0, 0.0

    def set_profile(self, points, low, high):
        self.points, self.low, self.high = tuple(points), low, high
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.fillRect(self.rect(), QColor("#10151d"))
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        left, right, top, bottom = 12, self.width() - 12, 24, self.height() - 22
        peak = max((value for _, value in self.points), default=0.0)
        scale = (bottom - top) / max(peak, 1.1 * self.high, 1.0)

        def place(t, value):
            return QPointF(left + (t + 4) * (right - left) / 8, bottom - value * scale)

        painter.setPen(QPen(QColor("#39495c"), 1))
        painter.drawLine(place(-4, 0), place(4, 0))
        painter.drawLine(QPointF(place(0, 0).x(), top), place(0, 0))
        for level, color in ((self.high, "#65e3cc"), (self.low, "#ffb057")):
            painter.setPen(QPen(QColor(color), 1.2, Qt.PenStyle.DashLine))
            painter.drawLine(place(-4, level), place(4, level))
        painter.setPen(QColor("#aebdd1"))
        painter.drawText(QPointF(left, 15), f"Máximo {peak:.1f} niveles/px")
        for t in (-4, 0, 4):
            painter.drawText(place(t, 0) + QPointF(-6 if t < 4 else -10, 16), f"{t:g}")
        painter.setPen(QPen(QColor("#e4ebf5"), 2))
        painter.drawPolyline([place(t, value) for t, value in self.points])


class EdgesDialog(SceneDialog):
    title = "Visión II · Bordes con supresión de no máximos e histéresis"
    brand = "Bordes 14B"
    known_label = "Contornos conocidos"
    preparing = "Calculando el gradiente y sus máximos…"
    detecting = "Uniendo bordes débiles y fuertes…"

    def _controls(self):
        self.operator = choice("Gradiente", (("gaussian", "Derivada de gaussiana"), ("sobel", "Sobel")))
        self.sigma = number("σ de la derivada en píxeles", 0.6, 2.5, 1.0, 0.1)
        self.high = number("Umbral alto en niveles por píxel", 1, 200, 12)
        self.ratio = number("Umbral bajo en porcentaje del alto", 5, 100, 40, 5)
        self.ratio.setSuffix(" %")
        self.operator.currentIndexChanged.connect(self.calculate)
        self.sigma.valueChanged.connect(self.calculate)
        for spin in (self.high, self.ratio):
            spin.valueChanged.connect(self.detect)
        return (self._row((*self.input_fields, ("Gradiente", self.operator), ("σ", self.sigma),
                           ("Umbral alto", self.high), ("Bajo / alto", self.ratio))),)

    def _canvas(self):
        return ImageCanvas()

    def _fill_side(self, column):
        column.addWidget(QLabel("Magnitud a través del borde", objectName="heading"))
        self.profile = NormalProfile()
        column.addWidget(self.profile)
        column.addWidget(QLabel("Verde · Umbral alto       Naranja · Umbral bajo\n"
                                "Eje · Píxeles en la dirección del gradiente", objectName="muted"))

    def _header(self):
        head = super()._header()
        self.lines, self.circles = QPushButton("Rectas 14C…"), QPushButton("Círculos 14D…")
        for button, practice in ((self.lines, LinesDialog), (self.circles, CirclesDialog)):
            button.setAutoDefault(False)
            button.clicked.connect(lambda checked, practice=practice: self._open_practice(practice))
            # Antes de los tres botones de zoom.
            head.insertWidget(head.count() - 3, button)
        return head

    def _share(self, study):
        # Rectas y Círculos parten siempre de la derivada de gaussiana.
        for name in ("sigma", "high", "ratio"):
            getattr(study, name).setValue(getattr(self, name).value())

    def _footer(self):
        footer = super()._footer()
        self.promote = QPushButton("Usar bordes como entrada", objectName="primary")
        self.promote.setAutoDefault(False)
        self.promote.clicked.connect(self._use)
        footer.insertWidget(footer.count() - 1, self.promote)
        return footer

    @property
    def low(self):
        return self.high.value() * self.ratio.value() / 100

    def clear(self, message):
        super().clear(message)
        self.promote.setEnabled(False)

    def _sync_controls(self):
        self.sigma.setEnabled(self.operator.currentData() == "gaussian")
        self.promote.setVisible(self.can_chain and not self.known)

    def _field_job(self):
        return jobs.edge_field, (
            self.image, self.channel.currentData(), self.scene.currentData(), self.noise.value(),
            self.operator.currentData(), self.sigma.value(),
        )

    def _detection_job(self):
        return jobs.edge_points, (self.field, self.high.value(), self.ratio.value() / 100)

    def _views(self):
        return (("Entrada", self.field.plane), ("Magnitud del gradiente", self.field.magnitude_view),
                ("Máximos y umbrales", self.data.state_view),
                ("Comparación con los contornos" if self.known else "Bordes sobre la entrada",
                 self.data.detail_view))

    def _show_result(self):
        d = self.data
        self.promote.setEnabled(self.can_chain and not self.known)
        _, _, loose, joined, strong = d.edges.counts
        text = (f"{d.above} px sobre el umbral alto   ·   {strong} máximos fuertes   ·   "
                f"{joined} débiles unidos   ·   {loose} descartados   ·   {d.edges.pieces} trazos")
        status = "Verde · Fuerte       Naranja · Débil unido       Rosa · Débil suelto       Gris · Bajo"
        if d.score is not None:
            s = d.score
            precision = "—" if s.precision is None else f"{100 * s.precision:.1f} %"
            mean = "—" if s.mean is None else f"{s.mean:.2f} px"
            text += (f"\nContorno cubierto {100 * s.coverage:.1f} %   ·   Precisión {precision}   ·   "
                     f"{s.extra} sobrantes   ·   Distancia media {mean}")
            status += "\nComparación   ·   Blanco · Acierto       Naranja · Sobra       Azul · Falta"
        self.summary.setText(text)
        self.status.setText(status)

    def _start_pixel(self, size):
        """Elige el borde fuerte más próximo al centro, si existe."""
        center = super()._start_pixel(size)
        states = self.data.edges.states
        strong = ((x, y) for y in range(size[1]) for x in range(size[0]) if states[y, x] == 4)
        return min(strong, key=lambda p: dist(p, center), default=center)

    def _inspect(self, x, y):
        g = self.field.gradient
        gx, gy, value = (float(plane[y, x]) for plane in (g.dx, g.dy, g.magnitude))
        self.profile.set_profile(normal_profile(self.field, x, y), self.low, self.high.value())
        state = int(self.data.edges.states[y, x])
        name = ("No es máximo", "Máximo bajo el umbral", "Débil suelto", "Débil unido", "Fuerte")[state]
        self.point.setText(f"{name}   ·   ({x}, {y})")
        text = f"gx {gx:.2f}   ·   gy {gy:.2f}\nMagnitud {value:.2f} niveles/px"
        height, width = self.field.plane.shape
        if value <= 1e-6:
            text += "\nSin gradiente no hay dirección."
        else:
            text += f"\nDirección {degrees(atan2(gy, gx)):.1f}°"
            if 0 < x < width - 1 and 0 < y < height - 1:
                before, after = across(g.magnitude, x, y, gx, gy)
                text += f"\nVecinos a través del borde {before:.2f} y {after:.2f}"
            else:
                text += "\nEn el marco de la imagen no se buscan máximos."
        self.readout.setText(f"{text}\nUmbrales {self.low:.2f} y {self.high.value()}")

    def _use(self):
        if self.data is None or not self.promote.isEnabled():
            return
        self.chosen = self.data.edges.mask
        self.accept()
