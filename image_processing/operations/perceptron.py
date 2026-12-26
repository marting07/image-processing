"""Perceptrón con una capa oculta, con sus gradientes escritos a mano.

Cada fila de pesos termina con su sesgo, que multiplica a una entrada fija de valor 1.
"""

from collections.abc import Sequence
from math import exp, log, sqrt
from operator import mul
from random import Random
from typing import NamedTuple


class Network(NamedTuple):
    """hidden tiene una fila por neurona oculta y output, una por clase."""

    hidden: tuple[tuple[float, ...], ...]
    output: tuple[tuple[float, ...], ...]


class Pass(NamedTuple):
    """Salidas de la capa oculta, con el 1 del sesgo al final, y probabilidad de cada clase."""

    hidden: list[float]
    shares: list[float]


def initial(inputs: int, neurons: int, classes: int, source: Random) -> Network:
    """Pesos normales. La varianza 2/n compensa que ReLU anula la mitad de las señales."""
    if min(inputs, neurons, classes) < 1:
        raise ValueError("Cada capa necesita al menos un elemento.")

    def layer(rows, size, variance):
        return tuple((*(source.gauss(0, sqrt(variance / size)) for _ in range(size)), 0.0)
                     for _ in range(rows))

    return Network(layer(neurons, inputs, 2), layer(classes, neurons, 1))


def softmax(scores: Sequence[float]) -> list[float]:
    """Restar el máximo no cambia el resultado y evita desbordar la exponencial."""
    top = max(scores)
    powers = [exp(s - top) for s in scores]
    total = sum(powers)
    return [p / total for p in powers]


def forward(network: Network, point: Sequence[float]) -> Pass:
    """point termina con el 1 del sesgo."""
    hidden = [max(0.0, sum(map(mul, row, point))) for row in network.hidden]
    hidden.append(1.0)
    return Pass(hidden, softmax([sum(map(mul, row, hidden)) for row in network.output]))


def loss(shares: Sequence[float], kind: int) -> float:
    """Entropía cruzada −ln p de la clase verdadera, acotada si p llega a cero."""
    return -log(max(shares[kind], 1e-300))


def deltas(network: Network, state: Pass, kind: int) -> tuple[list[float], list[float]]:
    """Derivada de la pérdida respecto a la suma que recibe cada neurona de salida y oculta.

    La derivada de un peso es la de su neurona por la entrada que multiplica.
    """
    outer = list(state.shares)
    outer[kind] -= 1
    inner = [sum(d * row[j] for d, row in zip(outer, network.output)) if value > 0 else 0.0
             for j, value in enumerate(state.hidden[:-1])]
    return outer, inner


def moved(rows, changes, entry, rate):
    return tuple(tuple([w - step * v for w, v in zip(row, entry)])
                 if (step := rate * change) else row for row, change in zip(rows, changes))


def descend(network: Network, point: Sequence[float], kind: int,
            rate: float) -> tuple[Network, list[float]]:
    """Un paso de descenso con una muestra. Devuelve la red nueva y las probabilidades previas."""
    state = forward(network, point)
    outer, inner = deltas(network, state, kind)
    return (Network(moved(network.hidden, inner, point, rate),
                    moved(network.output, outer, state.hidden, rate)), state.shares)


def numerical_gap(network, gradients, error, step: float = 1e-5) -> float:
    """Mayor diferencia entre gradients y [E(w+h) − E(w−h)] / 2h en todos los pesos.

    gradients tiene las mismas capas y filas que network y error calcula E de una red.
    """
    worst = 0.0
    for name, rows, slopes in zip(network._fields, network, gradients, strict=True):
        for i, (row, slope) in enumerate(zip(rows, slopes, strict=True)):
            for j, (weight, known) in enumerate(zip(row, slope, strict=True)):
                errors = [error(network._replace(**{
                    name: (*rows[:i], (*row[:j], value, *row[j + 1:]), *rows[i + 1:])}))
                    for value in (weight + step, weight - step)]
                worst = max(worst, abs((errors[0] - errors[1]) / (2 * step) - known))
    return worst


def gradient_gap(network: Network, point: Sequence[float], kind: int) -> float:
    """Compara los gradientes escritos a mano con diferencias finitas."""
    state = forward(network, point)
    outer, inner = deltas(network, state, kind)
    return numerical_gap(
        network, ([[d * x for x in point] for d in inner],
                  [[d * h for h in state.hidden] for d in outer]),
        lambda trial: loss(forward(trial, point).shares, kind))
