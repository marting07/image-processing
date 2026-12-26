"""Panorámica con el registro proyectivo y con la corrección no paramétrica."""

from PyQt6.QtCore import QPointF, QRectF
from PyQt6.QtGui import QColor, QPainter, QPen, QPolygonF
from PyQt6.QtWidgets import QCheckBox, QFileDialog, QLabel, QPushButton

from image_processing.adapters import jobs
from image_processing.adapters.images import to_qimage
from image_processing.adapters.photos import MAX_PHOTOS
from image_processing.app.canvas import ImageCanvas
from image_processing.app.frames_dialog import FramesDialog
from image_processing.app.signal_controls import choice, number
from image_processing.operations.matrix import inverse, project


NAMES = {"points": "Solo puntos", "projective": "Proyectivo 17A", "deformable": "No paramétrico 17B"}
GOOD, BAD, OUTLINE = "#65e3cc", "#ff5a78", "#ffd73d"


class PanoramaCanvas(ImageCanvas):
    """outlines contiene polígonos, dots puntos y lines segmentos, en píxeles del lienzo."""

    outlines = dots = lines = ()

    def annotate(self, outlines=(), dots=(), lines=()):
        self.outlines, self.dots, self.lines = tuple(outlines), tuple(dots), tuple(lines)
        self.update()

    def paintEvent(self, event):
        super().paintEvent(event)
        if self._image.isNull() or not self.outlines:
            return
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        origin, zoom = self._origin(), self.zoom_factor
        painter.setClipRect(QRectF(origin, self._image.size().toSizeF() * zoom))

        def place(p):
            return origin + QPointF(p[0] + .5, p[1] + .5) * zoom

        painter.setPen(QPen(QColor(OUTLINE), 1.2))
        for polygon in self.outlines:
            painter.drawPolygon(QPolygonF([place(p) for p in polygon]))
        painter.setPen(QPen(QColor(BAD), 1.0))
        for start, end in self.lines:
            painter.drawLine(place(start), place(end))
        painter.setPen(QPen(QColor(GOOD), 1.4))
        for p in self.dots:
            painter.drawEllipse(place(p), 2.5, 2.5)


