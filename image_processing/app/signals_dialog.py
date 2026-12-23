"""Visor de perfiles y prácticas de señales y sistemas."""

from PyQt6.QtCore import QSignalBlocker, Qt
from PyQt6.QtWidgets import (
    QDialog, QHBoxLayout, QLabel, QPushButton, QSlider, QStackedWidget, QVBoxLayout,
)

from image_processing.app.signal_controls import ProfileControls, SystemControls, WaveControls, choice
from image_processing.app.signal_plot import COLORS, SignalPlot


class SignalsDialog(QDialog):
    def __init__(self, image, source, x, y, channel, parent):
        super().__init__(parent)
        self.setWindowTitle("Señales y sistemas · 7B")
        self.resize(1160, 740)
        self.setMinimumSize(870, 620)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 14, 18, 14)
        layout.setSpacing(12)
        header = QHBoxLayout()
        header.addWidget(QLabel("Señales y sistemas", objectName="brand"))
        self.mode = choice("Práctica 7B", (("profile", "Perfil de imagen"),
                                         ("wave", "Señales básicas"), ("system", "Sistemas")))
        header.addWidget(self.mode)
        header.addStretch()
        self.formula = QLabel(objectName="heading")
        header.addWidget(self.formula)
        layout.addLayout(header)
        body = QHBoxLayout()
        body.setSpacing(18)
        layout.addLayout(body, 1)
        self.controls = QStackedWidget()
        self.profile = ProfileControls(image, source, x, y, channel)
        self.wave = WaveControls()
        self.system = SystemControls()
        for panel in (self.profile, self.wave, self.system):
            self.controls.addWidget(panel)
            panel.changed.connect(self._refresh)
        for panel in (self.wave, self.system):
            panel.samples = QLabel()
            panel.samples.setStyleSheet("background:#111922; border-radius:6px; padding:7px")
            panel.layout().insertWidget(panel.layout().count() - 1, panel.samples)
        self.controls.setMinimumWidth(305)
        self.controls.setMaximumWidth(400)
        body.addWidget(self.controls, 1)
        charts = QVBoxLayout()
        body.addLayout(charts, 2)
        self.top = SignalPlot()
        self.bottom = SignalPlot()
        self.titles = []
        self.legends = []
        for chart in (self.top, self.bottom):
            row = QHBoxLayout()
            title = QLabel(objectName="heading")
            legend = QLabel()
            self.titles.append(title)
            self.legends.append(legend)
            row.addWidget(title)
            row.addStretch()
            row.addWidget(legend)
            charts.addLayout(row)
            charts.addWidget(chart, 1)
        inspect = QHBoxLayout()
        self.index = QLabel(objectName="value")
        self.slider = QSlider(Qt.Orientation.Horizontal)
        self.slider.setAccessibleName("Muestra seleccionada")
        inspect.addWidget(self.index)
        inspect.addWidget(self.slider, 1)
        charts.addLayout(inspect)
        self.detail = QLabel(objectName="note")
        self.detail.setWordWrap(True)
        charts.addWidget(self.detail)
        footer = QHBoxLayout()
        footer.addWidget(QLabel("Selecciona una muestra en cualquiera de las gráficas. "
                                "El análisis conserva la imagen y la cadena.", objectName="muted"), 1)
        close = QPushButton("Volver")
        close.clicked.connect(self.reject)
        footer.addWidget(close)
        layout.addLayout(footer)
        for button in self.findChildren(QPushButton):
            button.setAutoDefault(False)
        self.mode.currentIndexChanged.connect(self._refresh)
        self.slider.valueChanged.connect(self._select)
        self.top.sampleSelected.connect(lambda i: self._select(round(i / self.data.stride)))
        self.bottom.sampleSelected.connect(self._select)
        self._refresh()

    def _refresh(self):
        self.controls.setCurrentIndex(self.mode.currentIndex())
        panel = self.controls.currentWidget()
        self.data, selected = panel.build()
        self.formula.setText(self.data.formula)
        self.detail.setText(self.data.detail)
        self.titles[0].setText(panel.title)
        self.titles[1].setText("Muestras" if panel is self.wave else "Salida")
        for chart, graph in ((self.top, self.data.source), (self.bottom, self.data.result)):
            chart.set_series(graph.axis, graph.series, graph.unit,
                             stems=graph.unit == "n" and len(graph.axis) <= 201)
        with QSignalBlocker(self.slider):
            self.slider.setRange(0, len(self.data.result.axis) - 1)
        self._select(selected)

    def _select(self, i):
        with QSignalBlocker(self.slider):
            self.slider.setValue(i)
        j = i * self.data.stride
        self.top.set_selected(j)
        self.bottom.set_selected(i)
        caption = f"n = {self.data.result.axis[i]}"
        if self.controls.currentWidget() is self.profile:
            self.profile.select(i)
            caption += f"    ·    ({self.profile.x.value()}, {self.profile.y.value()})"
        elif self.controls.currentWidget() is self.wave:
            caption += f"    ·    t = {self.data.source.axis[j]:.6g} s"
        if self.controls.currentWidget() is not self.profile:
            self._neighborhood(i)
        self.index.setText(caption)
        for label, graph, position in zip(self.legends, (self.data.source, self.data.result), (j, i)):
            values = []
            for name, series, color in zip(graph.names, graph.series, COLORS):
                values.append(f'<span style="color:{color}">● &nbsp;{name} &nbsp;<b>{series[position]:.6g}</b></span>')
            label.setText("&nbsp; &nbsp; ".join(values))

    def _neighborhood(self, index):
        graph = self.data.result
        start = max(0, min(index - 2, len(graph.axis) - 5))
        labels = ("n", *graph.names)
        rows = ["<tr>" + "".join(f"<th>{name}</th>" for name in labels) + "</tr>"]
        for i in range(start, min(start + 5, len(graph.axis))):
            bg = ' bgcolor="#23504e"' if i == index else ""
            cells = (graph.axis[i], *(trace[i] for trace in graph.series))
            rows.append(f"<tr{bg}>" + "".join(
                f'<td align="center">{v:.5g}</td>' for v in cells) + "</tr>")
        table = '<table width="100%" cellspacing="2" cellpadding="3">' + "".join(rows) + "</table>"
        self.controls.currentWidget().samples.setText(table)
