"""Par de gaussianas conjugadas sobre la rejilla periódica de Fourier."""

from math import exp

import numpy as np

from image_processing.operations.bands import image_bins
from image_processing.operations.fourier import _check
from image_processing.operations.sample_values import finite_real


def _axis(n, center, sigma):
    """Una vuelta por eje, con distancias en ciclos por píxel."""
    def lobe(index):
        delta = ((index - center + n/2) % n - n/2) / n
        return exp(-0.5 * (delta / sigma)**2)

    return [lobe(i) for i in range(n)], lobe(-center)


def oriented_gain(shape, fx, fy, sigma, *, cancelled=None):
    """Ganancia real par. La segunda campana es el reflejo circular de la primera."""
    u, v = image_bins(shape, fx, fy)
    sigma = finite_real(sigma, "El ancho", positive=True)
    if not 0.0001 <= sigma <= 0.5:
        raise ValueError("El ancho debe estar entre 0,0001 y 0,5 ciclos por píxel.")
    h, w = shape
    _check(cancelled)
    gx, overlap_x = _axis(w, u, sigma)
    gy, overlap_y = _axis(h, v, sigma)
    norm = 1 + overlap_x * overlap_y
    gain = np.empty(shape, dtype=np.float64)
    for y in range(h):
        _check(cancelled)
        a, b = gy[y], gy[-y]
        for x in range(w):
            gain[y, x] = min(1.0, (a * gx[x] + b * gx[-x]) / norm)
    return gain
