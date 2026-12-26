"""Dígitos manuscritos reconocidos por un perceptrón multicapa."""

from PyQt6.QtWidgets import QLabel

from image_processing.adapters import jobs
from image_processing.app.digit_recognition import DigitsDialog, digit_picture
from image_processing.app.shape_plots import LearningPlot
from image_processing.app.signal_controls import choice, number
from image_processing.lab.digit_network import NEURONS, RATES, Settings, contributions
from image_processing.lab.digit_recognition import SIZES


TRAINING, VALIDATION = "#65e3cc", "#ffb057"


def weight_picture(weights):
    """El gris medio es un peso nulo. Claro suma y oscuro resta."""
    top = max(map(abs, weights)) or 1
    return digit_picture([8 + 8 * w / top for w in weights])


class NetworkDialog(DigitsDialog):
    title = "Dígitos manuscritos con una red neuronal"
    brand = "Red neuronal 20B"
    method = "Perceptrón"
    detecting = "Entrenando la red…"
    parts_title = "Dígito elegido y neuronas que más suman"
    job = staticmethod(jobs.digit_network)

    def _controls(self):
        self.trained = None
        self.size_box = choice("Muestras de entrenamiento", tuple((n, str(n)) for n in SIZES))
        self.size_box.setCurrentIndex(SIZES.index(1000))
        self.neurons = choice("Neuronas ocultas", tuple((n, str(n)) for n in NEURONS))
        self.neurons.setCurrentIndex(NEURONS.index(32))
        self.rate = choice("Paso del descenso", tuple((r, f"{r:g}") for r in RATES))
        self.rate.setCurrentIndex(RATES.index(.03))
        self.moved = choice("Muestras de cada época", ((False, "Fijas"), (True, "Desplazadas")))
        for box in (self.size_box, self.neurons, self.rate, self.moved):
            box.currentIndexChanged.connect(self.detect)
        self.shift = number("Columnas que se desplaza la prueba", -2, 2, 0)
        self.shift.valueChanged.connect(self.calculate)
        return (self._row((self.input_fields[0], ("Entrenar con", self.size_box),
                           ("Muestras", self.moved), ("Neuronas", self.neurons),
                           ("Paso", self.rate), ("Desplazar la prueba", self.shift))),)

    def _fill_side(self, column):
        super()._fill_side(column)
        column.addWidget(QLabel("Errores por época", objectName="heading"))
        self.plot = LearningPlot()
        self.plot.setFixedHeight(150)
        column.addWidget(self.plot)
        column.addWidget(QLabel("Verde · Entrenamiento     Naranja · Validación",
                                objectName="muted"))

    @property
    def estimate(self):
        return self.data.estimate

    def _settings(self):
        return Settings(self.size_box.currentData(), self.neurons.currentData(),
                        self.rate.currentData(), self.moved.currentData())

    def _detection_job(self):
        return self.job, (self.field, self._settings(), self.trained)

    def _receive(self, data):
        self.trained = data.trained
        super()._receive(data)

    def _show_result(self):
        t = self.trained
        weights = sum(len(row) for layer in t.network for row in layer)
        if t.best:
            valid = f"{100 * (1 - t.epochs[t.best - 1].validation):.1f} %"
            kept = f"Se conserva la época {t.best} de {len(t.epochs)}"
        else:
            valid, kept = "sin medir", "El paso desbordó los pesos y la red quedó sin entrenar"
        self.table.setText(f"Validación {valid}   ·   Prueba {100 * self.estimate.test:.1f} %\n{kept}")
        self.counts.setText(f"{weights} pesos. Diferencia máxima entre el gradiente "
                            f"escrito a mano y el numérico: {t.gap:.0e}")
        self.plot.show_curves(((TRAINING, [e.training for e in t.epochs]),
                               (VALIDATION, [e.validation for e in t.epochs])) if t.epochs else (),
                              t.best)
        self._show_reading()

    def _parts(self, values, kind):
        """Hasta cuatro tarjetas con lo que más suma a la clase kind."""
        network = self.trained.network
        return [(f"N.º {j + 1}   ·   {value:+.1f}", weight_picture(network.hidden[j][:-1]))
                for value, j in contributions(network, values, kind)[:4]]

    def _inspect(self, x, y):
        place, e = self._digit(x, y), self.estimate
        self.point.setText(f"Píxel   ·   ({x}, {y})")
        self.cards_title.setText(self.parts_title)
        if place is None:
            self.readout.setText("Fuera de los dígitos")
            self.cards.show_cards(())
            return
        digit, found, shares = self.field.digits[place], e.found[place], e.shares[place]
        self.cards.show_cards([(f"Asignado {found}", digit_picture(digit.values)),
                               *self._parts(digit.values, found)])
        lines = [] if digit.kind is None else [f"Verdadero · {digit.kind}"]
        lines.append(f"Asignado · {found}")
        order = sorted(range(len(shares)), key=shares.__getitem__, reverse=True)[:3]
        lines.append("   ".join(f"{k}: {100 * shares[k]:.1f} %" for k in order))
        self.readout.setText("\n".join(lines))
