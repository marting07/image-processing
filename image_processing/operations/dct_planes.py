"""DCT-II ortonormal por columnas y filas. Continua en [0, 0]."""

from cmath import exp
from math import cos, isfinite, pi, sqrt

import numpy as np

from .dct import basis
from .fourier import _check, _fft, _roots


def _validate(plane):
    if not isinstance(plane, np.ndarray) or plane.dtype not in (np.uint8, np.float64):
        raise TypeError("Se requiere una matriz NumPy de tipo uint8 o float64.")
    if plane.ndim != 2 or min(plane.shape) < 1 or max(plane.shape) > 512:
        raise ValueError("Se requiere un plano de 1 a 512 muestras por eje.")


def _fast_line(n, inverse, cancelled):
    """Prepara una sola vez las tablas para todas las líneas del eje."""
    order = (*range(0, n, 2), *range(n - 1, 0, -2))
    roots = _roots(n, inverse, cancelled)
    rotation = [exp(1j * pi * k / (2 * n)) for k in range(n)]
    scale = [sqrt(1 / n)] + [sqrt(2 / n)] * (n - 1)

    def analysis(line):
        spectrum = _fft([line[i] for i in order], roots, cancelled)
        return [(z * rotation[k].conjugate()).real * scale[k]
                for k, z in enumerate(spectrum)]

    def synthesis(line):
        # La proyección complementaria k ↔ n-k da la parte imaginaria.
        a = [line[k] / scale[k] for k in range(n)]
        spectrum = [complex(a[0])]
        for k in range(1, n):
            spectrum.append(complex(a[k], -a[n-k]) * rotation[k])
        values = _fft(spectrum, roots, cancelled)
        result = [0.0] * n
        for i, z in zip(order, values):
            result[i] = z.real / n
        return result

    return synthesis if inverse else analysis


def _sum_line(n, inverse):
    weights = basis(n, kind=3 if inverse else 2)

    def transform(line):
        result = []
        for row in weights:
            total = 0.0
            for weight, value in zip(row, line):
                total += weight * value
            result.append(total)
        return result

    return transform


def _separable(plane, columns_first, inverse, fast, cancelled):
    _validate(plane)
    _check(cancelled)
    middle = np.empty(plane.shape, dtype=np.float64)
    output = np.empty(plane.shape, dtype=np.float64)
    source = plane
    for target, vertical in ((middle, columns_first), (output, not columns_first)):
        rows, destinations = (source.T, target.T) if vertical else (source, target)
        n = rows.shape[1]
        if fast and n >= 16 and n & (n - 1) == 0:
            transform = _fast_line(n, inverse, cancelled)
        else:
            transform = _sum_line(n, inverse)
        for row, destination in zip(rows, destinations):
            _check(cancelled)
            values = transform([float(value) for value in row])
            if not all(isfinite(value) for value in values):
                raise ValueError("La transformada contiene valores no finitos.")
            destination[:] = values
        source = target
    return middle, output


def dct2d(plane: np.ndarray, *, inverse=False, cancelled=None) -> np.ndarray:
    """Devuelve la DCT-II o su inversa en float64, sin cuantizar."""
    if type(inverse) is not bool:
        raise TypeError("El indicador de inversa debe ser booleano.")
    return _separable(plane, True, inverse, True, cancelled)[1]


def passes(plane: np.ndarray, *, columns_first=True) -> tuple[np.ndarray, np.ndarray]:
    """Muestra la primera pasada y la DCT-II completa por sumas de base."""
    if type(columns_first) is not bool:
        raise TypeError("El selector de orden debe ser booleano.")
    return _separable(plane, columns_first, False, False, None)


def direct2d(plane: np.ndarray) -> np.ndarray:
    """Referencia por suma doble independiente de las bases y de la FFT."""
    _validate(plane)
    h, w = plane.shape
    if max(h, w) > 16:
        raise ValueError("La suma doble admite hasta 16 muestras por eje.")
    output = np.empty(plane.shape, dtype=np.float64)
    for v in range(h):
        for u in range(w):
            total = 0.0
            for y in range(h):
                cy = cos(pi * (y + 0.5) * v / h)
                for x in range(w):
                    cx = cos(pi * (x + 0.5) * u / w)
                    total += float(plane[y, x]) * cy * cx
            if not isfinite(total):
                raise ValueError("La suma doble contiene valores no finitos.")
            output[v, u] = total * sqrt((1 if v == 0 else 2) * (1 if u == 0 else 2) / (h*w))
    return output
