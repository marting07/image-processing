"""Red con una capa de filtros, un máximo por zonas y una capa de salida.

Un filtro es una neurona que recorre la imagen. Usa los mismos pesos en todas las ventanas.
"""

from collections.abc import Sequence
from math import sqrt
from operator import mul
from random import Random
from typing import NamedTuple

from .perceptron import loss, moved, numerical_gap, softmax


class FilterNetwork(NamedTuple):
    """Cada fila termina con su sesgo. output tiene un peso por filtro y zona."""

    filters: tuple[tuple[float, ...], ...]
    output: tuple[tuple[float, ...], ...]


class FilterPass(NamedTuple):
    """pooled guarda el máximo de cada filtro y zona, y al final el 1 del sesgo.

    winners indica la ventana de la que salió cada máximo.
    """

    pooled: list[float]
    winners: list[int]
    shares: list[float]


def windows(values: Sequence[float], width: int, side: int) -> tuple[tuple[float, ...], ...]:
    """Ventana de side × side centrada en cada píxel, por filas, con ceros fuera de la imagen.

    Cada una termina con el 1 del sesgo.
    """
    height, reach = len(values) // width, side // 2
    if side % 2 != 1 or height * width != len(values):
        raise ValueError("La ventana debe ser impar y la imagen, rectangular.")
    steps = range(-reach, reach + 1)
    return tuple((*(values[(y + j) * width + x + i]
                    if 0 <= y + j < height and 0 <= x + i < width else 0.0
                    for j in steps for i in steps), 1.0)
                 for y in range(height) for x in range(width))


def zones(height: int, width: int, tall: int, wide: int) -> tuple[tuple[int, ...], ...]:
    """Posiciones de cada zona de tall × wide, por filas."""
    if height % tall or width % wide:
        raise ValueError("Las zonas deben cubrir la imagen sin sobrantes.")
    return tuple(tuple((top + j) * width + left + i for j in range(tall) for i in range(wide))
                 for top in range(0, height, tall) for left in range(0, width, wide))


def initial(side: int, filters: int, areas: int, classes: int, source: Random) -> FilterNetwork:
    """Pesos normales con las mismas varianzas que el perceptrón.

    El sesgo de los filtros también es aleatorio. Con sesgo 0 una zona en blanco respondería
    justo 0, donde ReLU no tiene derivada.
    """
    spread, size = sqrt(2 / (side * side)), filters * areas
    return FilterNetwork(
        tuple(tuple(source.gauss(0, spread) for _ in range(side * side + 1))
              for _ in range(filters)),
        tuple((*(source.gauss(0, sqrt(1 / size)) for _ in range(size)), 0.0)
              for _ in range(classes)))


def responses(row: Sequence[float], views) -> list[float]:
    """Respuesta de un filtro en cada ventana, antes de ReLU."""
    return [sum(map(mul, row, view)) for view in views]


def forward(network: FilterNetwork, views, areas) -> FilterPass:
    pooled, winners = [], []
    for row in network.filters:
        found = responses(row, views)
        for area in areas:
            place = max(area, key=found.__getitem__)
            winners.append(place)
            pooled.append(max(0.0, found[place]))
    pooled.append(1.0)
    return FilterPass(pooled, winners,
                      softmax([sum(map(mul, row, pooled)) for row in network.output]))


def gradients(network: FilterNetwork, state: FilterPass, views,
              kind: int) -> tuple[list[float], list[list[float]]]:
    """Derivada respecto a la suma de cada salida y respecto a los pesos de cada filtro.

    Solo la ventana ganadora de cada zona influyó en la salida, así que solo ella aporta. Las
    aportaciones de un filtro se suman porque todas sus ventanas comparten los pesos.
    """
    outer = list(state.shares)
    outer[kind] -= 1
    count = len(state.winners) // len(network.filters)
    slopes = []
    for f, row in enumerate(network.filters):
        slope = [0.0] * len(row)
        for j in range(f * count, (f + 1) * count):
            if state.pooled[j] > 0:
                change = sum(d * weights[j] for d, weights in zip(outer, network.output))
                slope = [s + change * v for s, v in zip(slope, views[state.winners[j]])]
        slopes.append(slope)
    return outer, slopes


def descend(network: FilterNetwork, views, areas, kind: int,
            rate: float) -> tuple[FilterNetwork, list[float]]:
    """Un paso de descenso con una muestra. Devuelve la red nueva y las probabilidades previas."""
    state = forward(network, views, areas)
    outer, slopes = gradients(network, state, views, kind)
    filters = tuple(tuple([w - rate * s for w, s in zip(row, slope)])
                    for row, slope in zip(network.filters, slopes))
    return FilterNetwork(filters, moved(network.output, outer, state.pooled, rate)), state.shares


def gradient_gap(network: FilterNetwork, views, areas, kind: int) -> float:
    """Compara los gradientes escritos a mano con diferencias finitas."""
    state = forward(network, views, areas)
    outer, slopes = gradients(network, state, views, kind)
    return numerical_gap(network, (slopes, [[d * h for h in state.pooled] for d in outer]),
                         lambda trial: loss(forward(trial, views, areas).shares, kind))
