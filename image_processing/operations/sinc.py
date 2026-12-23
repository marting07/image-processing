"""Interpolación cardinal y ejemplos de Calderón, §§5.10.4–5.10.5."""

from collections.abc import Sequence
from math import floor, pi, sin

from .sample_values import finite_real
from .signals import sample


def sinc(u: float) -> float:
    """Sinc normalizada, con ceros exactos en los enteros distintos de cero."""
    u = finite_real(u)
    if u == 0:
        return 1.0
    if u.is_integer():
        return 0.0
    return sin(pi * u) / (pi * u)


def _sum(samples: Sequence[float], position: float, indices: range) -> float:
    size = len(samples)
    if size == 0:
        raise ValueError("Se necesita al menos una muestra.")
    if position.is_integer():
        n = int(position)
        return finite_real(samples[n % size]) if n in indices else 0.0

    total = 0.0
    for n in indices:
        total += finite_real(samples[n % size]) * sinc(position - n)
    return total


def interpolate(samples: Sequence[float], position: float, radius: int) -> float:
    """Suma periódica sin renormalizar para |posición − n| ≤ radio, en muestras."""
    if type(radius) is not int:
        raise TypeError("El radio debe ser entero.")
    if radius < 1:
        raise ValueError("El radio debe ser positivo.")
    position = finite_real(position)
    left = floor(position)
    first = left - radius + (0 if position.is_integer() else 1)
    return _sum(samples, position, range(first, left + radius + 1))


def printed_interpolate(samples: Sequence[float], position: float) -> float:
    """Ventana fija del código impreso, desde −3N hasta 3N − 1."""
    position = finite_real(position)
    limit = 3 * len(samples)
    return _sum(samples, position, range(-limit, limit))


def squared_sine(t: float) -> float:
    """Señal continua de los ejemplos 2 y 3, con t en segundos."""
    return sin(10 * pi * finite_real(t)) ** 2


def squared_sine_samples(period: float) -> tuple[float, ...]:
    """Las 128 muestras con uno de los dos pasos temporales del ejemplo 2."""
    period = finite_real(period)
    if period not in (5 / 256, 5 / 128):
        raise ValueError("El periodo del ejemplo debe ser 5/256 o 5/128 s.")
    return sample(squared_sine, range(128), period)