class PanoramaDialog(FramesDialog):
    title = "Visión II · Panorámica"
    brand = "Panorámica 17C"
    preparing = "Buscando y emparejando puntos…"
    detecting = "Uniendo las fotos con los dos métodos…"
    largest = 512
    fewest, most = 2, MAX_PHOTOS
    open_text = "Abrir fotos…"
    open_help = f"Elige entre 2 y {MAX_PHOTOS} fotos."
    # Las fotos ya se reducen al lado elegido.
    framed_files = False

    def _header(self):
        head = super()._header()
        self.save = QPushButton("Guardar panorámica…")
        self.save.setAutoDefault(False)
        self.save.clicked.connect(self._save)
        head.insertWidget(head.count() - 3, self.save)
        return head

    def _controls(self):
        self.count = number("Número de fotos", 2, 5, 3)
        self.overlap = number("Zona común en porcentaje", 20, 70, 50, 5)
        self.roll = number("Giro alterno en grados", 0, 5, 1, 0.5)
        self.exposure = number("Cambio de exposición en porcentaje", 0, 30, 10, 5)
        self.amplitude = number("Deformación en píxeles", 0, 2, 1, 0.25)
        for spin in (self.overlap, self.exposure):
            spin.setSuffix(" %")
        self.side = choice("Lado mayor de cada foto",
                           ((240, "240 px"), (320, "320 px"), (480, "480 px")))
        self.side.setCurrentIndex(1)
        self.ratio = number("Cociente entre la mejor y la segunda distancia", 0.5, 1, 0.8, 0.05)
        self.tolerance = number("Tolerancia de RANSAC en píxeles", 0.5, 10, 3, 0.5)
        self.passes = number("Suavizado del campo en pasadas", 0, 10, 4)
        self.view = choice("Vistas", (("all", "Comparar"), ("projective", "Solo proyectivo"),
                                      ("deformable", "Solo no paramétrico")))
        self.marks = QCheckBox("Parejas")
        self.marks.setChecked(True)
        spins = (self.count, self.overlap, self.roll, self.exposure, self.amplitude)
        names = "Fotos", "Zona común", "Giro", "Exposición", "Deformación"
        fields = tuple(zip([QLabel(text) for text in names], spins, strict=True))
        self.simulation = tuple(widget for pair in fields for widget in pair)
        self.side_label = QLabel("Lado")
        for spin in (*spins, self.ratio, self.tolerance):
            spin.valueChanged.connect(self.calculate)
        self.side.currentIndexChanged.connect(self.calculate)
        self.passes.valueChanged.connect(self.detect)
        self.view.currentIndexChanged.connect(self._arrange)
        self.marks.toggled.connect(self._annotate)
        row = self._row((*self.input_fields, *fields, (self.side_label, self.side)))
        second = self._row((("Cociente", self.ratio), ("Tolerancia", self.tolerance),
                            ("Suavizado 17B", self.passes), ("Ver", self.view)))
        second.insertWidget(second.count() - 1, self.marks)
        return row, second

    def _canvas(self):
        return PanoramaCanvas()

    def _fill_grid(self, grid):
        self.grid = grid

    def _fill_side(self, column):
        column.addWidget(QLabel("Comparación de métodos", objectName="heading"))
        self.table = QLabel(objectName="note", wordWrap=True)
        column.addWidget(self.table)
        column.addWidget(QLabel("Parejas de fotos", objectName="heading"))
        self.links = QLabel(objectName="note", wordWrap=True)
        column.addWidget(self.links)
        self.legend = QLabel("Verde · Pareja aceptada\nRojo · Pareja descartada\n"
                             "Amarillo · Borde de cada foto", objectName="muted")
        column.addWidget(self.legend)

    def calculate(self):
        super().calculate()
        own = self.scene.currentData() == "frames"
        for widget in (self.side_label, self.side):
            widget.setVisible(own)

    def clear(self, message):
        super().clear(message)
        self.save.setEnabled(False)

    def _field_job(self):
        return jobs.panorama_field, (
            self.image, self.scene.currentData(), self.paths, self.side.currentData(),
            self.count.value(), self.overlap.value() / 100, self.roll.value(),
            self.exposure.value() / 100, self.amplitude.value(),
            self.noise.value() if self.known else 0, self.ratio.value(), self.tolerance.value())

    def _detection_job(self):
        return jobs.panorama, (self.field, self.passes.value())

    def _shape(self):
        return self.data.estimates["projective"].layout.shape

    def _views(self):
        one, two = (self.data.estimates[name] for name in ("projective", "deformable"))
        return (("Panorámica · Proyectivo 17A", one.panorama),
                ("Panorámica · Con corrección 17B", two.panorama),
                ("Diferencia en las zonas comunes · 17A ×4", one.difference),
                ("Diferencia en las zonas comunes · 17B ×4", two.difference))

    def _arrange(self):
        """Muestra las cuatro vistas o una sola panorámica en todo el espacio."""
        chosen = {"projective": (0,), "deformable": (1,)}.get(self.view.currentData(), range(4))
        for i, (label, frame) in enumerate(zip(self.labels, self.frames, strict=True)):
            label.setVisible(i in chosen)
            frame.setVisible(i in chosen)
        for i in (0, 1):
            self.grid.setColumnStretch(i, int(any(k % 2 == i for k in chosen)))
            self.grid.setRowStretch(2 * i + 1, int(any(k // 2 == i for k in chosen)))

    def _annotate(self):
        if self.data is None:
            return
        matrices = self.data.estimates["projective"].layout.matrices
        if not self.marks.isChecked():
            self.frames[0].annotate()
            return
        height, width = self.field.photos[0].shape[:2]
        edges = (0, 0), (width - 1, 0), (width - 1, height - 1), (0, height - 1)
        dots, lines = [], []
        for k, pair in enumerate(self.field.pairs):
            accepted = set(pair.inliers)
            for i, (a, b) in enumerate(zip(pair.first, pair.second, strict=True)):
                start = project(matrices[k], *a)
                if i in accepted:
                    dots.append(start)
                    continue
                end = project(matrices[k + 1], *b)
                if end is not None:
                    lines.append((start, end))
        self.frames[0].annotate([[project(h, *p) for p in edges] for h in matrices], dots, lines)

    def _show_result(self):
        d, field = self.data, self.field
        height, width = field.photos[0].shape[:2]
        origin = {"image": self.source, "figures": "Mural sintético"}.get(
            self.scene.currentData(), "Fotos propias")
        self.info.setText(f"{origin}   ·   {len(field.photos)} fotos de {width} × {height}")
        lines = []
        for name, title in NAMES.items():
            e = d.estimates[name]
            text = f"{title}   ·   RMSE {e.rmse:.2f}"
            if e.mean is not None:
                text += f"\nControl {e.mean:.3f} px   ·   Máximo {e.worst:.3f} px"
            if e.folded:
                text += f"\nSe pliega en {e.folded} píxeles"
            lines.append(text)
        self.table.setText("\n".join(lines))
        self.links.setText("\n".join(
            f"{k + 1} y {k + 2}   ·   {len(p.inliers)} de {len(p.first)} parejas   ·   "
            f"Ganancia {p.gain:.2f}" for k, p in enumerate(field.pairs)))
        one, two = d.estimates["projective"], d.estimates["deformable"]
        shape = self._shape()
        text = (f"Panorámica de {shape[1]} × {shape[0]}   ·   RMSE en las zonas comunes "
                f"{one.rmse:.2f} con 17A y {two.rmse:.2f} con 17B")
        if one.mean is not None:
            text += (f"\n{sum(len(p.truth) for p in field.pairs)} puntos de control   ·   Error medio "
                     f"{one.mean:.3f} px con 17A y {two.mean:.3f} px con 17B")
        self.summary.setText(text)
        self.status.setText(
            "Cada foto debe compartir una zona con la siguiente. Gira la cámara sin desplazarla."
            if one.mean is None else
            "Los puntos de control se reservan para medir. El método solo recibe las fotos.")
        self.save.setEnabled(True)
        self._annotate()

    def _inspect(self, x, y):
        self.point.setText(f"Píxel   ·   ({x}, {y})")
        height, width = self.field.photos[0].shape[:2]
        lines = []
        for k, h in enumerate(self.data.estimates["projective"].layout.matrices):
            p = project(inverse(h), x, y)
            if p is not None and 0 <= p[0] <= width - 1 and 0 <= p[1] <= height - 1:
                lines.append(f"Foto {k + 1} en ({p[0]:.1f}, {p[1]:.1f})")
        if not lines:
            self.readout.setText("Ninguna foto llega a este píxel.")
            return
        for name, title in (("projective", "17A"), ("deformable", "17B")):
            value = self.data.estimates[name].panorama[y, x]
            lines.append(f"{title}   ·   " + ", ".join(str(int(v)) for v in value.reshape(-1)))
        self.readout.setText("\n".join(lines))

    def _save(self):
        path, _ = QFileDialog.getSaveFileName(self, "Guardar panorámica", "panoramica.png",
                                              "PNG (*.png)")
        if path:
            self.save_to(path)

    def save_to(self, path):
        """Guarda la corrección 17B, salvo que solo se vea la proyectiva."""
        if self.data is None:
            return
        name = "projective" if self.view.currentData() == "projective" else "deformable"
        if not path.lower().endswith(".png"):
            path += ".png"
        saved = to_qimage(self.data.estimates[name].panorama).save(path)
        self.status.setText(f"Se guardó la panorámica · {NAMES[name]}." if saved
                            else "No se pudo guardar la panorámica.")
