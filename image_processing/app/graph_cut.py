"""Clases del histograma corregidas con los vecinos por corte mínimo o por ICM."""

from PyQt6.QtWidgets import QLabel

from image_processing.adapters import jobs
from image_processing.app.canvas import ImageCanvas
from image_processing.app.scene_dialog import ModelSwitch, SceneDialog
from image_processing.app.signal_controls import choice, number
from image_processing.lab.segmentation import PALETTE


NAMES = {"cut": "Corte mínimo", "icm": "ICM", "alone": "Sin vecinos 18A"}


class GraphCutDialog(ModelSwitch, SceneDialog):
    title = "Visión II · Segmentación por corte mínimo"
    brand = "Corte mínimo 18B"
    known_label = "Regiones conocidas"
    detecting = "Buscando el corte de menor costo…"
    # Un corte de 512 × 512 tarda unas cuatro veces más.
    largest = 256

    def _controls(self):
        self.noise.setValue(12)
        self.spread = number("Ruido del fondo respecto al de las figuras", 1, 3, 1, 0.5)
        self.spread_label = QLabel("Fondo ×")
        self.size_box = number("Número de clases", 1, 6, 4)
        self.source_box = choice("Parámetros de las clases", (("mixture", "Mezcla 18A"),
                                                              ("real", "Verdaderos")))
        self.source_label = QLabel("Parámetros")
        self.weight = number("Peso λ de cada frontera", 0, 50, 2, 0.5)
        self.contrast = number("Contraste σ en niveles", 0, 100, 0, 5)
        self.contrast.setSpecialValueText("Sin")
        self.connectivity = choice("Vecinos", ((4, "4"), (8, "8")))
        self.model = choice("Método mostrado", tuple(NAMES.items()))
        self.spread.valueChanged.connect(self.calculate)
        for spin in (self.size_box, self.weight, self.contrast):
            spin.valueChanged.connect(self.detect)
        for box in (self.source_box, self.connectivity):
            box.currentIndexChanged.connect(self.detect)
        self.model.currentIndexChanged.connect(self._show_model)
        return (self._row((*self.input_fields, (self.spread_label, self.spread),
                           ("Clases", self.size_box), (self.source_label, self.source_box))),
                self._row((("λ", self.weight), ("Contraste σ", self.contrast),
                           ("Vecinos", self.connectivity), ("Ver", self.model))))

    def _canvas(self):
        return ImageCanvas()

    def _fill_side(self, column):
        column.addWidget(QLabel("Energía de cada método", objectName="heading"))
        self.table = QLabel(objectName="note", wordWrap=True)
        column.addWidget(self.table)
        column.addWidget(QLabel("Clases", objectName="heading"))
        self.legend = QLabel(objectName="note", wordWrap=True)
        column.addWidget(self.legend)

    def calculate(self):
        super().calculate()
        for widget in (self.spread_label, self.spread, self.source_label, self.source_box):
            widget.setVisible(self.known)

    @property
    def real(self):
        return self.known and self.source_box.currentData() == "real"

    def _sync_controls(self):
        # Los parámetros verdaderos ya fijan cuatro clases.
        self.size_box.setEnabled(not self.real)

    def _field_job(self):
        return jobs.histogram_class_field, (self.image, self.channel.currentData(),
                                            self.scene.currentData(), self.noise.value(),
                                            self.spread.value())

    def _detection_job(self):
        return jobs.graph_cut, (self.field, self.size_box.value(),
                                "real" if self.real else "mixture", self.weight.value(),
                                self.contrast.value(), self.connectivity.currentData())

    def _views(self):
        name, r = NAMES[self.model.currentData()], self.estimate
        return (("Entrada", self.field.plane), (f"Clases · {name}", r.estimate.class_view),
                ("Aciertos y errores" if self.known else "Un tono por clase",
                 r.estimate.detail_view),
                ("Píxeles que cambiaron por sus vecinos", r.changed_view))

    def _show_result(self):
        d, lines = self.data, []
        for name, title in NAMES.items():
            r = d.estimates[name]
            lines.append(f"{title}   ·   {r.energy.total:.0f}\n"
                         f"Datos {r.energy.data:.0f}   ·   Frontera {r.energy.boundary:.0f}")
        if d.known is not None:
            lines.append(f"Respuesta conocida   ·   {d.known.total:.0f}")
        self.table.setText("\n".join(lines))
        self.legend.setText("<br>".join(
            f"<span style='color:rgb{PALETTE[k]}'>■</span> {100 * c.weight:.1f} %   ·   "
            f"μ {c.mean:.1f}   ·   σ {c.deviation:.1f}" for k, c in enumerate(d.classes)))
        r, total = self.estimate, self.field.plane.size
        changed = sum(a != b for a, b in zip(r.labels, d.estimates["alone"].labels))
        text = (f"{NAMES[self.model.currentData()]}   ·   {r.steps} pasos   ·   "
                f"{changed} píxeles cambiaron, el {100 * changed / total:.1f} %")
        if self.known:
            text = "   ·   ".join(
                f"{title}  IoU {sum(d.estimates[name].estimate.scores) / 4:.3f}"
                for name, title in NAMES.items()) + "\n" + text
            text += f"   ·   {r.estimate.wrong} píxeles equivocados"
        self.summary.setText(text)
        self.status.setText("Con dos clases el corte da el mínimo exacto. Con más, ninguna expansión "
                            "de una clase puede bajar la energía.")

    def _inspect(self, x, y):
        height, width = self.field.plane.shape
        value, r = int(self.field.plane[y, x]), self.estimate
        self.point.setText(f"Píxel   ·   ({x}, {y})")
        near = [r.labels[(y + j) * width + x + i] + 1 for i, j in ((0, -1), (-1, 0), (1, 0), (0, 1))
                if 0 <= x + i < width and 0 <= y + j < height]
        text = (f"Nivel {value}   ·   Clase {r.labels[y * width + x] + 1}\n"
                "Costo por clase " + "   ".join(f"{c:.1f}" for c in self.data.costs[value])
                + "\nClases vecinas " + ", ".join(map(str, near)))
        self.readout.setText(text)
