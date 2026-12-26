"""Segmentación en varias clases por valles, Otsu y mezcla de gaussianas."""

from math import exp, log1p, pi, sqrt

from PyQt6.QtCore import QPointF, Qt
from PyQt6.QtGui import QColor, QPainter, QPen
from PyQt6.QtWidgets import QCheckBox, QLabel, QPushButton

from image_processing.adapters import jobs
from image_processing.app.canvas import ImageCanvas
from image_processing.app.graph_cut import GraphCutDialog
from image_processing.app.histogram import HistogramView
from image_processing.app.region_merging import RegionMergingDialog
from image_processing.app.scene_dialog import ModelSwitch, SceneDialog
from image_processing.app.signal_controls import choice, number
from image_processing.lab.segmentation import PALETTE


NAMES = {"mixture": "Mezcla de gaussianas", "otsu": "Otsu multiclase", "valleys": "Valles",
         "ideal": "Parámetros verdaderos"}


class ClassHistogram(HistogramView):
    """Conteos con la clase de cada nivel en una franja y las curvas del método."""

    def __init__(self):
        super().__init__()
        self.setFixedHeight(190)
        self.table, self.curves = (), ()

    def show_classes(self, table, curves):
        """curves contiene (color, valores), con un conteo esperado por nivel."""
        self.table, self.curves = tuple(table), tuple(curves)
        self.update()

    def _height(self, value, plot):
        ratio = log1p(value) / log1p(self._peak) if self._log else value / self._peak
        return min(1.0, ratio) * (plot.height() - 1)

    def paintEvent(self, event):
        super().paintEvent(event)
        if not self._series or not self.table:
            return
        plot, painter = self._plot(), QPainter(self)
        width = plot.width() / 256
        for v, kind in enumerate(self.table):
            left = plot.left() + v * plot.width() // 256
            right = plot.left() + (v + 1) * plot.width() // 256
            painter.fillRect(left, plot.top() - 5, right - left, 4, QColor(*PALETTE[kind]))
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        for color, values in self.curves:
            painter.setPen(QPen(QColor(*color), 1.6))
            painter.drawPolyline([QPointF(plot.left() + (v + .5) * width,
                                          plot.bottom() - self._height(value, plot))
                                  for v, value in enumerate(values)])
        painter.setPen(QPen(QColor("#e4ebf5"), 1, Qt.PenStyle.DashLine))
        for v in range(1, 256):
            if self.table[v] != self.table[v - 1]:
                x = plot.left() + v * width
                painter.drawLine(QPointF(x, plot.top()), QPointF(x, plot.bottom()))


