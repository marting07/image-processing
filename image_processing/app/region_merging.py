"""Regiones unidas sobre un grafo frente al histograma y al corte mínimo."""

from PyQt6.QtWidgets import QLabel

from image_processing.adapters import jobs
from image_processing.app.canvas import ImageCanvas
from image_processing.app.scene_dialog import ModelSwitch, SceneDialog
from image_processing.app.signal_controls import choice, number
from image_processing.lab.segmentation import PALETTE


NAMES = {"energy": "Unión por energía", "edges": "Unión por aristas", "cut": "Corte mínimo 18B",
         "alone": "Sin vecinos 18A"}


class RegionMergingDialog(ModelSwitch, SceneDialog):
    title = "Visión II · Segmentación por unión de regiones"
    brand = "Unión de regiones 18C"
    known_label = "Regiones conocidas"
    detecting = "Uniendo regiones vecinas…"
    # La referencia de 18B usa el mismo recorte.
    largest = 256

    def _controls(self):
        self.noise.setValue(12)
        self.spread = number("Ruido del fondo respecto al de las figuras", 1, 3, 1, 0.5)
        self.spread_label = QLabel("Fondo ×")
        self.size_box = number("Número de clases", 1, 6, 4)
        self.strength = number("Error que se acepta por unidad de frontera", 0, 100000, 5000, 500)
        self.scale = number("Escala k de la unión por aristas", 0, 5000, 50, 50)
        self.minimum = number("Tamaño mínimo por aristas", 1, 1000, 50, 10)
        self.model = choice("Método mostrado", tuple(NAMES.items()))
        # Las referencias de 18A y 18B dependen del número de clases.
        for spin in (self.spread, self.size_box):
            spin.valueChanged.connect(self.calculate)
        for spin in (self.strength, self.scale, self.minimum):
            spin.valueChanged.connect(self.detect)
        self.model.currentIndexChanged.connect(self._show_model)
        return (self._row((*self.input_fields, (self.spread_label, self.spread),
                           ("Clases", self.size_box), ("Ver", self.model))),
                self._row((("Energía · λ", self.strength), ("Aristas · k", self.scale),
                           ("Mínimo", self.minimum))))

    def _canvas(self):
        return ImageCanvas()

    def _fill_side(self, column):
        column.addWidget(QLabel("Comparación", objectName="heading"))
        self.table = QLabel(objectName="note", wordWrap=True)
        column.addWidget(self.table)
        column.addWidget(QLabel("Clases", objectName="heading"))
        self.legend = QLabel(objectName="note", wordWrap=True)
        column.addWidget(self.legend)

    def calculate(self):
        super().calculate()
        for widget in (self.spread_label, self.spread):
            widget.setVisible(self.known)

    def _field_job(self):
        return jobs.region_merging_field, (self.image, self.channel.currentData(),
                                           self.scene.currentData(), self.noise.value(),
                                           self.spread.value(), self.size_box.value())

    def _detection_job(self):
        return jobs.region_merging, (self.field, self.strength.value(), self.scale.value(),
                                     self.minimum.value())

    def _views(self):
        r = self.estimate
        return (("Entrada", self.field.plane),
                (f"Regiones · {NAMES[self.model.currentData()]}", r.region_view),
                ("Clases", r.estimate.class_view),
                ("Aciertos y errores" if self.known else "Un tono por clase",
                 r.estimate.detail_view))

    def _show_result(self):
        lines = []
        for name, title in NAMES.items():
            r = self.data.estimates[name]
            line = f"{title}\n{len(r.sizes)} regiones"
            if self.known:
                line += (f"   ·   IoU {sum(r.estimate.scores) / len(r.estimate.scores):.3f}"
                         f"   ·   {r.estimate.wrong} errores")
            lines.append(line)
        if self.known:
            lines.append(f"La escena tiene {self.field.known} regiones")
        self.table.setText("\n".join(lines))
        r, total = self.estimate, self.field.plane.size
        self.legend.setText("<br>".join(
            f"<span style='color:rgb{PALETTE[k]}'>■</span> {100 * r.labels.count(k) / total:.1f} %"
            f"   ·   μ {c.mean:.1f}" for k, c in enumerate(r.estimate.classes)))
        text = (f"{NAMES[self.model.currentData()]}   ·   {len(r.sizes)} regiones   ·   "
                f"La mayor ocupa el {100 * max(r.sizes) / total:.1f} %")
        if r.small:
            text += f"   ·   {r.small} uniones por el tamaño mínimo"
        self.summary.setText(text)
        self.status.setText("La unión agrupa primero los píxeles y después da una clase a cada "
                            "región según su media.")

    def _inspect(self, x, y):
        p, r = y * self.field.plane.shape[1] + x, self.estimate
        region = r.regions[p]
        self.point.setText(f"Píxel   ·   ({x}, {y})")
        self.readout.setText(
            f"Nivel {self.field.plane[y, x]}   ·   Clase {r.labels[p] + 1}\n"
            f"Región {region + 1}   ·   {r.sizes[region]} píxeles   ·   "
            f"media {r.means[region]:.1f}")
