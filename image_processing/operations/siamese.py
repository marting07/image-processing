"""Red que describe una muestra con un punto y aprende a acercar las de una misma persona.

Las dos muestras de una pareja pasan por la misma red, con los mismos pesos. Cada fila de pesos
termina con su sesgo, como en el perceptrón.
"""

from collections.abc import Sequence
from math import sqrt
from operator import mul
from random import Random
from typing import NamedTuple

from .perceptron import Network, numerical_gap


class Trace(NamedTuple):
    """hidden termina con el 1 del sesgo. point tiene norma 1 y size es la que tenía antes."""

    hidden: Sequence[float]
    point: list[float]
    size: float


def initial(inputs: int, hidden: int, outputs: int, source: Random) -> Network:
    """Pesos normales. Con hidden 0 la salida se conecta directamente a la entrada."""
    if min(inputs, outputs) < 1 or hidden < 0:
        raise ValueError("Cada capa necesita al menos un elemento.")

    def layer(rows, size):
        return tuple((*(source.gauss(0, sqrt(2 / size)) for _ in range(size)), 0.0)
                     for _ in range(rows))

    return Network(layer(hidden, inputs), layer(outputs, hidden or inputs))


def trace(network: Network, sample: Sequence[float]) -> Trace:
    """sample termina con el 1 del sesgo."""
    hidden = sample
    if network.hidden:
        hidden = [max(0.0, sum(map(mul, row, sample))) for row in network.hidden]
        hidden.append(1.0)
    sums = [sum(map(mul, row, hidden)) for row in network.output]
    size = sqrt(sum(v * v for v in sums))
    if not size:
        # Sin dirección no se puede normalizar. El punto queda en el origen.
        return Trace(hidden, sums, 1.0)
    return Trace(hidden, [v / size for v in sums], size)


def contrast(points: Sequence[Sequence[float]], people: Sequence[int],
             margin: float) -> tuple[float, list[list[float]]]:
    """Pérdida de contraste de todas las parejas y su derivada respecto a cada punto.

    Una pareja de la misma persona aporta d²/2. Una de personas distintas aporta
    (margen − d)²/2 si d es menor que el margen y nada si está más lejos. Cada tipo se promedia
    por separado para que las parejas distintas, que son muchas más, no dominen.
    """
    groups = ([], [])
    for i, a in enumerate(points):
        for j in range(i):
            d = sqrt(sum((u - v) ** 2 for u, v in zip(a, points[j])))
            if people[i] == people[j]:
                groups[0].append((i, j, d, 1.0))
            elif d < margin:
                # Dos puntos iguales no indican hacia dónde separarse.
                groups[1].append((i, j, margin - d, (d - margin) / d if d else 0.0))
    slopes, total = [[0.0] * len(p) for p in points], 0.0
    for pairs in groups:
        for i, j, short, pull in pairs:
            total += short * short / (2 * len(pairs))
            pull /= len(pairs)
            change = [pull * (u - v) for u, v in zip(points[i], points[j])]
            slopes[i] = [s + c for s, c in zip(slopes[i], change)]
            slopes[j] = [s - c for s, c in zip(slopes[j], change)]
    return total, slopes


def _add(total, factor, entry):
    return [t + factor * v for t, v in zip(total, entry)] if factor else total


def gradients(network: Network, samples, people, margin: float) -> tuple[float, Network]:
    """Pérdida del lote y su derivada respecto a cada peso, con la forma de la red."""
    states = [trace(network, sample) for sample in samples]
    loss, slopes = contrast([s.point for s in states], people, margin)
    hidden, output = ([[0.0] * len(row) for row in rows] for rows in network)
    for sample, state, slope in zip(samples, states, slopes):
        # Al normalizar se pierde el cambio de tamaño y solo queda el de dirección.
        along = sum(map(mul, state.point, slope))
        outer = [(s - along * p) / state.size for s, p in zip(slope, state.point)]
        output = [_add(row, d, state.hidden) for row, d in zip(output, outer)]
        for j, row in enumerate(hidden):
            if state.hidden[j] > 0:
                change = sum(d * weights[j] for d, weights in zip(outer, network.output))
                hidden[j] = _add(row, change, sample)
    return loss, Network(hidden, output)


def moved(network: Network, speed: Network | None, slopes: Network, rate: float,
          momentum: float) -> tuple[Network, Network]:
    """Paso de descenso con inercia. La velocidad acumula las derivadas de pasos anteriores."""
    if speed is not None:
        slopes = Network(*([[momentum * v + s for v, s in zip(old, new)]
                            for old, new in zip(before, rows)]
                           for before, rows in zip(speed, slopes)))
    return Network(*(tuple(tuple([w - rate * s for w, s in zip(row, slope)])
                           for row, slope in zip(rows, changes))
                     for rows, changes in zip(network, slopes))), slopes


def gradient_gap(network: Network, samples, people, margin: float) -> float:
    """Compara los gradientes escritos a mano con diferencias finitas."""

    def error(trial):
        return contrast([trace(trial, s).point for s in samples], people, margin)[0]

    return numerical_gap(network, gradients(network, samples, people, margin)[1], error)
