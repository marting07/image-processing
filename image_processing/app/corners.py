"""Puntos de interés por tensor de estructura, con lectura de cada ventana."""

from math import sqrt

from PyQt6.QtWidgets import QLabel, QPushButton

from image_processing.adapters import jobs
from image_processing.app.corner_canvas import EXTRA, FOUND, MISSING, GradientCloud, PointCanvas
from image_processing.app.edges import EdgesDialog
from image_processing.app.scene_dialog import SceneDialog
from image_processing.app.signal_controls import choice, number
from image_processing.lab.corners import RATIO, classify
from image_processing.operations.spatial_kernels import smooth_kernel
from image_processing.operations.structure_tensor import direction, support


class CornersDialog(SceneDialog):
    """La salida es una lista de puntos y no se encadena como imagen."""

    title = "Visión II · Puntos y tensor de estructura"
    brand = "Puntos"
    known_label = "Esquinas conocidas"
    preparing = "Calculando el tensor de estructura…"
    detecting = "Buscando máximos locales…"

    def _header(self):
        head = super()._header()
        self.edges = QPushButton("Bordes 14B…")
        self.edges.setAutoDefault(False)
        self.edges.clicked.connect(lambda: self._open_practice(EdgesDialog))
        # Antes de los tres botones de zoom.
        head.insertWidget(head.count() - 3, self.edges)
        return head

    def _controls(self):
        self.derivative = number("σ de la derivada en píxeles", 0.6, 2.5, 1.0, 0.1)
        self.window_sigma = number("σ de la ventana en píxeles", 0.6, 2.5, 1.5, 0.1)
        self.method = choice("Respuesta", (("minimum", "Shi–Tomasi · λ₂"), ("harris", "Harris · R")))
        self.k = number("Constante k de Harris", 0.02, 0.2, 0.05, 0.01)
        self.fraction = number("Umbral en porcentaje del máximo", 1, 100, 20)
        self.fraction.setSuffix(" %")
        self.radius = number("Separación en píxeles", 1, 30, 5)
        self.contrast = number("Contraste mínimo en niveles por píxel", 1, 60, 6)
        for spin in (self.derivative, self.window_sigma):
            spin.valueChanged.connect(self.calculate)
        self.method.currentIndexChanged.connect(self.detect)
        for spin in (self.k, self.fraction, self.radius, self.contrast):
            spin.valueChanged.connect(self.detect)
        return (
            self._row((*self.input_fields, ("Derivada σ", self.derivative),
                       ("Ventana σ", self.window_sigma))),
            self._row((("Respuesta", self.method), ("k", self.k), ("Umbral", self.fraction),
                       ("Separación", self.radius), ("Contraste mín.", self.contrast))),
        )

    def _canvas(self):
        return PointCanvas()

    def _fill_side(self, column):
        column.addWidget(QLabel("Gradientes de la ventana", objectName="heading"))
        self.cloud = GradientCloud()
        column.addWidget(self.cloud)
        column.addWidget(QLabel("Azul · Gradiente de cada píxel\nNaranja · √λ₁       Verde · √λ₂",
                                objectName="muted"))

    def _sync_controls(self):
        self.k.setEnabled(self.method.currentData() == "harris")

    def _field_job(self):
        return jobs.corner_field, (
            self.image, self.channel.currentData(), self.scene.currentData(), self.noise.value(),
            self.derivative.value(), self.window_sigma.value(),
        )

    def _detection_job(self):
        return jobs.corner_points, (
            self.field, self.method.currentData(), self.k.value(), self.fraction.value() / 100,
            self.radius.value(), self.contrast.value(),
        )

    def _views(self):
        harris = self.method.currentData() == "harris"
        return (("Entrada y puntos", self.field.plane),
                ("Cambio máximo · √λ₁", self.field.major_view),
                ("Respuesta de Harris · R" if harris else "Respuesta · λ₂", self.data.response_view),
                ("Plano, borde y esquina", self.data.class_view))

    def _start_pixel(self, size):
        if self.data.points:
            return self.data.points[0].x, self.data.points[0].y
        return super()._start_pixel(size)

    def _marks(self):
        extra = set(self.data.match.extra) if self.data.match else ()
        marks = [(p.x, p.y, EXTRA if i in extra else FOUND, False)
                 for i, p in enumerate(self.data.points)]
        if self.data.match:
            missing = set(self.data.match.missing)
            marks.extend((x, y, MISSING if j in missing else "#ffffff", True)
                         for j, (x, y) in enumerate(self.field.expected))
        return marks

    def _show_result(self):
        self.frames[0].set_marks(self._marks())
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

    def _inspect(self, x, y):
        for frame in self.frames:
            frame.set_window_size(2 * support(self.window_sigma.value()) + 1)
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
