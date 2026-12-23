"""Membrana periódica con diferencias de primer orden en ambos ejes."""

from math import isfinite
from typing import NamedTuple

import numpy as np

from ..core.image import validate_image
from .fourier import _check, transform2d
from .matrix import finite_real
from .wiener import laplacian_response


class Energy(NamedTuple):
    """Sumas sin normalizar. Solo el total incluye el peso de la rugosidad."""

    fidelity: float
    roughness: float
    total: float


class Solution(NamedTuple):
    values: np.ndarray
    gain: np.ndarray
    residual: np.ndarray
    max_residual: float
    max_imaginary: float
    initial: Energy
    final: Energy


def _energy(fidelity, roughness, weight):
    total = fidelity + weight * roughness
    if not isfinite(total):
        raise ValueError("La energía excede la precisión disponible.")
    return Energy(fidelity, roughness, total)


def _measure(plane, values, weight, cancelled):
    """Evalúa la energía y la mitad de su gradiente espacial sin usar el espectro."""
    height, width = plane.shape
    residual = np.empty(plane.shape, dtype=np.float64)
    original = fidelity = roughness = maximum = 0.0
    for y in range(height):
        for x in range(width):
            if x % 512 == 0:
                _check(cancelled)
            g = float(plane[y, x])
            f = float(values[y, x])
            original += (g - float(plane[y, x - 1]))**2 + (g - float(plane[y - 1, x]))**2
            fidelity += (f - g)**2
            left = f - float(values[y, x - 1])
            up = f - float(values[y - 1, x])
            roughness += left**2 + up**2

            right = f - float(values[y, (x + 1) % width])
            down = f - float(values[(y + 1) % height, x])
            r = (f - g) + weight * (left + right + up + down)
            residual[y, x] = r
            maximum = max(maximum, abs(r))
    return residual, maximum, _energy(0.0, original, weight), _energy(fidelity, roughness, weight)


def _validate(plane, weight):
    validate_image(plane)
    if plane.ndim != 2:
        raise ValueError("Se requiere un plano en escala de grises.")
    weight = finite_real(weight)
    if weight < 0:
        raise ValueError("El peso de la membrana debe ser no negativo.")
    return weight


def solve(plane: np.ndarray, weight: float, method: str = "fft", *, cancelled=None) -> Solution:
    """Resuelve (I + λL)f = g en un plano uint8 con borde periódico.

    La ganancia conserva la continua en [0, 0]. La reconstrucción y el
    residuo con signo se entregan en float64 antes de cuantizar.
    """
    weight = _validate(plane, weight)
    spectrum = transform2d(plane, method, cancelled=cancelled)
    return solve_spectrum(plane, spectrum, weight, method, cancelled=cancelled)


def solve_spectrum(
    plane: np.ndarray,
    spectrum: np.ndarray,
    weight: float,
    method: str = "fft",
    *,
    cancelled=None,
) -> Solution:
    """Reutiliza la DFT sin centrar de plane. El llamador garantiza su vigencia."""
    weight = _validate(plane, weight)
    if not isinstance(spectrum, np.ndarray) or spectrum.dtype != np.complex128:
        raise TypeError("Se requiere un espectro complex128.")
    if spectrum.shape != plane.shape:
        raise ValueError("La forma del espectro debe coincidir con la imagen.")
    _check(cancelled)
    filtered = np.empty(plane.shape, dtype=np.complex128)
    # Reutilizar el plano de L para H. La penalización es de primer orden.
    gain = laplacian_response(plane.shape, cancelled=cancelled)
    height, width = plane.shape
    for v in range(height):
        for u in range(width):
            if u % 512 == 0:
                _check(cancelled)
            denominator = 1 + weight * float(gain[v, u])
            if not isfinite(denominator):
                raise ValueError("El denominador excede la precisión disponible.")
            h = 1 / denominator
            gain[v, u] = h
            z = complex(spectrum[v, u])
            if not (isfinite(z.real) and isfinite(z.imag)):
                raise ValueError("El espectro debe contener valores finitos.")
            filtered[v, u] = h * z

    inverse = transform2d(filtered, method, inverse=True, cancelled=cancelled)
    del filtered
    values = np.empty(plane.shape, dtype=np.float64)
    max_imaginary = 0.0
    for y in range(height):
        for x in range(width):
            if x % 512 == 0:
                _check(cancelled)
            z = complex(inverse[y, x])
            values[y, x] = z.real
            max_imaginary = max(max_imaginary, abs(z.imag))
    del inverse
    residual, maximum, initial, final = _measure(plane, values, weight, cancelled)
    return Solution(values, gain, residual, maximum, max_imaginary, initial, final)
