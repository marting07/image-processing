"""Decisión sobre parejas. Se aceptan como la misma persona si su distancia es menor que un umbral."""

from bisect import bisect_left
from collections.abc import Sequence
from math import sqrt
from operator import mul
from typing import NamedTuple


class Pairs(NamedTuple):
    """Distancias ordenadas entre muestras de la misma persona y de personas distintas."""

    same: tuple[float, ...]
    different: tuple[float, ...]


def distance(first: Sequence[float], second: Sequence[float]) -> float:
    return sqrt(sum((a - b) ** 2 for a, b in zip(first, second, strict=True)))


def pair_distances(vectors: Sequence[Sequence[float]], people: Sequence[int]) -> Pairs:
    """Compara todas las parejas una vez. Usa |a − b|² = |a|² + |b|² − 2 a·b."""
    if len(vectors) != len(people):
        raise ValueError("Cada muestra necesita su persona.")
    sizes = [sum(map(mul, v, v)) for v in vectors]
    same, different = [], []
    for i, vector in enumerate(vectors):
        for j in range(i):
            # El redondeo puede dejar un valor negativo muy pequeño.
            squared = max(0.0, sizes[i] + sizes[j] - 2 * sum(map(mul, vector, vectors[j])))
            (same if people[i] == people[j] else different).append(sqrt(squared))
    return Pairs(tuple(sorted(same)), tuple(sorted(different)))


def error_rates(pairs: Pairs, limit: float) -> tuple[float, float]:
    """Fracción de falsas aceptaciones y de falsos rechazos. Se acepta si d < limit."""
    return (bisect_left(pairs.different, limit) / len(pairs.different),
            1 - bisect_left(pairs.same, limit) / len(pairs.same))


def verification_limit(pairs: Pairs, admitted: float) -> float:
    """Mayor umbral que acepta como mucho la fracción admitted de personas distintas."""
    if not pairs.different:
        raise ValueError("Se necesita al menos una pareja de personas distintas.")
    if not 0 <= admitted < 1:
        raise ValueError("La fracción debe estar entre 0 y 1, sin llegar a 1.")
    return pairs.different[int(admitted * len(pairs.different))]
