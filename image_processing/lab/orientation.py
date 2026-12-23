"""Selección de una dirección en el espectro y en el dominio espacial."""

from math import cos, radians, sin, sqrt
from typing import NamedTuple

import numpy as np

from image_processing.operations.bands import image_bins
from image_processing.operations.fourier import _check, transform2d
from image_processing.operations.frequency_filter import apply_response
from image_processing.operations.gabor import gabor2d
from image_processing.operations.geometry import round_sample
from image_processing.operations.oriented_band import oriented_gain
from image_processing.operations.sample_values import finite_real


class OrientedResult(NamedTuple):
    response: np.ndarray
    gain: np.ndarray | None
    images: tuple[np.ndarray, ...]
    rms: float
    peak: float


def tuning(shape, frequency, degrees):
    """La dirección apunta a la normal de las franjas, con y hacia abajo."""
    f = finite_real(frequency, "La frecuencia")
    if not 0 < f <= 0.5:
        raise ValueError("La frecuencia debe estar en (0, 0.5] ciclos/píxel.")
    angle = radians(finite_real(degrees, "El ángulo"))
    fx, fy = f * cos(angle), f * sin(angle)
    u, v = image_bins(shape, fx, fy)
    return fx, fy, u, v


def _sample(value):
    return min(255, max(0, round_sample(value)))


def study(analysis, method, topic, frequency, degrees, sigma, *, cancelled=None):
    plane = analysis.plane
    h, w = plane.shape
    fx, fy, _, _ = tuning(plane.shape, frequency, degrees)
    if topic == "band":
        gain = oriented_gain(plane.shape, fx, fy, sigma, cancelled=cancelled)
        passed = apply_response(analysis.coefficients, gain, cancelled=cancelled)
        response = transform2d(passed, method, inverse=True, cancelled=cancelled)
    elif topic == "gabor":
        gain = None
        response = gabor2d(plane, fx, fy, sigma, cancelled=cancelled)
    else:
        raise ValueError("Práctica de orientación desconocida.")

    first, second, last = (np.empty(plane.shape, dtype=np.uint8) for _ in range(3))
    squares = peak = 0.0
    for y, row in enumerate(response):
        _check(cancelled)
        for x, item in enumerate(row):
            z = complex(item)
            size = abs(z)
            peak = max(peak, size)
            squares += size * size
            if gain is not None:
                first[(y+h//2) % h, (x+w//2) % w] = _sample(255 * float(gain[y, x]))
                second[y, x] = _sample(128 + 4 * z.real)
                last[y, x] = _sample(int(plane[y, x]) - z.real)
            else:
                first[y, x] = _sample(128 + 4 * z.real)
                second[y, x] = _sample(128 + 4 * z.imag)
                last[y, x] = _sample(4 * size)
    return OrientedResult(response, gain, (first, second, last),
                          sqrt(squares / plane.size), peak)
