"""Práctica interactiva de bandas con señales de hasta 128 muestras."""

from PyQt6.QtCore import QSignalBlocker
from PyQt6.QtWidgets import (
    QFormLayout, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget,
)

from image_processing.app.signal_controls import choice, number
from image_processing.app.signal_plot import SignalPlot, legend_text
from image_processing.lab.band_signals import example, study


class BandSignals(QWidget):
    def __init__(self):
        super().__init__()
        body = QHBoxLayout(self)
        body.setSpacing(16)
        side, plots = QVBoxLayout(), QVBoxLayout()
        body.addLayout(side, 1)
        body.addLayout(plots, 2)
        side.addWidget(QLabel("Sintonizar la banda", objectName="heading"))
        self.case = choice("Ejemplo de bandas", (
            ("mix", "7.4 y 7.8 · Tres tonos"),
            ("gaussian", "7.4.1 · Seno con ruido"),
            ("tuning", "7.7.1 · Recuperar 100 Hz"),
        ))
        side.addWidget(self.case)
        self.rate = choice("Muestreo", ((800, "800 Hz"), (1600, "1600 Hz")))
        self.center = number("Centro en bins", 0, 64, 12, 0.25)
        self.center.setDecimals(6)
        self.sigma = number("Desviación en bins", 0.05, 32, 0.5, 0.25)
        self.form = QFormLayout()
        self.form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)
        self.form.addRow("Muestreo", self.rate)
        self.form.addRow("Centro μ · bins", self.center)
        self.form.addRow("Ancho σ · bins", self.sigma)
        side.addLayout(self.form)
        self.reset = QPushButton("Sintonizar el tono de referencia")
        self.reset.setAutoDefault(False)
        side.addWidget(self.reset)
        self.info = QLabel()
        self.metrics = QLabel(objectName="note")
        self.tip = QLabel()
        for label in (self.info, self.metrics, self.tip):
            side.addSpacing(6)
            label.setWordWrap(True)
            side.addWidget(label)
        side.addStretch()
        self.time, self.frequency = SignalPlot(), SignalPlot()
        self.time_label, self.frequency_label = QLabel(), QLabel()
        for title, label, plot in (
            ("Separación de la señal", self.time_label, self.time),
            ("Espectro de entrada y ganancias", self.frequency_label, self.frequency),
        ):
            plots.addWidget(QLabel(title, objectName="heading"))
            label.setWordWrap(True)
            plots.addWidget(label)
            plots.addWidget(plot, 1)
        self.time.sampleSelected.connect(self._sample)
        self.frequency.sampleSelected.connect(self._bin)
        self.case.currentIndexChanged.connect(self._load)
        self.rate.currentIndexChanged.connect(self._load)
        self.reset.clicked.connect(self._load)
        self.center.valueChanged.connect(self._refresh)
        self.sigma.valueChanged.connect(self._refresh)
        self._load()

    def _load(self):
        case = self.case.currentData()
        self.form.setRowVisible(self.rate, case == "tuning")
        self.source = example(case, self.rate.currentData())
        n = len(self.source.samples)
        with QSignalBlocker(self.center), QSignalBlocker(self.sigma):
            self.center.setMaximum(n / 2)
            self.center.setValue(self.source.target)
            self.sigma.setValue(0.5)
        self.info.setText(
            f"{self.source.label}\nN = {n}   ·   fs = {self.source.rate} Hz\n"
            f"Tono de referencia · {self.source.frequency:.6g} Hz\n"
            f"k = N f / fs = {self.source.target:.6g}"
        )
        self.tip.setText({
            "mix": "Inspecciona 4, 12 y 24 en la gráfica inferior. El rechazo conserva "
                   "los tonos donde H vale cero.",
            "gaussian": "Desplaza μ dos bins o prueba σ = 2. Compara el RMSE con el "
                        "del ajuste inicial sobre el mismo ruido.",
            "tuning": "Al duplicar el muestreo se reduce a la mitad el índice del tono. "
                      "Prueba el centro anterior con el nuevo muestreo.",
        }[case])
        self.sample_index = 1
        self.bin_index = n // 2 + round(self.source.target)
        self._refresh()

    def _refresh(self):
        center = self.center.value()
        if center == round(self.source.target, self.center.decimals()):
            center = self.source.target
        self.signal, self.response, before, after, error = study(
            self.source, center, self.sigma.value()
        )
        self.time.set_series(self.signal.axis, self.signal.series, "Muestra n")
        self.frequency.set_series(self.response.axis, self.response.series, "Índice k de la DFT")
        self._sample(self.sample_index)
        self._bin(self.bin_index)
        self.metrics.setText(
            "RMSE frente al tono limpio\n"
            f"Entrada {before:.5g}   ·   Paso {after:.5g}\n"
            f"Error máx. al sumar paso y rechazo\n{error:.3g}"
        )

    def _sample(self, index):
        self.sample_index = index
        self.time.set_selected(index)
        self.time_label.setText(f"n = {index} &nbsp; {legend_text(self.signal, index)}")

    def _bin(self, index):
        self.bin_index = index
        self.frequency.set_selected(index)
        k = self.response.axis[index]
        hz = k * self.source.rate / len(self.source.samples)
        self.frequency_label.setText(
            f"k = {k} · {hz:g} Hz &nbsp; {legend_text(self.response, index)}"
        )
