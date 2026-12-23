"""Muestreo ideal de señales continuas (§5.10). Tiempo en s y frecuencia en Hz."""

import cmath
from collections.abc import Iterable, Mapping
from math import ceil, isfinite, remainder
from numbers import Complex
from typing import NamedTuple

from .sample_values import finite_real


class SpectralLine(NamedTuple):
    hz: float
    weight: complex


class Replicas(NamedTuple):
    base: tuple[float, ...]
    sampled: tuple[float, ...]
    overlap: float


def periodic_lines(
    period: float, coefficients: Mapping[int, complex]
) -> tuple[SpectralLine, ...]:
    """Convierte cada coeficiente de serie c[k] en el peso de δ(f − k/period)."""
    period = finite_real(period, "Periodo", positive=True)
    lines = []
    for k, weight in coefficients.items():
        if type(k) is not int:
            raise TypeError("El índice armónico debe ser entero.")
        if isinstance(weight, bool) or not isinstance(weight, Complex):
            raise TypeError("El coeficiente debe ser numérico.")
        if not cmath.isfinite(weight) or not isfinite(k / period):
            raise ValueError("La línea debe tener frecuencia y peso finitos.")
        lines.append(SpectralLine(k / period, complex(weight)))
    return tuple(sorted(lines, key=lambda line: line.hz))


def comb_lines(period: float, order: int) -> tuple[SpectralLine, ...]:
    """Muestra los armónicos −order…order de un peine de impulsos de área uno."""
    period = finite_real(period, "Periodo", positive=True)
    if type(order) is not int:
        raise TypeError("El orden debe ser entero.")
    if order < 0:
        raise ValueError("El orden debe ser no negativo.")
    return periodic_lines(period, {k: 1 / period for k in range(-order, order + 1)})


def _side(distance: float, bandwidth: float, rate: float) -> float:
    """Suma los triángulos de un lado con distancias d, d + fs, d + 2fs, …"""
    if distance >= bandwidth:
        return 0.0
    count = ceil((bandwidth - distance) / rate)
    first = 1 - distance / bandwidth
    last = 1 - (distance + (count - 1) * rate) / bandwidth
    return count * ((first + last) / 2)


def replicas(frequencies: Iterable[float], bandwidth: float, rate: float) -> Replicas:
    """Triángulo de semiancho B, suma periódica escalada por fs y solape en Hz."""
    bandwidth = finite_real(bandwidth, "Semiancho", positive=True)
    rate = finite_real(rate, "Frecuencia de muestreo", positive=True)
    if not isfinite(2 * bandwidth) or not isfinite(bandwidth / rate):
        raise ValueError("Escalas fuera del intervalo numérico.")
    base, sampled = [], []
    for frequency in frequencies:
        f = finite_real(frequency, "Frecuencia")
        base.append(max(0.0, 1 - abs(f) / bandwidth))
        # Medir desde el centro más próximo evita perder distancias negativas pequeñas.
        near = abs(remainder(f, rate))
        total = _side(near, bandwidth, rate) + _side(rate - near, bandwidth, rate)
        sampled.append(rate * total)
    return Replicas(tuple(base), tuple(sampled), max(0.0, 2 * bandwidth - rate))
