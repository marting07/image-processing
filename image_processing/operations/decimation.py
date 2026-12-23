"""Diezmado en ambos ejes sobre una extensión periódica del plano."""

from collections.abc import Callable
from concurrent.futures import CancelledError
from math import sqrt
from typing import NamedTuple

import numpy as np

from image_processing.core.image import validate_image
from image_processing.operations.fourier import transform2d
from image_processing.operations.spectrum import signed_frequency


class Reduced(NamedTuple):
    raw: np.ndarray
    filtered: np.ndarray
    rms: float
    peak: float


def reduce_plane(plane: np.ndarray, factor: int, offset: int = 0, *,
                 cancelled: Callable[[], bool] | None = None) -> Reduced:
    """Compara dos rejillas idénticas. El corte excluye el nuevo Nyquist."""
    validate_image(plane)
    if plane.ndim != 2:
        raise ValueError("Elige un único plano para el muestreo.")
    if type(factor) is not int or type(offset) is not int:
        raise TypeError("El factor y el desplazamiento deben ser enteros.")
    if factor not in (2, 4, 8) or not 0 <= offset < factor:
        raise ValueError("Se requiere un factor de 2, 4 u 8 y una fase de 0 a M−1.")
    if any(n > 512 or n < factor or n & (n-1) for n in plane.shape):
        raise ValueError("Se requieren ejes potencia de dos entre M y 512.")
    h, w = plane.shape
    rows, cols = h // factor, w // factor
    spectrum = transform2d(plane, cancelled=cancelled)
    reject = tuple(2 * abs(signed_frequency(u, w)) >= cols for u in range(w))
    for v, line in enumerate(spectrum):
        if cancelled is not None and cancelled():
            raise CancelledError
        if 2 * abs(signed_frequency(v, h)) >= rows:
            line[:] = 0
        else:
            for u in range(w):
                if reject[u]:
                    line[u] = 0
    low = transform2d(spectrum, inverse=True, cancelled=cancelled)
    raw = plane[offset::factor, offset::factor].copy()
    filtered = np.empty(raw.shape, dtype=np.float64)
    squares = peak = 0.0
    for y in range(rows):
        if cancelled is not None and cancelled():
            raise CancelledError
        for x in range(cols):
            value = float(low[offset+y*factor, offset+x*factor].real)
            filtered[y, x] = value
            difference = int(raw[y, x]) - value
            squares += difference * difference
            peak = max(peak, abs(difference))
    return Reduced(raw, filtered, sqrt(squares / (rows * cols)), peak)
