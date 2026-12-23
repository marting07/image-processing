"""Haar ortonormal separable con bandas de detalle por nivel."""

from math import isfinite, sqrt

import numpy as np

from .fourier import _check


_SCALE = 1 / sqrt(2)


def _validate(shape, levels):
    if not isinstance(shape, tuple) or len(shape) != 2:
        raise ValueError("Se requiere la forma (alto, ancho).")
    if any(type(n) is not int or not 1 <= n <= 512 for n in shape):
        raise ValueError("Se requieren de 1 a 512 muestras por eje.")
    if type(levels) is not int:
        raise TypeError("El número de niveles debe ser entero.")
    if not 0 <= levels <= 9 or any(n % (1 << levels) for n in shape):
        raise ValueError("Cada nivel debe dividir ambos ejes en mitades exactas.")


def band_at(shape, levels: int, x: int, y: int) -> tuple[int, str]:
    """Identifica la banda de un coeficiente en coordenadas del plano completo."""
    _validate(shape, levels)
    h, w = shape
    if type(x) is not int or type(y) is not int:
        raise TypeError("Las coordenadas deben ser enteras.")
    if not (0 <= x < w and 0 <= y < h):
        raise ValueError("Coordenadas fuera del plano.")
    for level in range(1, levels + 1):
        h //= 2
        w //= 2
        if x >= w:
            return level, "HH" if y >= h else "Hx"
        if y >= h:
            return level, "Hy"
    return levels, "LL"


def _pass(lines, inverse, cancelled):
    half = lines.shape[1] // 2
    # Espacio entre pares y distancia entre sus dos componentes.
    packed, interleaved = (1, half), (2, 1)
    read, offset = packed if inverse else interleaved
    write, gap = interleaved if inverse else packed
    values = [0.0] * (2 * half)
    for line in lines:
        _check(cancelled)
        for i in range(half):
            source, target = read * i, write * i
            # Escalar antes de sumar evita desbordar sumas que caben normalizadas.
            a = float(line[source]) * _SCALE
            b = float(line[source + offset]) * _SCALE
            values[target], values[target + gap] = a + b, a - b
        if not all(map(isfinite, values)):
            raise ValueError("La transformada contiene valores no finitos.")
        line[:] = values


def wavelet2d(plane: np.ndarray, levels: int, *, inverse=False, cancelled=None) -> np.ndarray:
    """Analiza o reconstruye un plano en float64 sin rellenar ni cuantizar."""
    if not isinstance(plane, np.ndarray) or plane.dtype not in (np.uint8, np.float64):
        raise TypeError("Se requiere una matriz NumPy de tipo uint8 o float64.")
    if type(inverse) is not bool:
        raise TypeError("El indicador de inversa debe ser booleano.")
    _validate(plane.shape, levels)
    _check(cancelled)
    result = np.array(plane, dtype=np.float64, copy=True)
    if levels == 0:
        for row in result:
            _check(cancelled)
            if not all(map(isfinite, row)):
                raise ValueError("El plano contiene valores no finitos.")
    h, w = result.shape
    for depth in reversed(range(levels)) if inverse else range(levels):
        active = result[:h >> depth, :w >> depth]
        rows, columns = active, active.T
        for lines in ((columns, rows) if inverse else (rows, columns)):
            _pass(lines, inverse, cancelled)
    return result
