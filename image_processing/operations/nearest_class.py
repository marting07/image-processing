"""Asignación a la clase cuya media está más cerca."""

from bisect import insort
from collections.abc import Sequence
from math import sqrt
from operator import mul
from typing import NamedTuple


class ClassModel(NamedTuple):
    """Media y desviación de cada medida, y centro de cada clase en unidades de desviación."""

    means: tuple[float, ...]
    deviations: tuple[float, ...]
    centers: tuple[tuple[float, ...], ...]

    def scaled(self, sample: Sequence[float]) -> tuple[float, ...]:
        return tuple((v - m) / d for v, m, d in zip(sample, self.means, self.deviations,
                                                    strict=True))


def _mean(rows):
    return tuple(sum(column) / len(rows) for column in zip(*rows))


def train(samples: Sequence[Sequence[float]], kinds: Sequence[int], size: int,
          within: bool = True) -> ClassModel:
    """kinds numera la clase de cada muestra desde 0 hasta size − 1.

    Con within la desviación se mide respecto a la media de su clase. Sin él, respecto a la
    media de todas las muestras.
    """
    if len(samples) != len(kinds):
        raise ValueError("Cada muestra necesita su clase.")
    if any(kinds.count(k) == 0 for k in range(size)):
        raise ValueError("Cada clase necesita al menos una muestra.")
    means = _mean(samples)
    groups = [_mean([s for s, kind in zip(samples, kinds) if kind == k]) for k in range(size)]
    # Una medida que no varía se deja sin dividir.
    deviations = tuple(
        sqrt(sum((s[i] - (groups[kind][i] if within else means[i])) ** 2
                 for s, kind in zip(samples, kinds)) / len(samples)) or 1.0
        for i in range(len(means)))
    model = ClassModel(means, deviations, ())
    return model._replace(centers=tuple(model.scaled(group) for group in groups))


def distances(model: ClassModel, sample: Sequence[float]) -> tuple[float, ...]:
    """Distancia euclidiana a cada centro."""
    point = model.scaled(sample)
    return tuple(sqrt(sum((a - b) ** 2 for a, b in zip(point, center)))
                 for center in model.centers)


def vote(order: Sequence[tuple[float, int]]) -> int:
    """Clase con más pares (distancia, clase). En un empate gana la de menor distancia media."""
    votes = {}
    for distance, kind in order:
        votes.setdefault(kind, []).append(distance)
    return min(votes, key=lambda kind: (-len(votes[kind]), sum(votes[kind]) / len(votes[kind])))


class SampleSearch:
    """Muestras de números enteros más cercanas a otra, con distancias al cuadrado exactas.

    Usa |a − b|² = |a|² + |b|² − 2 a·b para sumar un solo producto por muestra.
    """

    def __init__(self, samples: Sequence[Sequence[int]]):
        self.samples = tuple((tuple(s), sum(map(mul, s, s))) for s in samples)

    def closest(self, point: Sequence[int], count: int) -> tuple[tuple[int, int], ...]:
        """Pares (distancia al cuadrado, posición), de menor a mayor."""
        if not 1 <= count <= len(self.samples):
            raise ValueError("El número de vecinos debe estar entre 1 y el de muestras.")
        size, best, worst = sum(map(mul, point, point)), [], None
        for place, (sample, own) in enumerate(self.samples):
            distance = size + own - 2 * sum(map(mul, sample, point))
            if worst is None or distance < worst:
                insort(best, (distance, place))
                if len(best) > count:
                    best.pop()
                if len(best) == count:
                    worst = best[-1][0]
        return tuple(best)


def neighbors(points: Sequence[Sequence[float]], kinds: Sequence[int], point: Sequence[float],
              count: int) -> tuple[int, float]:
    """Clase con más votos entre las muestras más cercanas y distancia media a todas ellas.

    points y point ya están en unidades de desviación. Un empate se resuelve por la menor
    distancia media de cada clase.
    """
    if not 1 <= count <= len(points):
        raise ValueError("El número de vecinos debe estar entre 1 y el de muestras.")
    order = sorted((sqrt(sum((a - b) ** 2 for a, b in zip(point, other, strict=True))), kind)
                   for other, kind in zip(points, kinds, strict=True))[:count]
    return vote(order), sum(distance for distance, _ in order) / count


def acceptance_limit(values: Sequence[float], lost: float) -> float:
    """Menor umbral que deja fuera como mucho la fracción lost. Se acepta d ≤ umbral."""
    if not values:
        raise ValueError("Se necesita al menos una distancia.")
    if not 0 <= lost < 1:
        raise ValueError("La fracción debe estar entre 0 y 1, sin llegar a 1.")
    return sorted(values)[len(values) - 1 - int(lost * len(values))]


def nearest(values: Sequence[float]) -> int:
    """Índice del menor valor. En un empate gana la primera clase."""
    return min(range(len(values)), key=values.__getitem__)


def confusion(expected: Sequence[int], found: Sequence[int | None],
              size: int) -> tuple[tuple[int, ...], ...]:
    """Una fila por clase verdadera. La última columna cuenta las figuras sin clase."""
    table = [[0] * (size + 1) for _ in range(size)]
    for kind, guess in zip(expected, found, strict=True):
        table[kind][size if guess is None else guess] += 1
    return tuple(tuple(row) for row in table)
