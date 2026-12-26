"""Práctica 20B. Dígitos manuscritos reconocidos por un perceptrón multicapa."""

from math import isfinite
from random import Random
from typing import NamedTuple

import numpy as np

from image_processing.lab.digit_recognition import (
    KINDS, SIZES, Field, digit_confusion, result_view, share,
)
from image_processing.lab.segmentation import scan_rows
from image_processing.operations.digit_grid import GRID, shift_grid
from image_processing.operations.perceptron import (
    Network, descend, forward, gradient_gap, initial, loss,
)


NEURONS = (8, 16, 32, 64)
RATES = (.003, .03, .3)
EPOCHS = 20


class Settings(NamedTuple):
    """moved desplaza cada muestra −1, 0 o 1 columnas al azar en cada época."""

    size: int
    neurons: int
    rate: float
    moved: bool


class Epoch(NamedTuple):
    """Pérdida media y fracción de errores mientras aprende, y fracción de errores en validación."""

    loss: float
    training: float
    validation: float


class Trained(NamedTuple):
    """network es la de la época best, contada desde 1. gap compara los gradientes al empezar."""

    settings: Settings
    network: Network
    epochs: tuple[Epoch, ...]
    best: int
    gap: float


class Estimate(NamedTuple):
    """shares guarda la probabilidad de cada clase de los dígitos mostrados."""

    found: tuple[int, ...]
    shares: tuple[tuple[float, ...], ...]
    test: float
    table: tuple[tuple[int, ...], ...]
    view: np.ndarray


class Detection(NamedTuple):
    trained: Trained
    estimate: Estimate


def entry(values):
    """Lleva los niveles de 0 a 16 al intervalo de 0 a 1 y añade el 1 del sesgo."""
    return (*(v / 16 for v in values), 1.0)


def _read(network, points, cancelled=None):
    return [tuple(forward(network, points[i]).shares) for i in scan_rows(len(points), cancelled)]


def _choose(shares):
    return tuple(max(range(KINDS), key=s.__getitem__) for s in shares)


def learn(field: Field, settings: Settings, *, cancelled=None) -> Trained:
    """Descenso muestra a muestra. Conserva la época con menos errores en validación."""
    if (settings.size not in SIZES or settings.neurons not in NEURONS
            or settings.rate not in RATES):
        raise ValueError("Configuración de la red desconocida.")
    source = Random(20)
    network = initial(GRID * GRID, settings.neurons, KINDS, source)
    shifts = (0, -1, 1) if settings.moved else (0,)
    samples = [(tuple(entry(shift_grid(values, s)) for s in shifts), kind)
               for values, kind in field.train[:settings.size]]
    points = [entry(values) for values, _ in field.validation]
    known = [kind for _, kind in field.validation]
    gap = gradient_gap(network, samples[0][0][0], samples[0][1])
    kept, epochs, best = network, [], 0
    for number in range(1, EPOCHS + 1):
        # Otro orden en cada época evita aprender siempre la misma secuencia.
        source.shuffle(samples)
        total = wrong = 0
        for i in scan_rows(len(samples), cancelled):
            forms, kind = samples[i]
            network, shares = descend(network, source.choice(forms), kind, settings.rate)
            total += loss(shares, kind)
            wrong += _choose((shares,))[0] != kind
        if not isfinite(total):
            # Un paso demasiado grande desborda los pesos.
            break
        missed = 1 - share(known, _choose(_read(network, points, cancelled)))
        if not epochs or missed < min(e.validation for e in epochs):
            kept, best = network, number
        epochs.append(Epoch(total / len(samples), wrong / len(samples), missed))
    return Trained(settings, kept, tuple(epochs), best, gap)


def detect(field: Field, settings: Settings, trained: Trained | None = None, *,
           cancelled=None) -> Detection:
    """Reutiliza trained si se obtuvo con la misma configuración."""
    if trained is None or trained.settings != settings:
        trained = learn(field, settings, cancelled=cancelled)

    def answer(digits):
        return _read(trained.network, [entry(d.values) for d in digits], cancelled)

    truth = [d.kind for d in field.test]
    shares = answer(field.test)
    found = _choose(shares)
    table, test = digit_confusion(truth, found), share(truth, found)
    if field.labels is not None:
        shares = answer(field.digits)
        found = _choose(shares)
    shown = len(field.digits)
    return Detection(trained, Estimate(found[:shown], tuple(shares[:shown]), test, table,
                                       result_view(field, found, cancelled=cancelled)))


def contributions(network: Network, values, kind: int) -> tuple[tuple[float, int], ...]:
    """Lo que suma cada neurona a la salida kind, como (producto, neurona), de mayor a menor."""
    hidden = forward(network, entry(values)).hidden
    return tuple(sorted(((w * h, j) for j, (w, h) in
                         enumerate(zip(network.output[kind][:-1], hidden))), reverse=True))
