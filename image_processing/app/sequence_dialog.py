"""Inspección 7C sobre una copia lógica del tramo seleccionado en Señales."""

from PyQt6.QtCore import QSignalBlocker, Qt
from PyQt6.QtWidgets import (
    QDialog, QHBoxLayout, QLabel, QPushButton, QSlider, QVBoxLayout, QWidget,
)

from image_processing.app.signal_controls import ProfileCanvas, choice, number
from image_processing.app.signal_plot import SignalPlot, legend_text, neighborhood_text, sample_table
from image_processing.lab.kernels import METHODS
from image_processing.lab.sequence_study import causal, sliding, tone

RAMP = (0, 1, 2, 3, 4)
KERNELS = {
    "asymmetric": (1, 2, 3),
    "edge": (1, -1),
    "average": (0.5, 0.5),
    "ramp": RAMP,
    "delay": (0, 1),
}


def _address(term):
    if term.source is None:
        return f"{term.index} → ∅"
    if term.index != term.source:
        return f"{term.index} → {term.source}"
    return str(term.index)


class SequenceDialog(QDialog):
    def __init__(self, profile, values, selected, parent):
        super().__init__(parent)
        self.setWindowTitle("Correlación y convolución · 7C")
        self.resize(1170, 750)
        self.setMinimumSize(890, 640)
        self.profile, self.values, self.anchor = profile, values, selected
        self.n = None
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(10)
        header = QHBoxLayout()
        header.addWidget(QLabel("Sumas 1D", objectName="brand"))
        self.scene = choice("Entrada", (
            ("profile", "Perfil de imagen"), ("ramp", "Plantilla repetida"),
            ("impulse", "Impulso"), ("causal", "Exponenciales causales"),
            ("tone", "Exponencial compleja"),
        ))
        header.addWidget(self.scene)
        self.method = choice("Operación", METHODS.items())
        self.support = choice("Soporte", (("full", "Completo"), ("same", "Recortado"),
                                          ("periodic", "Periódico")))
        header.addWidget(self.method)
        header.addWidget(self.support)
        header.addStretch()
        self.formula = QLabel(objectName="heading")
        header.addWidget(self.formula)
        layout.addLayout(header)
        body = QHBoxLayout()
        body.setSpacing(16)
        layout.addLayout(body, 1)
        panel = QWidget()
        panel.setMinimumWidth(302)
        panel.setMaximumWidth(395)
        left = QVBoxLayout(panel)
        left.setContentsMargins(0, 0, 0, 0)
        body.addWidget(panel, 1)
        self.span = choice("Región del perfil", ((33, "Hasta 33 muestras"), (None, "Tramo completo")))
        left.addWidget(self.span)
        self.caption = QLabel(objectName="muted")
        left.addWidget(self.caption)
        self.canvas = ProfileCanvas()
        self.canvas.set_image(profile.frame)
        self.canvas.setMinimumHeight(105)
        self.canvas.pixelSelected.connect(self._pixel)
        left.addWidget(self.canvas, 1)
        self.kernel = choice("Núcleo h", (
            ("asymmetric", "Asimétrico · 1, 2, 3"), ("edge", "Diferencia · 1, −1"),
            ("average", "Media · ½, ½"), ("ramp", "Rampa · 0, 1, 2, 3, 4"),
            ("delay", "Retardo · 0, 1"), ("custom", "Tres pesos editables"),
        ))
        left.addWidget(self.kernel)
        self.custom = QWidget()
        weights = QHBoxLayout(self.custom)
        weights.setContentsMargins(0, 0, 0, 0)
        self.weights = [number(f"h[{k}]", -99, 99, k+1) for k in range(3)]
        for control in self.weights:
            weights.addWidget(control, 1)
        left.addWidget(self.custom)
        self.alpha = number("Base α", -1, 1, 0.5, 0.05)
        self.beta = number("Base β", -1, 1, 0.25, 0.05)
        self.harmonic = number("Armónico", 0, 16, 8)
        for control, prefix in ((self.alpha, "α = "), (self.beta, "β = "), (self.harmonic, "m = ")):
            control.setPrefix(prefix)
            left.addWidget(control)
        self.readout = QLabel(objectName="heading")
        left.addWidget(self.readout)
        self.table = QLabel()
        self.table.setStyleSheet("background:#111922; padding:6px; border-radius:6px")
        left.addWidget(self.table)
        self.explanation = QLabel(objectName="muted")
        self.explanation.setWordWrap(True)
        left.addWidget(self.explanation)
        self.spacer = QWidget()
        left.addWidget(self.spacer, 1)
        charts = QVBoxLayout()
        body.addLayout(charts, 2)
        self.top, self.bottom = SignalPlot(), SignalPlot()
        self.legends = []
        for title, chart in (("Entrada", self.top), ("Salida", self.bottom)):
            row = QHBoxLayout()
            legend = QLabel()
            self.legends.append(legend)
            row.addWidget(QLabel(title, objectName="heading"))
            row.addStretch()
            row.addWidget(legend)
            charts.addLayout(row)
            charts.addWidget(chart, 1)
        controls = QHBoxLayout()
        self.index = QLabel(objectName="value")
        controls.addWidget(self.index)
        self.slider = QSlider(Qt.Orientation.Horizontal)
        self.slider.setAccessibleName("Índice de salida n")
        controls.addWidget(self.slider, 1)
        self.peak = QPushButton("Ir al máximo")
        controls.addWidget(self.peak)
        charts.addLayout(controls)
        self.detail = QLabel(objectName="note")
        self.detail.setWordWrap(True)
        charts.addWidget(self.detail)
        footer = QHBoxLayout()
        footer.addWidget(QLabel("Selecciona o arrastra sobre la salida para inspeccionar cada muestra.",
                                objectName="muted"), 1)
        close = QPushButton("Volver al perfil")
        close.clicked.connect(self.reject)
        footer.addWidget(close)
        layout.addLayout(footer)
        for button in self.findChildren(QPushButton):
            button.setAutoDefault(False)
        self.scene.currentIndexChanged.connect(self._change_scene)
        self.span.currentIndexChanged.connect(self._change_scene)
        for box in (self.kernel, self.method, self.support):
            box.currentIndexChanged.connect(self._refresh)
        for control in (self.alpha, self.beta, self.harmonic, *self.weights):
            control.valueChanged.connect(self._refresh)
        self.slider.valueChanged.connect(self._select)
        self.top.sampleSelected.connect(self._select)
        self.bottom.sampleSelected.connect(lambda i: self._select(self.data.result.axis[i]))
        self.peak.clicked.connect(self._next_peak)
        self._change_scene()

    def _change_scene(self):
        self.n = None
        if self.sender() is self.scene:
            scene = self.scene.currentData()
            preset = {"ramp": "ramp", "tone": "average"}.get(scene, "asymmetric")
            with QSignalBlocker(self.kernel), QSignalBlocker(self.method), QSignalBlocker(self.support):
                self.kernel.setCurrentIndex(self.kernel.findData(preset))
                key = "correlation" if scene == "ramp" else "convolution"
                self.method.setCurrentIndex(self.method.findData(key))
                self.support.setCurrentIndex(0)
        self._refresh()

    def _profile(self):
        count = min(len(self.values), self.span.currentData() or len(self.values))
        offset = min(max(0, self.anchor - count//2), len(self.values) - count)
        self.first = self.profile.start + offset
        end = self.first + count - 1
        self.canvas.segment = self.profile.point(self.first), self.profile.point(end)
        self.canvas.update()
        row = self.profile.axis.currentData() == "row"
        line = self.profile.y.value() if row else self.profile.x.value()
        self.caption.setText(f"{self.profile.axis.currentText()} {line} · {self.profile.channel.currentText()}"
                             f" · {'X' if row else 'Y'} {self.first}–{end}")
        return self.values[offset:offset+count], self.anchor - offset

    def _refresh(self):
        scene = self.scene.currentData()
        basic = scene in ("profile", "impulse", "ramp")
        for widget in (self.method, self.support, self.peak):
            widget.setVisible(basic)
        self.spacer.setVisible(scene != "profile")
        for widget in (self.span, self.canvas):
            widget.setVisible(scene == "profile")
        self.kernel.setVisible(scene != "causal")
        self.custom.setVisible(scene != "causal" and self.kernel.currentData() == "custom")
        self.alpha.setVisible(scene == "causal")
        self.beta.setVisible(scene == "causal")
        self.harmonic.setVisible(scene == "tone")
        h = KERNELS.get(self.kernel.currentData(), tuple(box.value() for box in self.weights))
        initial = 1
        if scene == "causal":
            self.data = causal(self.alpha.value(), self.beta.value())
            self.caption.setText("x[n] = αⁿ   ·   h[n] = βⁿ   ·   n ≥ 0")
            self.explanation.setText("Se comparan la suma de n + 1 productos y la expresión cerrada. "
                                     "Para bases iguales se usa el límite de la fórmula.")
        elif scene == "tone":
            self.data = tone(h, self.harmonic.value())
            self.caption.setText("Convolución periódica   ·   ω = 2πm/32")
            self.explanation.setText("La razón entre salida y entrada es H(ω). "
                                     "Si la ganancia se anula, la fase queda indefinida.")
        else:
            if scene == "profile":
                values, initial = self._profile()
            elif scene == "impulse":
                values, initial = (0,) * 6 + (1,) + (0,) * 6, 6
                self.caption.setText("Impulso unitario en n = 6")
            else:
                values, initial = RAMP * 5, 0
                self.caption.setText("Cinco repeticiones de (0, 1, 2, 3, 4)")
            self.data = sliding(values, h, self.method.currentData(), self.support.currentData())
            self.peak.setText("Siguiente máximo" if len(self.data.peaks) > 1 else "Ir al máximo")
            self.explanation.setText("Los aros ámbar indican las muestras usadas. "
                                     + ("El índice vuelve al inicio o al final del tramo."
                                        if self.data.mode == "periodic" else "Fuera del tramo se usa cero."))
        graphs = self.data.source, self.data.result
        # Comparar amplitudes en una misma escala evita magnificar los residuos de un cero.
        extent = 0
        if scene == "tone":
            extent = max(abs(v) for graph in graphs for row in graph.series for v in row)
        for plot, graph in zip((self.top, self.bottom), graphs):
            plot.set_series(graph.axis, graph.series, graph.unit,
                            stems=len(graph.axis) <= 201, extent=extent)
        self.formula.setText(self.data.formula)
        self.detail.setText(self.data.detail)
        axis = self.data.result.axis
        with QSignalBlocker(self.slider):
            self.slider.setRange(axis[0], axis[-1])
        self._select(self.n if self.n in axis else initial)

    def _pixel(self, x, y):
        coordinate = x if self.profile.axis.currentData() == "row" else y
        self._select(max(0, min(coordinate - self.first, len(self.data.source.axis)-1)))

    def _next_peak(self):
        peaks = self.data.peaks
        self._select(next((n for n in peaks if n > self.n), peaks[0]))

    def _select(self, n):
        self.n = n
        with QSignalBlocker(self.slider):
            self.slider.setValue(n)
        i = n if 0 <= n < len(self.data.source.axis) else None
        j = n - self.data.result.axis[0]
        self.top.set_selected(i)
        self.bottom.set_selected(j)
        self.legends[0].setText(legend_text(self.data.source, i))
        self.legends[1].setText(legend_text(self.data.result, j))
        self.index.setText(f"n = {n}")
        if self.scene.currentData() == "profile":
            if i is None:
                self.canvas.mark_source(None)
            else:
                self.canvas.select_pixel(*self.profile.point(self.first + i))
        if self.data.kernel:
            products = self.data.products(n)
            self.top.mark_samples(t.source for t in products if t.source is not None)
            self.readout.setText(f"Suma en n = {n}   ·   {self.data.result.series[0][j]:g}")
            rows = [(t.k, _address(t), f"{t.sample:g}", f"{t.weight:g}", f"{t.product:g}")
                    for t in products]
            self.table.setText(sample_table(("k", "Índice", "x", "h", "x × h"), rows))
        else:
            self.readout.setText("Salida alrededor de n = " + str(n))
            self.table.setText(neighborhood_text(self.data.result, j))
