"""Práctica 20C. Dígitos manuscritos reconocidos por una red convolucional pequeña."""

from random import Random
from typing import NamedTuple

from image_processing.lab.digit_network import Detection, Trained, estimate, fit, split
from image_processing.lab.digit_recognition import KINDS, SIZES, Field
from image_processing.operations.convolution_network import (
    descend, forward, gradient_gap, initial, responses, windows, zones,
)
from image_processing.operations.digit_grid import GRID


FILTERS = (4, 8, 16)
SIDE, TALL = 3, 2
# Columnas que abarca cada zona del máximo.
WIDTHS = (2, 4, 8)
RATE, EPOCHS = .03, 10


class Settings(NamedTuple):
    """moved desplaza cada muestra −1, 0 o 1 columnas al azar en cada época."""

    size: int
    filters: int
    width: int
    moved: bool


def entry(values):
    """Ventanas de la cuadrícula con los niveles entre 0 y 1."""
    return windows([v / 16 for v in values], GRID, SIDE)


def areas(width):
    return zones(GRID, GRID, TALL, width)


def learn(field: Field, settings: Settings, *, cancelled=None) -> Trained:
    """Entrena la red convolucional con una semilla fija."""
    if (settings.size not in SIZES or settings.filters not in FILTERS
            or settings.width not in WIDTHS):
        raise ValueError("Configuración de la red desconocida.")
    source, places = Random(20), areas(settings.width)
    network = initial(SIDE, settings.filters, len(places), KINDS, source)
    samples, checks = split(field, settings.size, settings.moved, entry)
    gap = gradient_gap(network, samples[0][0][0], places, samples[0][1])

    def step(network, views, kind):
        return descend(network, views, places, kind, RATE)

    def read(network, views):
        return forward(network, views, places).shares

    network, epochs, best = fit(network, samples, checks, step, read, EPOCHS, source,
                                cancelled=cancelled)
    return Trained(settings, network, epochs, best, gap)


def detect(field: Field, settings: Settings, trained: Trained | None = None, *,
           cancelled=None) -> Detection:
    """Reutiliza trained si se obtuvo con la misma configuración."""
    if trained is None or trained.settings != settings:
        trained = learn(field, settings, cancelled=cancelled)
    places = areas(settings.width)
    return Detection(trained, estimate(
        field, lambda values: forward(trained.network, entry(values), places).shares,
        cancelled=cancelled))


def contributions(trained: Trained, values, kind: int):
    """Lo que suma cada filtro a la salida kind, como (suma, filtro), de mayor a menor."""
    network, places = trained.network, areas(trained.settings.width)
    pooled = forward(network, entry(values), places).pooled
    terms = [w * h for w, h in zip(network.output[kind], pooled)]
    count = len(places)
    return tuple(sorted(((sum(terms[f * count:(f + 1) * count]), f)
                         for f in range(len(network.filters))), reverse=True))


def response_map(trained: Trained, values, place: int) -> tuple[float, ...]:
    """Respuesta de un filtro en cada píxel, después de ReLU."""
    return tuple(max(0.0, r) for r in responses(trained.network.filters[place], entry(values)))
