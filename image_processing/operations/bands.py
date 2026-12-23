"""Sintonización y separación de bandas para señales reales periódicas."""

from math import exp, remainder
from typing import NamedTuple

from .fourier import transform1d
from .sample_values import finite_real


def _length(n):
    if type(n) is not int:
        raise TypeError("La longitud debe ser entera.")
    if n < 1:
        raise ValueError("La longitud debe ser positiva.")


def tone_bin(n: int, frequency: float, sample_rate: float) -> float:
    """Índice con signo, sin plegar ni redondear la frecuencia en Hz."""
    _length(n)
    rate = finite_real(sample_rate, "La frecuencia de muestreo", positive=True)
    frequency = finite_real(frequency, "La frecuencia")
    if abs(frequency) > rate / 2:
        raise ValueError("La frecuencia excede Nyquist.")
    return n * (frequency / rate)


def image_bins(shape: tuple[int, int], fx: float, fy: float) -> tuple[float, float]:
    """De ciclos/píxel en (x, y) a (u, v) para un plano (alto, ancho)."""
    height, width = shape
    return tone_bin(width, fx, 1), tone_bin(height, fy, 1)


def band_gain(n: int, center: float, sigma: float) -> tuple[float, ...]:
    """Par gaussiano periódico. Centro y desviación estándar en bins."""
    _length(n)
    center = finite_real(center, "El centro")
    sigma = finite_real(sigma, "La desviación", positive=True)
    if abs(center) > n / 2:
        raise ValueError("El centro excede Nyquist.")

    def gaussian(offset):
        z = remainder(offset, n) / sigma
        return exp(-0.5 * z * z)

    scale = 1 + gaussian(2 * center)
    # Reflejar las muestras calculadas evita asimetrías por redondeo.
    half = [min(1.0, (gaussian(k - center) + gaussian(k + center)) / scale)
            for k in range(n // 2 + 1)]
    return tuple(half[min(k, n - k)] for k in range(n))


class Bands(NamedTuple):
    gain: tuple[float, ...]
    spectrum: tuple[complex, ...]
    passed: tuple[float, ...]
    rejected: tuple[float, ...]


def split_bands(samples, center: float, sigma: float) -> Bands:
    """Dos inversas independientes para comprobar paso + rechazo = entrada."""
    values = tuple(finite_real(x, "La muestra") for x in samples)
    n = len(values)
    gain = band_gain(n, center, sigma)
    method = "dft" if n & (n - 1) else "fft"
    spectrum = transform1d(values, method)

    def apply(weights):
        product = (x * h for x, h in zip(spectrum, weights, strict=True))
        return tuple(z.real for z in transform1d(product, method, inverse=True))

    return Bands(gain, spectrum, apply(gain), apply(1 - h for h in gain))
