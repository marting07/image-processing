"""Señales reales y complejas sin cuantización. Tiempo en s y frecuencia en Hz."""

from collections.abc import Callable
from fractions import Fraction
import math


def _finite(*values: float) -> None:
    if not all(math.isfinite(value) for value in values):
        raise ValueError("Los parámetros y las muestras deben ser finitos.")


def sample[T](signal: Callable[[float], T], indices: range, interval: float) -> tuple[T, ...]:
    """Evalúa x[n] = x(n Δt) en los índices enteros de una ventana."""
    _finite(interval)
    if interval <= 0:
        raise ValueError("El periodo de muestreo debe ser positivo.")
    return tuple(signal(n * interval) for n in indices)


def sinusoid(t: float, amplitude: float, frequency: float, phase: float) -> float:
    """Coseno de fase inicial dada en radianes."""
    _finite(t, amplitude, frequency, phase)
    return amplitude * math.cos(math.tau * frequency * t + phase)


def exponential(t: float, frequency: float) -> complex:
    """Exponencial de módulo uno con ángulo 2πft."""
    _finite(t, frequency)
    angle = math.tau * frequency * t
    return complex(math.cos(angle), math.sin(angle))


def pulse(t: float, width: float) -> float:
    """Rectángulo de área uno sobre [−ancho/2, ancho/2)."""
    _finite(t, width)
    if width <= 0 or not math.isfinite(1 / width):
        raise ValueError("El pulso necesita un ancho positivo con inverso finito.")
    return 1 / width if -width / 2 <= t < width / 2 else 0.0


def delta(n: int) -> int:
    """Impulso de Kronecker en el origen discreto."""
    if type(n) is not int:
        raise TypeError("La delta discreta requiere un índice entero.")
    return int(n == 0)


def step(t: float) -> int:
    """Escalón con el origen incluido."""
    _finite(t)
    return int(t >= 0)


def harmonic_period(rates: tuple[int, ...]) -> float:
    """Periodo en s de componentes presentes con frecuencias angulares enteras."""
    if not rates or any(type(rate) is not int or rate <= 0 for rate in rates):
        raise ValueError("Se requieren frecuencias angulares enteras positivas.")
    divisor = 0
    for rate in rates:
        while rate:
            divisor, rate = rate, divisor % rate
    return math.tau / divisor


def discrete_period(frequency: Fraction, interval: Fraction) -> int:
    """Periodo mínimo en muestras del coseno de fase cero con datos exactos."""
    if not isinstance(frequency, Fraction) or not isinstance(interval, Fraction):
        raise TypeError("Usa fracciones exactas para la frecuencia y el paso.")
    if interval <= 0:
        raise ValueError("El periodo de muestreo debe ser positivo.")
    return (frequency * interval).denominator


def parity(values: tuple[float, ...]) -> tuple[tuple[float, ...], tuple[float, ...]]:
    """Devuelve partes par e impar de una ventana real indexada de −M a M."""
    if len(values) % 2 == 0:
        raise ValueError("La ventana debe tener longitud impar y centro en n = 0.")
    even = []
    odd = []
    for value, reflected in zip(values, reversed(values)):
        _finite(value)
        a, b = float(value) / 2, float(reflected) / 2
        even.append(a + b)
        odd.append(a - b)
    return tuple(even), tuple(odd)
