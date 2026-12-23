"""Perfiles, extensión par, filtrado y separabilidad del laboratorio 8D."""

from PyQt6.QtWidgets import QHBoxLayout, QLabel, QVBoxLayout, QWidget

from image_processing.adapters.images import to_qimage
from image_processing.app.signal_controls import ProfileCanvas, choice, number
from image_processing.app.signal_plot import SignalPlot, legend_text, neighborhood_text, sample_table
from image_processing.lab import cosine_examples as examples
from image_processing.lab.signal_study import Graph


def _table():
    label = QLabel()
    label.setStyleSheet("background:#111922; border-radius:6px; padding:4px")
    return label


class Examples(QWidget):
    def __init__(self, plane, x, y):
        super().__init__()
        self.plane, self.x, self.y = plane, x, y
        body = QHBoxLayout(self)
        body.setContentsMargins(0, 0, 0, 0)
        body.setSpacing(16)
        side = QVBoxLayout()
        body.addLayout(side, 1)
        self.caption = QLabel(objectName="heading")
        side.addWidget(self.caption)
        types = [(i, f"DCT-{name}") for i, name in enumerate(("I", "II", "III", "IV"), 1)
                 if i > 1 or plane.shape[1] > 1]
        self.kind = choice("Tipo de coseno", types)
        self.kind.setCurrentIndex(self.kind.findData(2))
        self.keep = number("Coeficientes conservados", 0, 64, 16)
        self.keep.setPrefix("Conservar  ")
        self.keep.setSuffix(" de 64")
        self.order = choice("Orden de las pasadas", ((True, "Columnas y después filas"),
                                                     (False, "Filas y después columnas")))
        for field in (self.kind, self.keep, self.order):
            side.addWidget(field)
        self.canvas = ProfileCanvas()
        self.canvas.setMinimumHeight(115)
        self.canvas.set_image(to_qimage(plane))
        self.canvas.pixelSelected.connect(self._point)
        side.addWidget(self.canvas, 1)
        self.description = QLabel(objectName="muted")
        self.info = QLabel(objectName="note")
        for label in (self.description, self.info):
            label.setWordWrap(True)
            side.addWidget(label)
        self.table = _table()
        side.addWidget(self.table)
        self.space = QWidget()
        side.addWidget(self.space, 1)

        right = QVBoxLayout()
        body.addLayout(right, 2)
        self.plots, self.legends, self.matrices = [], [], []
        for _ in range(2):
            legend, plot = QLabel(), SignalPlot()
            legend.setWordWrap(True)
            self.legends.append(legend)
            self.plots.append(plot)
            plot.sampleSelected.connect(self._select)
            right.addWidget(legend)
            right.addWidget(plot, 1)
        for _ in range(3):
            label, table = QLabel(objectName="heading"), _table()
            self.matrices.append((label, table))
            right.addWidget(label)
            right.addWidget(table, 1)

        self.kind.currentIndexChanged.connect(self._refresh)
        self.keep.valueChanged.connect(self._refresh)
        self.order.currentIndexChanged.connect(self._refresh)
        self.show_topic("profile")

    def show_topic(self, key):
        titles = {"profile": "Pulsa para mover el perfil",
                  "odd": "6.1.2 · Extensión y DFT",
                  "noise": "6.2.3 · Filtrado de una señal",
                  "passes": "6.2.4 · DCT-II de 3 × 5"}
        self.caption.setText(titles[key])
        self.topic = key
        self.kind.setVisible(key == "profile")
        self.canvas.setVisible(key == "profile")
        self.space.setVisible(key != "profile")
        self.keep.setVisible(key == "noise")
        self.order.setVisible(key == "passes")
        for widget in (*self.legends, *self.plots, self.table):
            widget.setVisible(key != "passes")
        for title, matrix in self.matrices:
            title.setVisible(key == "passes")
            matrix.setVisible(key == "passes")
        self._refresh()

    def _point(self, x, y):
        self.x, self.y = x, y
        self._refresh()

    def _refresh(self):
        if self.topic == "passes":
            self._passes()
            return
        if self.topic == "profile":
            first, study = examples.profile(self.plane, self.x, self.y, self.kind.currentData())
            last = first + len(study.source.axis) - 1
            self.canvas.segment = ((first, self.y), (last, self.y))
            self.canvas.select_pixel(self.x, self.y)
            index = self.x - first
        elif self.topic == "odd":
            extension, spectrum, study = examples.odd()
            self.table.setText(sample_table(("i", "Extensión[i]", "Re DFT[i]"),
                               [(i, value, f"{spectrum[i].real:.6g}")
                                for i, value in enumerate(extension)]))
            index = 0
        else:
            study = examples.noise(self.keep.value())
            index = min(self.keep.value(), 63)
        self.description.setText(study.formula)
        self.info.setText(study.detail)
        self.graphs = study.source, study.result
        for graph, plot in zip(self.graphs, self.plots):
            title = "Muestra n" if graph.unit == "n" else "Frecuencia k"
            plot.set_series(graph.axis, graph.series, title, stems=graph.unit == "k")
        self._select(index)

    def _select(self, index):
        for graph, plot, legend in zip(self.graphs, self.plots, self.legends):
            plot.set_selected(index)
            legend.setText(f"{graph.unit} = {index} &nbsp; {legend_text(graph, index)}")
        if self.topic != "odd":
            source, result = self.graphs
            graph = Graph(source.axis, ("Entrada", "Salida", "C[k]"),
                          (source.series[-2], source.series[-1], result.series[0]))
            self.table.setText(neighborhood_text(graph, index))

    def _passes(self):
        columns = self.order.currentData()
        data, difference, error = examples.rectangular(columns)
        self.description.setText("Cada pasada transforma un eje. Cambia el orden y compara "
                                 "la matriz intermedia y el resultado con la suma doble. "
                                 "Los valores se muestran con cuatro decimales.")
        self.info.setText(f"Error máximo frente a la suma doble  {difference:.3e}\n"
                          f"Error de reconstrucción  {error:.3e}")
        titles = ("Entrada P[y,x]", "Columnas M[v,x]" if columns else "Filas R[y,u]",
                  "Coeficientes C[v,u]")
        for (label, table), values, title in zip(self.matrices, data, titles):
            label.setText(title)
            rows = [(i, *(f"{v:z.4f}" for v in row)) for i, row in enumerate(values)]
            table.setText(sample_table(("↓ / →", *range(values.shape[1])), rows))
