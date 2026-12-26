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


def _choose(shares):
    return tuple(max(range(KINDS), key=s.__getitem__) for s in shares)


def fit(network, samples, checks, step, read, epochs, source, *, cancelled=None):
    """Descenso muestra a muestra. Devuelve la red de la época con menos errores en validación.

    Cada muestra es (formas, clase) y cada época usa una de sus formas al azar. step devuelve
    la red corregida y las probabilidades previas. read devuelve las probabilidades.
    """
    points, known = checks
    samples, kept, output, best = list(samples), network, [], 0
    for number in range(1, epochs + 1):
        # Otro orden en cada época evita aprender siempre la misma secuencia.
        source.shuffle(samples)
        total = wrong = 0
        for i in scan_rows(len(samples), cancelled):
            forms, kind = samples[i]
            network, shares = step(network, source.choice(forms), kind)
            total += loss(shares, kind)
            wrong += _choose((shares,))[0] != kind
        if not isfinite(total):
            # Un paso demasiado grande desborda los pesos.
            break
        shares = [read(network, points[i]) for i in scan_rows(len(points), cancelled)]
        missed = 1 - share(known, _choose(shares))
        if not output or missed < min(e.validation for e in output):
            kept, best = network, number
        output.append(Epoch(total / len(samples), wrong / len(samples), missed))
    return kept, tuple(output), best


def estimate(field: Field, read, *, cancelled=None) -> Estimate:
    """Mide en la prueba y colorea los dígitos mostrados. read recibe los 64 niveles."""

    def answer(digits):
        return [tuple(read(digits[i].values)) for i in scan_rows(len(digits), cancelled)]

    truth = [d.kind for d in field.test]
    shares = answer(field.test)
    found = _choose(shares)
    table, test = digit_confusion(truth, found), share(truth, found)
    if field.labels is not None:
        shares = answer(field.digits)
        found = _choose(shares)
    shown = len(field.digits)
    return Estimate(found[:shown], tuple(shares[:shown]), test, table,
                    result_view(field, found, cancelled=cancelled))


def split(field: Field, size, moved, prepare):
    """Muestras de entrenamiento y de validación, con prepare aplicado a cada cuadrícula."""
    shifts = (0, -1, 1) if moved else (0,)
    samples = [(tuple(prepare(shift_grid(values, s)) for s in shifts), kind)
               for values, kind in field.train[:size]]
    return samples, ([prepare(values) for values, _ in field.validation],
                     [kind for _, kind in field.validation])


def _shares(network, point):
    return forward(network, point).shares


def learn(field: Field, settings: Settings, *, cancelled=None) -> Trained:
    """Entrena el perceptrón con una semilla fija."""
    if (settings.size not in SIZES or settings.neurons not in NEURONS
            or settings.rate not in RATES):
        raise ValueError("Configuración de la red desconocida.")
    source = Random(20)
    network = initial(GRID * GRID, settings.neurons, KINDS, source)
    samples, checks = split(field, settings.size, settings.moved, entry)
    gap = gradient_gap(network, samples[0][0][0], samples[0][1])

    def step(network, point, kind):
        return descend(network, point, kind, settings.rate)

    network, epochs, best = fit(network, samples, checks, step, _shares, EPOCHS, source,
                                cancelled=cancelled)
    return Trained(settings, network, epochs, best, gap)


def detect(field: Field, settings: Settings, trained: Trained | None = None, *,
           cancelled=None) -> Detection:
    """Reutiliza trained si se obtuvo con la misma configuración."""
    if trained is None or trained.settings != settings:
        trained = learn(field, settings, cancelled=cancelled)
    return Detection(trained, estimate(
        field, lambda values: _shares(trained.network, entry(values)), cancelled=cancelled))


def contributions(network: Network, values, kind: int) -> tuple[tuple[float, int], ...]:
    """Lo que suma cada neurona a la salida kind, como (producto, neurona), de mayor a menor."""
    hidden = forward(network, entry(values)).hidden
    return tuple(sorted(((w * h, j) for j, (w, h) in
                         enumerate(zip(network.output[kind][:-1], hidden))), reverse=True))
