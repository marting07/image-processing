"""Dígitos manuscritos reconocidos por una red convolucional pequeña."""

from image_processing.adapters import jobs
from image_processing.app.digit_network import NetworkDialog, weight_picture
from image_processing.app.digit_recognition import digit_picture
from image_processing.app.signal_controls import choice, number
from image_processing.lab.digit_convolution import (
    FILTERS, TALL, WIDTHS, Settings, contributions, response_map,
)
from image_processing.lab.digit_recognition import GRID, SIZES


class ConvolutionDialog(NetworkDialog):
    title = "Dígitos manuscritos con una red convolucional"
    brand = "Red convolucional 20C"
    method = "Red convolucional"
    parts_title = "Dígito elegido, filtros que más suman y su respuesta"
    job = staticmethod(jobs.digit_convolution)

    def _controls(self):
        self.trained = None
        self.size_box = choice("Muestras de entrenamiento", tuple((n, str(n)) for n in SIZES))
        self.size_box.setCurrentIndex(SIZES.index(1000))
        self.moved = choice("Muestras de cada época", ((False, "Fijas"), (True, "Desplazadas")))
        self.filters = choice("Número de filtros", tuple((n, str(n)) for n in FILTERS))
        self.filters.setCurrentIndex(FILTERS.index(16))
        self.width_box = choice("Zona de cada máximo", tuple(
            (n, f"{TALL} × {n}" if n < GRID else "Todo el ancho") for n in WIDTHS))
        self.width_box.setCurrentIndex(WIDTHS.index(GRID))
        for box in (self.size_box, self.moved, self.filters, self.width_box):
            box.currentIndexChanged.connect(self.detect)
        self.shift = number("Columnas que se desplaza la prueba", -2, 2, 0)
        self.shift.valueChanged.connect(self.calculate)
        return (self._row((self.input_fields[0], ("Entrenar con", self.size_box),
                           ("Muestras", self.moved), ("Filtros", self.filters),
                           ("Máximo por", self.width_box),
                           ("Desplazar la prueba", self.shift))),)

    def _settings(self):
        return Settings(self.size_box.currentData(), self.filters.currentData(),
                        self.width_box.currentData(), self.moved.currentData())

    def _parts(self, values, kind):
        cards = []
        for value, place in contributions(self.trained, values, kind)[:2]:
            found = response_map(self.trained, values, place)
            top = max(found) or 1
            cards += [(f"N.º {place + 1}   ·   {value:+.1f}",
                       weight_picture(self.trained.network.filters[place][:-1])),
                      ("Respuesta", digit_picture([16 * r / top for r in found]))]
        return cards
