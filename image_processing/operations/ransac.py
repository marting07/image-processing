"""Homografía robusta por consenso de muestras aleatorias (RANSAC)."""

from collections.abc import Callable
from concurrent.futures import CancelledError
from math import ceil, hypot, log
from random import Random
from typing import NamedTuple

from .homography import estimate_homography
from .matrix import Matrix, project


SAMPLE = 4
MAX_TRIALS, CONFIDENCE = 1000, 0.99
REFITS = 10


class Consensus(NamedTuple):
    """inliers contiene los índices de las parejas que apoyan la matriz."""

    matrix: Matrix
    inliers: tuple[int, ...]
    trials: int


def trials_needed(share: float, confidence: float = CONFIDENCE) -> int:
    """Muestras necesarias para que una de ellas sea correcta con esa confianza."""
    if not 0 <= share <= 1 or not 0 < confidence < 1:
        raise ValueError("Se requieren una fracción de 0 a 1 y una confianza entre 0 y 1.")
    good = share ** SAMPLE
    if good >= 1:
        return 1
    if good < 1e-9:
        return MAX_TRIALS
    return min(MAX_TRIALS, max(1, ceil(log(1 - confidence) / log(1 - good))))


def support(h: Matrix, source, target, tolerance: float) -> tuple[int, ...]:
    """Parejas cuyo destino queda a tolerance píxeles o menos del predicho."""
    output = []
    for i, ((x, y), (u, v)) in enumerate(zip(source, target, strict=True)):
        p = project(h, x, y)
        if p is not None and hypot(p[0] - u, p[1] - v) <= tolerance:
            output.append(i)
    return tuple(output)


def _fit(source, target, chosen):
    return estimate_homography([source[i] for i in chosen], [target[i] for i in chosen]).matrix


def ransac(source, target, tolerance: float = 3.0, *, seed: int = 0,
           cancelled: Callable[[], bool] | None = None) -> Consensus:
    """Prueba cuartetos al azar y reajusta con todas las parejas del mejor consenso."""
    if len(source) != len(target) or len(source) < SAMPLE:
        raise ValueError("Se requieren al menos cuatro parejas.")
    if not tolerance > 0:
        raise ValueError("La tolerancia debe ser positiva.")
    random, count = Random(seed), len(source)
    best, matrix, needed, trials = (), None, MAX_TRIALS, 0
    while trials < needed:
        if cancelled is not None and cancelled():
            raise CancelledError
        trials += 1
        try:
            h = _fit(source, target, random.sample(range(count), SAMPLE))
        except ValueError:  # Tres puntos alineados o repetidos no fijan la homografía.
            continue
        inliers = support(h, source, target, tolerance)
        if len(inliers) > len(best):
            best, matrix = inliers, h
            needed = trials_needed(len(best) / count)
    if matrix is None:
        raise ValueError("Ninguna muestra fija una homografía.")
    for _ in range(REFITS):
        try:
            h = _fit(source, target, best)
        except ValueError:
            break
        inliers = support(h, source, target, tolerance)
        if len(inliers) < len(best):
            break
        matrix, stable, best = h, inliers == best, inliers
        if stable:
            break
    return Consensus(matrix, best, trials)