class ClassesDialog(ModelSwitch, SceneDialog):
    title = "Visión II · Segmentación por histogramas"
    brand = "Histogramas 18A"
    known_label = "Regiones conocidas"
    detecting = "Repartiendo los niveles en clases…"

    def _header(self):
        head = super()._header()
        self.cut = QPushButton("Corte mínimo 18B…")
        self.merge = QPushButton("Unión de regiones 18C…")
        for button, practice in ((self.cut, GraphCutDialog), (self.merge, RegionMergingDialog)):
            button.setAutoDefault(False)
            button.clicked.connect(lambda checked, kind=practice: self._open_practice(kind))
            # Antes de los tres botones de zoom.
            head.insertWidget(head.count() - 3, button)
        return head

    def _share(self, study):
        study.spread.setValue(self.spread.value())
        study.size_box.setValue(self.size_box.value())

    def _controls(self):
        self.noise.setValue(12)
        self.spread = number("Ruido del fondo respecto al de las figuras", 1, 3, 1, 0.5)
        self.spread_label = QLabel("Fondo ×")
        self.size_box = number("Número de clases", 1, 6, 4)
        self.limit = number("Máximo de iteraciones EM", 1, 1000, 300, 50)
        self.model = choice("Método mostrado", tuple(NAMES.items()))
        self.logarithmic = QCheckBox("Escala logarítmica")
        self.spread.valueChanged.connect(self.calculate)
        for spin in (self.size_box, self.limit):
            spin.valueChanged.connect(self.detect)
        self.model.currentIndexChanged.connect(self._show_model)
        self.logarithmic.toggled.connect(lambda active: self.histogram.set_logarithmic(active))
        row = self._row((*self.input_fields, (self.spread_label, self.spread),
                         ("Clases", self.size_box), ("Iteraciones EM", self.limit),
                         ("Ver", self.model)))
        row.insertWidget(row.count() - 1, self.logarithmic)
        return (row,)

    def _canvas(self):
        return ImageCanvas()

    def _fill_side(self, column):
        self.histogram_title = QLabel(objectName="heading")
        column.addWidget(self.histogram_title)
        self.histogram = ClassHistogram()
        column.addWidget(self.histogram)
        self.table = QLabel(objectName="note", wordWrap=True)
        column.addWidget(self.table)
        self.criteria = QLabel(objectName="muted", wordWrap=True)
        column.addWidget(self.criteria)

    def calculate(self):
        super().calculate()
        for widget in (self.spread_label, self.spread):
            widget.setVisible(self.known)

    def _sync_controls(self):
        """Los parámetros verdaderos solo existen en la escena."""
        place = self.model.findData("ideal")
        if self.known and place < 0:
            self.model.addItem(NAMES["ideal"], "ideal")
        elif not self.known and place >= 0:
            if self.model.currentIndex() == place:
                self.model.setCurrentIndex(0)
            self.model.removeItem(place)

    def _field_job(self):
        return jobs.histogram_class_field, (self.image, self.channel.currentData(),
                                            self.scene.currentData(), self.noise.value(),
                                            self.spread.value())

    def _detection_job(self):
        return jobs.histogram_classes, (self.field, self.size_box.value(), self.limit.value())

    def _views(self):
        name, e = NAMES[self.model.currentData()], self.estimate
        return (("Entrada", self.field.plane), (f"Clases · {name}", e.class_view),
                ("Aciertos y errores" if self.known else "Un tono por clase", e.detail_view),
                ("Duda de la mezcla · Blanco si dos clases empatan", self.data.doubt_view))

    def _curves(self):
        name, total = self.model.currentData(), sum(self.field.counts)
        if name == "valleys":
            return [((255, 176, 87), self.data.valleys.smoothed)]
        if name == "otsu":
            return []
        return [(PALETTE[k], [total * c.weight / (c.deviation * sqrt(2 * pi))
                              * exp(-((v - c.mean) / c.deviation) ** 2 / 2) for v in range(256)])
                for k, c in enumerate(self.estimate.classes)]

    def _show_result(self):
        d, e, name = self.data, self.estimate, self.model.currentData()
        self.histogram_title.setText(f"Histograma · {NAMES[name]}")
        self.histogram.set_counts((self.field.counts,), "gray")
        self.histogram.show_classes(e.table, self._curves())
        lines = [f"<span style='color:rgb{PALETTE[k]}'>■</span> {100 * c.weight:.1f} %   ·   "
                 f"μ {c.mean:.1f}   ·   σ {c.deviation:.1f}" for k, c in enumerate(e.classes)]
        if name == "valleys":
            lines.append(f"{len(d.valleys.modes)} modos tras {d.valleys.passes} pasadas")
        elif name == "otsu":
            lines.append(f"Separabilidad η = {d.separability:.3f}")
        elif name == "mixture":
            state = "" if d.fit.converged else ", sin converger"
            lines.append(f"{len(d.fit.history) - 1} iteraciones{state}")
        self.table.setText("<br>".join(lines))
        best = min(d.criteria)
        chosen = d.criteria.index(best) + 1
        self.criteria.setText("BIC sobre el mínimo, de una clase en adelante\n" + "   ·   ".join(
            f"{value - best:.0f}" for value in d.criteria) + f"\nEl menor es K = {chosen}")
        if self.known:
            self.summary.setText("   ·   ".join(
                f"{NAMES[key]}  IoU {sum(other.scores) / len(other.scores):.3f}"
                for key, other in d.estimates.items()) + "\nIoU por clase en la vista   ·   "
                + "   ·   ".join(f"{v:.3f}" for v in e.scores)
                + f"   ·   {e.wrong} píxeles equivocados")
            self.status.setText("Rosa · Píxel equivocado. Los parámetros verdaderos dan el límite "
                                "esperado al mirar solo el nivel.")
        else:
            self.summary.setText(f"{len(e.classes)} clases con {NAMES[name]}   ·   "
                                 f"El BIC menor corresponde a {chosen}")
            self.status.setText("El histograma no conoce la posición. Dos objetos del mismo tono "
                                "quedan en la misma clase.")

    def _inspect(self, x, y):
        value = int(self.field.plane[y, x])
        self.point.setText(f"Píxel   ·   ({x}, {y})")
        text = f"Nivel {value}   ·   Clase {self.estimate.table[value] + 1}"
        text += f"\nDuda de la mezcla {100 * self.data.doubt[value]:.1f} %"
        if self.known:
            kind = int(self.field.truth[y, x])
            text += f"\nClase conocida con media {self.field.real[kind].mean}"
        self.readout.setText(text)
