"""Experimentos 2D de Fourier. Origen en [0, 0], índices de fila antes de columna."""

from math import cos, log, sqrt, tau
from random import Random
from typing import NamedTuple

import numpy as np

from .fourier import transform1d, transform2d
from .spectrum import _validate_complex


def row_pass(plane: np.ndarray) -> np.ndarray:
    """Conserva el estado intermedio R[y,u] para inspección."""
    _validate_complex(plane)
    rows = np.empty(plane.shape, dtype=np.complex128)
    for y, row in enumerate(plane):
        rows[y, :] = transform1d(row)
    return rows


def cosine_plane() -> np.ndarray:
    """Ejemplo 5.7.1. Diez ciclos verticales y veinte horizontales."""
    size = 128
    plane = np.empty((size, size), dtype=np.complex128)
    for y in range(size):
        for x in range(size):
            plane[y, x] = cos(tau * (10*y + 20*x) / size)
    return plane


def shifted_rows(seed: int = 5712) -> np.ndarray:
    """Fila normal por Box–Muller. Cada fila sucesiva gira un paso a la derecha."""
    rng = Random(seed)
    size = 64
    plane = np.empty((size, size), dtype=np.complex128)
    for x in range(size):
        radius = sqrt(-2 * log(1 - rng.random()))
        plane[0, x] = radius * cos(tau * rng.random())
    for y in range(1, size):
        for x in range(size):
            plane[y, x] = plane[y-1, (x-1) % size]
    return plane


class Comparison(NamedTuple):
    direct: np.ndarray
    spectral: np.ndarray
    error: float


def compare_convolution(plane: np.ndarray, kernel: np.ndarray, *, linear: bool) -> Comparison:
    """Suma directa frente a DFT de dos planos con origen superior izquierdo.

    En modo periódico pliega el núcleo en la rejilla de entrada. La salida
    lineal incluye toda la cola. Los límites acotan la suma de referencia.
    """
    _validate_complex(plane)
    _validate_complex(kernel)
    if type(linear) is not bool:
        raise TypeError("El selector de convolución debe ser booleano.")
    if max(plane.shape) > 64 or max(kernel.shape) > 9:
        raise ValueError("En la práctica se admiten planos de hasta 64 y núcleos de hasta 9 por eje.")
    h, w = plane.shape
    kh, kw = kernel.shape
    shape = (h + kh - 1, w + kw - 1) if linear else (h, w)
    height, width = shape
    padded = np.zeros(shape, dtype=np.complex128)
    padded[:h, :w] = plane
    weights = np.zeros(shape, dtype=np.complex128)
    for j in range(kh):
        for i in range(kw):
            weights[j % height, i % width] += complex(kernel[j, i])
    method = "fft" if all(n & (n - 1) == 0 for n in shape) else "dft"
    product = transform2d(padded, method)
    response = transform2d(weights, method)
    for y in range(height):
        for x in range(width):
            product[y, x] = complex(product[y, x]) * complex(response[y, x])
    spectral = transform2d(product, method, inverse=True)
    direct = np.empty(shape, dtype=np.complex128)
    error = 0.0
    for y in range(height):
        for x in range(width):
            value = 0j
            for j in range(kh):
                for i in range(kw):
                    if linear and not (0 <= y-j < h and 0 <= x-i < w):
                        continue
                    source = complex(plane[(y-j) % h, (x-i) % w])
                    value += source * complex(kernel[j, i])
            direct[y, x] = value
            error = max(error, abs(value - complex(spectral[y, x])))
    return Comparison(direct, spectral, error)
