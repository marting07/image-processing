"""Transformadas de Fourier separables sobre un plano de muestras."""

from cmath import exp, isfinite
from collections.abc import Callable
from concurrent.futures import CancelledError
from math import tau
from numbers import Complex

import numpy as np


def _check(cancelled):
    if cancelled is not None and cancelled():
        raise CancelledError()


def _roots(size, inverse, cancelled):
    """Una vuelta basta para evaluar cualquier exponente entero módulo N."""
    angle = (1j if inverse else -1j) * tau / size
    roots = []
    for k in range(size):
        if k % 8192 == 0:
            _check(cancelled)
        roots.append(exp(angle * k))
    return roots


def _dft(samples, roots, cancelled):
    size = len(samples)
    result = []
    # Agrupar frecuencias limita el trabajo entre consultas de cancelación.
    interval = max(1, 8192 // size)
    for k in range(size):
        if k % interval == 0:
            _check(cancelled)
        total = 0j
        for start in range(0, size, 8192):
            if start:
                _check(cancelled)
            for n in range(start, min(start + 8192, size)):
                total += samples[n] * roots[k * n % size]
        result.append(total)
    return result


def _fft(samples, roots, cancelled, stages=None):
    """Radix 2 iterativa con diezmado en el tiempo."""
    size = len(samples)
    # Avanzar el índice con acarreo desde el bit más significativo.
    reverse = 0
    for i in range(1, size):
        if i % 8192 == 0:
            _check(cancelled)
        bit = size // 2
        while reverse & bit:
            reverse ^= bit
            bit >>= 1
        reverse |= bit
        if i < reverse:
            samples[i], samples[reverse] = samples[reverse], samples[i]

    if stages is not None:
        stages.append(tuple(samples))

    # Cada mariposa combina las transformadas de pares e impares.
    span = 2
    while span <= size:
        half = span // 2
        step = size // span
        for start in range(0, size, span):
            if start % 8192 == 0:
                _check(cancelled)
            for j in range(half):
                if j and j % 8192 == 0:
                    _check(cancelled)
                i = start + j
                even = samples[i]
                odd = samples[i + half] * roots[j * step]
                samples[i] = even + odd
                samples[i + half] = even - odd
        if stages is not None:
            stages.append(tuple(samples))
        span *= 2
    return samples


def transform2d(
    data: np.ndarray,
    method: str = "fft",
    *,
    inverse: bool = False,
    cancelled: Callable[[], bool] | None = None,
) -> np.ndarray:
    """Devuelve un plano complex128 independiente, con la continua en [0, 0].

    La DFT admite cualquier tamaño positivo. La FFT requiere que ambas
    dimensiones sean potencias de dos. La directa usa signo negativo y
    la inversa usa signo positivo y divide por el número total de muestras.
    """
    if not isinstance(data, np.ndarray) or data.dtype not in (np.uint8, np.complex128):
        raise TypeError("Se requiere una matriz NumPy de tipo uint8 o complex128.")
    if data.ndim != 2 or 0 in data.shape:
        raise ValueError("Se requiere un plano de altura y ancho positivos.")
    if not isinstance(method, str):
        raise TypeError("El método debe ser una cadena.")
    if method not in ("fft", "dft"):
        raise ValueError("El método debe ser fft o dft.")
    if type(inverse) is not bool:
        raise TypeError("El indicador de inversa debe ser booleano.")
    if method == "fft" and any(n & (n - 1) for n in data.shape):
        raise ValueError("La FFT requiere alto y ancho potencias de dos.")

    _check(cancelled)
    transform = _fft if method == "fft" else _dft
    output = np.empty(data.shape, dtype=np.complex128)
    roots = []
    # La segunda pasada recorre columnas sobre la misma matriz de salida.
    for source, target in ((data, output), (output.T, output.T)):
        size = source.shape[1]
        if len(roots) != size:
            roots = _roots(size, inverse, cancelled)
        for row, destination in zip(source, target):
            _check(cancelled)
            values = transform([complex(x) for x in row], roots, cancelled)
            if inverse:
                for i in range(size):
                    values[i] /= size
            if not all(isfinite(value) for value in values):
                raise ValueError("La transformada contiene valores no finitos.")
            destination[:] = values
    return output


def _values(samples):
    values = []
    for value in samples:
        if isinstance(value, bool) or not isinstance(value, Complex):
            raise TypeError("Se requieren muestras reales o complejas.")
        if not isfinite(value):
            raise ValueError("Se requieren muestras finitas.")
        values.append(complex(value))
    if not values:
        raise ValueError("Se necesita al menos una muestra.")
    return values


def transform1d(samples, method="dft", *, inverse=False) -> tuple[complex, ...]:
    """Un vector es una sola fila. La segunda pasada tiene longitud uno."""
    row = np.array([_values(samples)], dtype=np.complex128)
    return tuple(complex(z) for z in transform2d(row, method, inverse=inverse)[0])


def fft_stages(samples) -> tuple[tuple[complex, ...], ...]:
    """Observa la permutación inicial y cada etapa del mismo motor radix 2."""
    values = _values(samples)
    n = len(values)
    if n & (n - 1):
        raise ValueError("La FFT requiere una potencia de dos.")
    stages = []
    _fft(values, _roots(n, False, None), None, stages)
    if not all(isfinite(z) for z in values):
        raise ValueError("La transformada contiene valores no finitos.")
    return tuple(stages)
