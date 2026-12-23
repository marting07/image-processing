"""Cuadros 6.5 y 6.6. Análisis, umbral e inversa de ocho muestras."""

from PyQt6.QtWidgets import (
    QFormLayout, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget,
)

from image_processing.app.signal_controls import choice, number
from image_processing.app.signal_plot import SignalPlot, legend_text, sample_table
from image_processing.lab.signal_study import Graph
from image_processing.operations.wavelet import (
    TABLE_65_SIGNAL, count_nonzero, haar_analysis, haar_synthesis, signal_rmse,
    threshold_details,
)


def _row(name, values, level):
    # La frontera se mueve en cada paso. Solo la aproximación vuelve a dividirse.
    width = len(values) >> level
    cells = []
    for i, value in enumerate(values):
        text = f"{value:g}"
        if level and i < width:
            text = f'<b style="color:#65e3cc">{text}</b>'
        cells.append(text)
    return (name, *cells)


class SignalExample(QWidget):
    def __init__(self):
        super().__init__()
        body = QHBoxLayout(self)
        body.setSpacing(16)
        side, right = QVBoxLayout(), QVBoxLayout()
        body.addLayout(side, 1)
        body.addLayout(right, 2)
        side.addWidget(QLabel("6.3.1–3  ·  Haar en 1D", objectName="heading"))
        self.ending = choice("Última muestra", ((16, "16 · Cuadro 6.5"), (10, "10 · Enunciado")))
        self.levels = number("Niveles", 1, 3, 3)
        self.threshold = number("Umbral T", 0, 16, 0, 0.25)
        form = QFormLayout()
        form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)
        form.addRow("Última muestra", self.ending)
        form.addRow("Niveles", self.levels)
        form.addRow("Umbral T", self.threshold)
        side.addLayout(form)
        presets = QHBoxLayout()
        for value in (0, 4, 9):
            button = QPushButton(f"T = {value}")
            button.setAutoDefault(False)
            button.clicked.connect(lambda checked, t=value: self.threshold.setValue(t))
            presets.addWidget(button)
        side.addLayout(presets)
        side.addStretch()
        for title, text in (
            ("Análisis", "De cada par (a, b) se obtiene la media A = (a + b)/2 y el "
             "detalle D = (a − b)/2. Solo las medias en verde pasan al siguiente nivel."),
            ("Umbral", "Se anulan los detalles con |D| ≤ T. Las medias se conservan."),
            ("Síntesis", "Cada par de media y detalle recupera dos muestras (A + D, A − D)."),
        ):
            side.addWidget(QLabel(title, objectName="heading"))
            label = QLabel(text)
            label.setWordWrap(True)
            side.addWidget(label)
        side.addStretch()
        self.metrics = QLabel(objectName="note")
        side.addWidget(self.metrics)

        self.order = QLabel(objectName="heading")
        right.addWidget(self.order)
        self.table = QLabel()
        self.table.setStyleSheet("background:#111922; border-radius:6px; padding:4px")
        right.addWidget(self.table)
        self.legend = QLabel()
        right.addWidget(self.legend)
        self.plot = SignalPlot()
        right.addWidget(self.plot, 1)
        self.index = 7
        self.plot.sampleSelected.connect(self._select)
        self.ending.currentIndexChanged.connect(self._refresh)
        self.levels.valueChanged.connect(self._refresh)
        self.threshold.valueChanged.connect(self._refresh)
        self._refresh()

    def _refresh(self):
        samples = (*TABLE_65_SIGNAL[:-1], self.ending.currentData())
        levels, threshold = self.levels.value(), self.threshold.value()
        analysis = haar_analysis(samples, levels)
        filtered = threshold_details(analysis[-1], levels, threshold)
        synthesis = haar_synthesis(filtered, levels)
        details = " · ".join(f"D{k}" for k in range(levels, 0, -1))
        self.order.setText(f"Coeficientes del nivel {levels}    A{levels} · {details}")
        rows = [_row("Entrada", samples, 0)]
        for k, values in enumerate(analysis, 1):
            rows.append(_row(f"Análisis {k}", values, k))
        active = f"T = {threshold:g}"
        rows.append(_row(active, filtered, levels))
        for k, values in zip(range(levels, 0, -1), synthesis):
            rows.append(_row(f"Inversa {k}", values, k - 1))
        axis = tuple(range(len(samples)))
        self.table.setText(sample_table(("Paso", *axis), rows, active))
        self.metrics.setText(
            f"No nulos  {count_nonzero(analysis[-1])} → {count_nonzero(filtered)} de {len(samples)}"
            f"\nRMSE  {signal_rmse(samples, synthesis[-1]):.6g}"
        )
        self.graph = Graph(axis, ("Entrada", "Reconstrucción"), (samples, synthesis[-1]))
        self.plot.set_series(axis, self.graph.series, "Muestra n", stems=True)
        self._select(self.index)

    def _select(self, index):
        self.index = index
        self.plot.set_selected(index)
        self.legend.setText(f"n = {index} &nbsp; {legend_text(self.graph, index)}")
