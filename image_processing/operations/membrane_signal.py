"""Membrana 1D con extremos libres o cierre periódico."""

from math import pi, sin
from typing import NamedTuple

from .fourier import transform1d
from .sample_values import finite_real


class SignalStudy(NamedTuple):
    free: tuple[float, ...]
    periodic: tuple[float, ...]
    gain: tuple[float, ...]
    free_residual: float
    periodic_residual: float


def _thomas(data, weight):
    """Elimina de izquierda a derecha y sustituye desde el extremo libre."""
    rhs = list(data)
    ratios = []
    # Pivote = d + λ salvo en la última fila, donde falta el resorte derecho.
    d = 1.0
    for i in range(len(data) - 1):
        pivot = d + weight
        ratio = weight / pivot
        ratios.append(ratio)
        rhs[i + 1] += ratio * rhs[i]
        rhs[i] /= pivot
        # 1 + λ - λ²/pivot, sin restar dos valores casi iguales.
        d = 1.0 + ratio * d
    rhs[-1] /= d
    for i in reversed(range(len(ratios))):
        rhs[i] += ratios[i] * rhs[i + 1]
    return tuple(rhs)


def _residual(data, output, weight, *, periodic):
    maximum = 0.0
    n = len(data)
    for i, value in enumerate(output):
        laplacian = 0.0
        if periodic or i > 0:
            laplacian += value - output[i - 1]
        if periodic or i < n - 1:
            laplacian += value - output[(i + 1) % n]
        error = value - data[i] + weight * laplacian
        maximum = max(maximum, abs(finite_real(error, "El residuo")))
    return maximum


def signal_study(samples, weight: float) -> SignalStudy:
    """Compara ambos bordes sin cuantizar. La ganancia periódica empieza en DC."""
    weight = finite_real(weight, "El peso")
    if weight < 0:
        raise ValueError("El peso debe ser no negativo.")
    data = tuple(finite_real(value, "La muestra") for value in samples)
    n = len(data)
    if not n:
        raise ValueError("Se necesita al menos una muestra.")

    free = _thomas(data, weight)
    gain = tuple(
        1 / (1 + weight * (2 * sin(pi * min(k, n - k) / n)) ** 2)
        for k in range(n)
    )
    method = "dft" if n & (n - 1) else "fft"
    spectrum = transform1d(data, method)
    product = (spectrum[k] * gain[k] for k in range(n))
    periodic = tuple(z.real for z in transform1d(product, method, inverse=True))
    return SignalStudy(
        free, periodic, gain,
        _residual(data, free, weight, periodic=False),
        _residual(data, periodic, weight, periodic=True),
    )
