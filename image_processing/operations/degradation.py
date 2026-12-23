"""Degradación conocida por convolución circular y ruido gaussiano aditivo."""

from collections.abc import Callable
from concurrent.futures import CancelledError
from math import cos, log, sqrt, tau
from random import Random
from typing import NamedTuple

import numpy as np

from .frequency_filter import frequency_response
from .spatial_filter import spatial_filter


class Degradation(NamedTuple):
    """Planos float64 sin cuantizar y respuesta real con continua en [0, 0]."""

    blurred: np.ndarray
    observed: np.ndarray
    transfer: np.ndarray


def degrade(
    plane: np.ndarray,
    kind: str,
    size: int,
    sigma: float,
    seed: int = 76,
    *,
    cancelled: Callable[[], bool] | None = None,
) -> Degradation:
    """Suaviza un plano uint8 por media o binomial y añade ruido en niveles de gris."""
    if type(sigma) not in (int, float):
        raise TypeError("La desviación estándar debe ser un número real.")
    if not 0 <= sigma <= 50:
        raise ValueError("La desviación estándar debe estar entre 0 y 50 niveles.")
    if type(seed) is not int:
        raise TypeError("La semilla debe ser entera.")

    blurred = spatial_filter(plane, kind, False, size=size, cancelled=cancelled)
    transfer = frequency_response(plane.shape, kind, False, size=size, cancelled=cancelled)
    if sigma == 0:
        return Degradation(blurred, blurred.copy(), transfer)

    rng = Random(seed)
    observed = np.empty(plane.shape, dtype=np.float64)
    height, width = plane.shape
    for y in range(height):
        for x in range(width):
            if x % 512 == 0 and cancelled is not None and cancelled():
                raise CancelledError
            # Box–Muller como en 8D. El argumento del logaritmo pertenece a (0, 1].
            radius = sqrt(-2 * log(1 - rng.random()))
            noise = sigma * radius * cos(tau * rng.random())
            observed[y, x] = float(blurred[y, x]) + noise
    return Degradation(blurred, observed, transfer)
