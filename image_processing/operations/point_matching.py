"""Descriptores por parche normalizado y emparejamiento recíproco de puntos."""

from collections.abc import Callable, Iterable
from concurrent.futures import CancelledError
from math import sqrt
from operator import mul
from typing import NamedTuple

import numpy as np

from image_processing.core.image import validate_image

from .horn_flow import smooth


# El parche toma 7 × 7 muestras separadas tres píxeles sobre el plano suavizado.
OFFSETS = tuple(range(-9, 10, 3))
REACH, PASSES = OFFSETS[-1], 4
# Un parche con menos variación por muestra se considera liso.
FLAT = 1.0


class Match(NamedTuple):
    """first y second son índices de punto. distance es |a − b|² entre descriptores."""

    first: int
    second: int
    distance: float


def normalize(values: Iterable[float]) -> tuple[float, ...] | None:
    """Resta la media y divide entre la norma. Un parche liso devuelve None."""
    values = tuple(values)
    mean = sum(values) / len(values)
    centered = [v - mean for v in values]
    norm = sqrt(sum(v * v for v in centered))
    if norm < FLAT * sqrt(len(values)):
        return None
    return tuple(v / norm for v in centered)


def describe(plane: np.ndarray, points: Iterable[tuple[int, int]], *,
             cancelled: Callable[[], bool] | None = None):
    """Devuelve los puntos (x, y) cuyo parche cabe en el plano y sus descriptores."""
    validate_image(plane)
    if plane.ndim != 2:
        raise ValueError("Se requiere un plano de gris.")
    rows = smooth(plane.tolist(), PASSES, cancelled=cancelled)
    height, width = plane.shape
    kept, output = [], []
    for x, y in points:
        if not (REACH <= x < width - REACH and REACH <= y < height - REACH):
            continue
        patch = normalize(rows[y + j][x + i] for j in OFFSETS for i in OFFSETS)
        if patch is not None:
            kept.append((x, y))
            output.append(patch)
    return tuple(kept), tuple(output)


def match(first, second, ratio: float = 0.8, *,
          cancelled: Callable[[], bool] | None = None) -> tuple[Match, ...]:
    """Conserva las parejas recíprocas cuya mejor distancia es menor que ratio por la segunda."""
    if type(ratio) not in (int, float) or not 0 < ratio <= 1:
        raise ValueError("El cociente debe estar entre 0 y 1.")
    if not first or not second:
        return ()
    best = []
    nearest = [(float("inf"), -1)] * len(second)
    for i, a in enumerate(first):
        if cancelled is not None and cancelled():
            raise CancelledError
        low, runner, chosen = float("inf"), float("inf"), -1
        for j, b in enumerate(second):
            # Con norma uno |a − b|² = 2 − 2 a·b. El redondeo no debe dejarla negativa.
            distance = max(0.0, 2 - 2 * sum(map(mul, a, b)))
            if distance < low:
                low, runner, chosen = distance, low, j
            elif distance < runner:
                runner = distance
            if distance < nearest[j][0]:
                nearest[j] = distance, i
        best.append((low, runner, chosen))
    return tuple(Match(i, j, low) for i, (low, runner, j) in enumerate(best)
                 if nearest[j][1] == i and low < ratio * ratio * runner)
