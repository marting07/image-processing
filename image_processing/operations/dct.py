"""Sumas de cosenos reales de los apartados 6.1 y 6.2 de Calderón."""

from cmath import exp
from functools import lru_cache
from math import cos, isfinite, pi, sqrt, tau
from numbers import Real

from .fourier import transform1d


def _finite(value):
    if not isfinite(value):
        raise ValueError("La transformada requiere valores finitos.")
    return value


def _values(samples, inverse=False):
    if type(inverse) is not bool:
        raise TypeError("El indicador de inversa debe ser booleano.")
    values = []
    for value in samples:
        if isinstance(value, bool) or not isinstance(value, Real):
            raise TypeError("Se requieren muestras reales.")
        values.append(_finite(float(value)))
    if not values:
        raise ValueError("Se necesita al menos una muestra.")
    return tuple(values)


def even_extension(samples) -> tuple[float, ...]:
    """Extensión par circular de periodo 2N−1, con un único origen."""
    x = _values(samples)
    return x + x[:0:-1]


def odd_cosine(samples, *, inverse=False) -> tuple[float, ...]:
    """Suma (6.28) de periodo impar o su inversa (6.29)."""
    x = _values(samples, inverse)
    period = 2 * len(x) - 1
    result = []
    for k in range(len(x)):
        total = x[0]
        for n in range(1, len(x)):
            total += 2 * x[n] * cos(tau * (n * k % period) / period)
        result.append(_finite(total / period if inverse else total))
    return tuple(result)


def dct_ii_from_dft(samples) -> tuple[float, ...]:
    """Normaliza (6.31) tras corregir la fase del reflejo de periodo 2N."""
    x = _values(samples)
    size = len(x)
    spectrum = transform1d(x + x[::-1])
    result = []
    for k in range(size):
        raw = spectrum[k] * exp(-1j * pi * k / (2 * size))
        divisor = sqrt(4 * size if k == 0 else 2 * size)
        result.append(_finite(raw.real / divisor))
    return tuple(result)


def _validate(size, kind):
    if type(size) is not int or type(kind) is not int:
        raise TypeError("El tamaño y el tipo de DCT deben ser enteros.")
    if kind not in (1, 2, 3, 4):
        raise ValueError("El tipo de DCT debe ser I, II, III o IV.")
    if size < 1 or (kind == 1 and size < 2):
        raise ValueError("La DCT requiere al menos una muestra y la I requiere dos.")


def basis(size: int, kind: int = 2) -> tuple[tuple[float, ...], ...]:
    """Matriz ortonormal B[k][n] de análisis, con frecuencias en las filas."""
    _validate(size, kind)
    return _basis(size, kind)


@lru_cache(maxsize=8)
def _basis(size, kind):
    if kind == 3:
        return tuple(zip(*_basis(size, 2)))

    length = size - 1 if kind == 1 else size
    scale = sqrt(2 / length)
    rows = []
    for k in range(size):
        row = []
        for n in range(size):
            if kind == 1:
                weight = scale
                if k in (0, length):
                    weight /= sqrt(2)
                if n in (0, length):
                    weight /= sqrt(2)
                value = weight * cos(pi * k * n / length)
            elif kind == 2:
                value = 1 / sqrt(size) if k == 0 else scale * cos(pi * k * (n + 0.5) / size)
            else:
                value = scale * cos(pi * (k + 0.5) * (n + 0.5) / size)
            row.append(value)
        rows.append(tuple(row))
    return tuple(rows)


def dct(samples, kind: int = 2, *, inverse: bool = False) -> tuple[float, ...]:
    """DCT ortonormal por suma directa. Las inversas son I, III, II y IV."""
    x = _values(samples, inverse)
    _validate(len(x), kind)
    if inverse:
        kind = (1, 3, 2, 4)[kind - 1]
    matrix = _basis(len(x), kind)
    result = []
    for row in matrix:
        total = 0.0
        for value, weight in zip(x, row):
            total += value * weight
        result.append(_finite(total))
    return tuple(result)
