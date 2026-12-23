"""Convolución circular con una gaussiana modulada en cuadratura."""

from cmath import isfinite
from math import ceil, cos, exp, sin, tau

import numpy as np

from .fourier import _check


def kernel1d(frequency: float, sigma: float) -> tuple[complex, ...]:
    """Pesos de −ceil(3σ) a +ceil(3σ), con frecuencia en ciclos por muestra."""
    if type(frequency) not in (int, float) or type(sigma) not in (int, float):
        raise TypeError("La frecuencia y sigma deben ser reales.")
    if not -0.5 <= frequency <= 0.5 or not 0.5 <= sigma <= 6:
        raise ValueError("Se requiere frecuencia en [−0.5, 0.5] y sigma en [0.5, 6].")
    radius = ceil(3 * sigma)
    weights = []
    mass = 0.0
    for offset in range(-radius, radius + 1):
        envelope = exp(-0.5 * (offset / sigma) ** 2)
        mass += envelope
        angle = tau * frequency * offset
        weights.append(envelope * complex(cos(angle), sin(angle)))
    return tuple(weight / mass for weight in weights)


def _validate(data, ndim):
    if not isinstance(data, np.ndarray) or data.dtype not in (np.uint8, np.float64, np.complex128):
        raise TypeError("Se requiere un arreglo uint8, float64 o complex128.")
    if data.ndim != ndim or not data.size:
        raise ValueError(f"Se requiere un arreglo no vacío de {ndim} dimensiones.")


def _lines(lines, kernel, cancelled):
    # Prolongar cada línea por ambos extremos incluso si el radio supera su largo.
    radius = len(kernel) // 2
    taps = tuple(enumerate(reversed(kernel)))
    for line in lines:
        _check(cancelled)
        samples = line.tolist()
        size = len(samples)
        padded = [samples[i % size] for i in range(-radius, size + radius)]
        for i in range(size):
            if i and i % 512 == 0:
                _check(cancelled)
            total = 0j
            for j, weight in taps:
                total += weight * padded[i + j]
            if not isfinite(total):
                raise ValueError("Respuesta de Gabor no finita.")
            line[i] = total


def gabor1d(samples: np.ndarray, frequency: float, sigma: float, *, cancelled=None) -> np.ndarray:
    """Filtra una secuencia periódica y conserva las dos componentes."""
    _validate(samples, 1)
    kernel = kernel1d(frequency, sigma)
    _check(cancelled)
    result = np.array(samples, dtype=np.complex128, copy=True)
    _lines((result,), kernel, cancelled)
    return result


def _direct(plane, horizontal, vertical, cancelled):
    """Referencia para planos pequeños mediante la suma doble completa."""
    height, width = plane.shape
    radius = len(horizontal) // 2
    taps = [
        (dy, dx, hy * hx)
        for dy, hy in enumerate(vertical, -radius)
        for dx, hx in enumerate(horizontal, -radius)
    ]
    result = np.empty(plane.shape, dtype=np.complex128)
    for y in range(height):
        for x in range(width):
            if x % 16 == 0:
                _check(cancelled)
            total = 0j
            for dy, dx, weight in taps:
                total += weight * complex(plane[(y - dy) % height, (x - dx) % width])
            if not isfinite(total):
                raise ValueError("Respuesta de Gabor no finita.")
            result[y, x] = total
    return result


def gabor2d(
    plane: np.ndarray, fx: float, fy: float, sigma: float, *, direct=False, cancelled=None
) -> np.ndarray:
    """Filtra por filas y columnas o por suma doble. El plano se indexa [y, x]."""
    _validate(plane, 2)
    if type(direct) is not bool:
        raise TypeError("El indicador de cálculo directo debe ser booleano.")
    horizontal = kernel1d(fx, sigma)
    vertical = kernel1d(fy, sigma)
    _check(cancelled)
    if direct:
        return _direct(plane, horizontal, vertical, cancelled)
    result = np.array(plane, dtype=np.complex128, copy=True)
    _lines(result, horizontal, cancelled)
    _lines(result.T, vertical, cancelled)
    return result
