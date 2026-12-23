"""Vistas de la solución periódica a partir del análisis de Fourier activo."""

from math import sqrt
from typing import NamedTuple

import numpy as np

from image_processing.operations.fourier import _check
from image_processing.operations.geometry import round_sample
from image_processing.operations.membrane import Solution, solve_spectrum


class MembraneStudy(NamedTuple):
    solution: Solution
    image: np.ndarray
    difference: np.ndarray
    response: np.ndarray
    rms_change: float


def study(plane, spectrum, weight, method, *, cancelled=None):
    """Diferencia espacial en magnitud ×4 y H en escala lineal con continua centrada."""
    result = solve_spectrum(plane, spectrum, weight, method, cancelled=cancelled)
    h, w = plane.shape
    image, difference, response = (np.empty(plane.shape, dtype=np.uint8) for _ in range(3))
    for y in range(h):
        _check(cancelled)
        v = (y + h // 2) % h
        for x in range(w):
            f = float(result.values[y, x])
            image[y, x] = max(0, min(255, round_sample(f)))
            difference[y, x] = min(255, round_sample(4 * abs(f - int(plane[y, x]))))
            response[v, (x + w // 2) % w] = round_sample(255 * float(result.gain[y, x]))
    return MembraneStudy(result, image, difference, response, sqrt(result.final.fidelity / plane.size))
