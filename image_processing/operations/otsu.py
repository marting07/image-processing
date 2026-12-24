"""Umbral de Otsu calculado desde los 256 conteos de un plano de gris."""

from collections.abc import Sequence
from math import sqrt
from typing import NamedTuple


class OtsuResult(NamedTuple):
    """La clase baja contiene v < level y la alta v ≥ level.

    between[t] guarda la varianza entre clases de cada umbral y vale 0 si una
    clase queda vacía. first y last delimitan los umbrales que empatan.
    """

    level: int
    first: int
    last: int
    between: tuple[float, ...]
    separability: float
    counts: tuple[int, int]
    means: tuple[float, float]
    deviations: tuple[float, float]


def _moments(counts, start, end):
    size = total = squares = 0
    for value in range(start, end):
        count = counts[value]
        size += count
        total += value * count
        squares += value * value * count
    return size, total, squares


def _deviation(size, total, squares):
    return sqrt(size * squares - total * total) / size


def otsu(counts: Sequence[int]) -> OtsuResult | None:
    """Maximiza la varianza entre clases. Devuelve None si hay un solo nivel.

    La búsqueda compara fracciones enteras, por lo que los empates son exactos.
    Entre dos grupos separados por niveles vacíos se toma el centro del empate.
    """
    if len(counts) != 256:
        raise ValueError("Se necesitan 256 conteos.")
    for count in counts:
        if type(count) is not int:
            raise TypeError("Los conteos deben ser enteros.")
        if count < 0:
            raise ValueError("Los conteos no pueden ser negativos.")
    size, total, squares = _moments(counts, 0, 256)
    if size == 0:
        raise ValueError("El histograma está vacío.")

    between = [0.0] * 256
    best, best_scale = 0, 1
    first = last = None
    low = low_total = 0
    for level in range(1, 256):
        low += counts[level - 1]
        low_total += (level - 1) * counts[level - 1]
        scale = low * (size - low)
        if scale == 0:
            continue
        # σ_B² = (N S₀ − n₀ S)² / (N² n₀ n₁). N² es común a todos los umbrales.
        score = (size * low_total - low * total)**2
        between[level] = score / (scale * size * size)
        difference = score * best_scale - best * scale
        if difference > 0:
            best, best_scale = score, scale
            first = last = level
        elif difference == 0 and last == level - 1:
            last = level
    if first is None:
        return None

    level = (first + last + 1) // 2
    dark = _moments(counts, 0, level)
    light = _moments(counts, level, 256)
    spread = size * squares - total * total
    return OtsuResult(
        level, first, last, tuple(between), best / (best_scale * spread),
        (dark[0], light[0]), (dark[1] / dark[0], light[1] / light[0]),
        (_deviation(*dark), _deviation(*light)),
    )
