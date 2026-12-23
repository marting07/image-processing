"""Controles breves de probabilidad y condiciones de frontera de la membrana."""

from math import exp

from PyQt6.QtWidgets import (
    QFormLayout, QGridLayout, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget,
)

from image_processing.app.signal_controls import choice, number
from image_processing.app.signal_plot import SignalPlot
from image_processing.operations.membrane_signal import signal_study
from image_processing.operations.probability import bayes, events, gaussian_estimate, log_likelihood


def _legend(names, traces, i):
    colors = ("#65e3cc", "#ffc36a", "#c4a0ff")
    return " &nbsp; ".join(f'<span style="color:{color}">● {name} {trace[i]:.6g}</span>'
                           for name, trace, color in zip(names, traces, colors))


class SignalPanel(QWidget):
    def __init__(self, plane):
        super().__init__()
        self.plane = plane
        layout = QVBoxLayout(self)
        row = QHBoxLayout()
        self.scene = choice("Señal", (("impulse", "Impulso en el extremo · 4 muestras"),
                                       ("row", "Fila de la imagen"),
                                       ("step", "Escalón · 128 muestras")))
        h = plane.shape[0]
        self.row = number("Fila", 0, h-1, h//2)
        row.addWidget(self.scene)
        row.addWidget(QLabel("Fila"))
        row.addWidget(self.row)
        row.addStretch()
        row.addWidget(QLabel("Extremos libres · Thomas     /     Periódica · Fourier", objectName="muted"))
        layout.addLayout(row)
        self.samples, self.response = SignalPlot(), SignalPlot()
        self.sample_text, self.frequency_text = QLabel(), QLabel()
        layout.addWidget(self.samples, 1)
        layout.addWidget(self.sample_text)
        self.residual = QLabel(objectName="note")
        layout.addWidget(self.residual)
        layout.addWidget(QLabel("Ganancia periódica de 128 muestras · Figuras 7.29 y 7.30",
                                objectName="heading"))
        layout.addWidget(self.response, 1)
        layout.addWidget(self.frequency_text)
        self.axis = tuple(range(-64, 64))
        self.references = tuple(self._gain(v) for v in (1, 1000))
        self.samples.sampleSelected.connect(self._sample)
        self.response.sampleSelected.connect(self._frequency)
        self.scene.currentIndexChanged.connect(self._refresh)
        self.row.valueChanged.connect(self._refresh)
        self.set_weight(1)

    @staticmethod
    def _gain(weight):
        gain = signal_study((1,) + (0,) * 127, weight).gain
        return gain[64:] + gain[:64]

    def set_weight(self, weight):
        self.weight = weight
        self._refresh()

    def _refresh(self):
        scene = self.scene.currentData()
        self.row.setEnabled(scene == "row")
        if scene == "row":
            source = tuple(int(v) for v in self.plane[self.row.value()])
        elif scene == "step":
            source = (0,) * 64 + (1,) * 64
        else:
            source = (1, 0, 0, 0)
        self.data = signal_study(source, self.weight)
        self.traces = source, self.data.free, self.data.periodic
        self.samples.set_series(tuple(range(len(source))), self.traces, "Muestra n", selected=0)
        self._sample(0)
        self.residual.setText(f"Residuo máximo   ·   Libre {self.data.free_residual:.3g}   ·   "
                              f"Periódica {self.data.periodic_residual:.3g}")
        self.gains = (*self.references, self._gain(self.weight))
        self.response.set_series(self.axis, self.gains, "Frecuencia k", selected=0)
        self._frequency(0)

    def _sample(self, i):
        self.sample_text.setText(f"n = {i} &nbsp; " +
                                 _legend(("Entrada", "Libre", "Periódica"), self.traces, i))

    def _frequency(self, i):
        self.frequency_text.setText(f"k = {self.axis[i]} &nbsp; " +
                                    _legend(("λ = 1", "λ = 1000", "λ actual"), self.gains, i))


def _prob(value):
    return "indefinida" if value is None else f"{value:.6g}"


class ProbabilityPanel(QWidget):
    def __init__(self):
        super().__init__()
        layout = QHBoxLayout(self)
        left = QVBoxLayout()
        left.addWidget(QLabel("Eventos y regla de Bayes", objectName="heading"))
        presets = QHBoxLayout()
        self.counts = [number(name, 0, 9999, n) for name, n in
                       zip(("A y B", "Solo A", "Solo B", "Ninguno"), (2, 2, 3, 0))]
        for name, values in (("Figura 7.27", (2, 2, 3, 0)), ("Independencia", (1, 1, 1, 1)),
                             ("B vacío", (0, 2, 0, 1))):
            button = QPushButton(name)
            button.setAutoDefault(False)
            button.clicked.connect(lambda checked, v=values: self._preset(v))
            presets.addWidget(button)
        left.addLayout(presets)
        table = QGridLayout()
        for i, label in enumerate(("B", "Fuera de B"), 1):
            table.addWidget(QLabel(label), 0, i)
        for i, label in enumerate(("A", "Fuera de A"), 1):
            table.addWidget(QLabel(label), i, 0)
        for i, spin in enumerate(self.counts):
            table.addWidget(spin, 1 + i//2, 1 + i%2)
            spin.valueChanged.connect(self._events)
        left.addLayout(table)
        self.summary = QLabel(objectName="note", wordWrap=True)
        self.posterior = QLabel(objectName="note", wordWrap=True)
        left.addWidget(self.summary)
        left.addWidget(QLabel("Partición B y su complemento", objectName="heading"))
        left.addWidget(self.posterior)
        left.addStretch()
        layout.addLayout(left, 2)
        right = QVBoxLayout()
        right.addWidget(QLabel("Media común · Observaciones 1, 2 y 6", objectName="heading"))
        self.variance = number("Varianza del ruido", .01, 100, .5, .25)
        self.prior = number("Media previa", -10, 10, 0, .25)
        self.spread = number("Varianza previa", .01, 100, .5, .25)
        form = QFormLayout()
        for name, field in (("Varianza del ruido σ²", self.variance), ("Media previa μ₀", self.prior),
                            ("Varianza previa τ²", self.spread)):
            form.addRow(name, field)
            field.valueChanged.connect(self._estimate)
        right.addLayout(form)
        self.estimates = QLabel(objectName="note", wordWrap=True)
        right.addWidget(self.estimates)
        self.plot = SignalPlot()
        self.plot.sampleSelected.connect(self._read)
        right.addWidget(self.plot, 1)
        self.legend = QLabel()
        right.addWidget(self.legend)
        right.addWidget(QLabel("Cada curva tiene máximo teórico 1. El prior de la imagen "
                                "penaliza diferencias entre vecinos.", wordWrap=True, objectName="muted"))
        layout.addLayout(right, 3)
        self._events()
        self._estimate()

    def _preset(self, values):
        for spin, count in zip(self.counts, values):
            spin.setValue(count)

    def _events(self):
        both, a, b, neither = (spin.value() for spin in self.counts)
        self.result = self.post = None
        try:
            r = events(both, a, b, neither)
        except ValueError as error:
            self.summary.setText(str(error))
            self.posterior.clear()
            return
        self.result = r
        decision = "Independientes" if r.independent else "Dependientes"
        self.summary.setText(f"N = {r.total}    ·    P(A) = {r.a:.6g}    ·    P(B) = {r.b:.6g}\n\n"
                             f"P(A ∩ B) = {r.joint:.6g}    ·    P(A)P(B) = {r.a*r.b:.6g}\n"
                             f"{decision}\n\nP(A | B) = {_prob(r.a_given_b)}\n"
                             f"P(B | A) = {_prob(r.b_given_a)}")
        if not r.a:
            self.posterior.setText("P(A) = 0. La posterior dada A es indefinida.")
            return
        outside = a + neither
        # Un estrato vacío aporta masa cero aunque su condicional sea indefinida.
        priors = (r.b, outside / r.total)
        likelihoods = (r.a_given_b or 0, a / outside if outside else 0)
        self.post = bayes(priors, likelihoods)
        self.posterior.setText(f"P(A | B) = {_prob(r.a_given_b)}\n"
                               f"P(A | fuera de B) = {_prob(a / outside if outside else None)}\n\n"
                               f"P(B | A) = {self.post[0]:.6g}\nP(fuera de B | A) = {self.post[1]:.6g}"
                               f"\nSuma = {self.post[0]+self.post[1]:.6g}")

    def _estimate(self):
        samples = (1, 2, 6)
        var, prior, spread = self.variance.value(), self.prior.value(), self.spread.value()
        self.estimate = gaussian_estimate(samples, var, prior, spread)
        ml, mode = self.estimate
        self.estimates.setText(f"Máxima verosimilitud (ML)   {ml:.6g}    ·    "
                               f"Máximo posterior (MAP)   {mode:.6g}")
        self.axis = tuple(i / 40 for i in range(-400, 401))
        peak = log_likelihood(samples, ml, var)
        likelihood = tuple(exp(log_likelihood(samples, x, var) - peak) for x in self.axis)
        posterior = tuple(exp(-.5 * (x-mode)**2 * (len(samples)/var + 1/spread)) for x in self.axis)
        self.traces = likelihood, posterior
        self.plot.set_series(self.axis, self.traces, "Media candidata", selected=520)
        self._read(520)

    def _read(self, i):
        self.legend.setText(f"μ = {self.axis[i]:g} &nbsp; " +
                            _legend(("Verosimilitud", "Posterior"), self.traces, i))
