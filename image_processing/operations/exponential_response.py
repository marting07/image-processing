"""Sumas geométricas y respuesta de sistemas discretos a exponenciales."""

from dataclasses import dataclass
import math

from .matrix import finite_real
from .sequence_filter import convolve
from .signals import exponential


@dataclass(frozen=True)
class CausalResponse:
    x: tuple[float, ...]
    h: tuple[float, ...]
    measured: tuple[float, ...]
    predicted: tuple[float, ...]
    residual: float


@dataclass(frozen=True)
class PeriodicResponse:
    x: tuple[complex, ...]
    measured: tuple[complex, ...]
    predicted: tuple[complex, ...]
    transfer: complex
    gain: float
    phase: float | None
    residual: float


def _integer(value: int) -> None:
    if isinstance(value, bool) or not isinstance(value, int):
        raise TypeError("Se requiere un índice entero.")


def _closed(ratio: float, terms: int) -> float:
    if ratio == 1:
        return float(terms)
    if 0.5 < ratio < 1.5:
        # Evitar la resta de potencias próximas a uno.
        return math.expm1(terms * math.log1p(ratio - 1)) / (ratio - 1)
    return (1 - ratio ** terms) / (1 - ratio)


def geometric_sums(ratio: float, last: int) -> tuple[float, float]:
    """Suma directa y fórmula cerrada desde el índice cero hasta last inclusive."""
    _integer(last)
    if last < 0:
        raise ValueError("El índice final debe ser no negativo.")
    ratio = finite_real(ratio)
    total = 0.0
    for k in range(last + 1):
        total += ratio ** k
    return finite_real(total), finite_real(_closed(ratio, last + 1))


def causal_response(alpha: float, beta: float, count: int) -> CausalResponse:
    """Primeras count muestras de la convolución de dos exponenciales causales."""
    _integer(count)
    if count < 1:
        raise ValueError("Se requiere al menos una muestra.")
    alpha, beta = finite_real(alpha), finite_real(beta)
    x = tuple(alpha ** n for n in range(count))
    h = tuple(beta ** n for n in range(count))
    measured = convolve(x, h, mode="full")[:count]
    # Factorizar la base de mayor magnitud mantiene la razón en [-1, 1].
    base, other = (alpha, beta) if abs(alpha) >= abs(beta) else (beta, alpha)
    ratio = other / base if base else 1.0
    predicted = tuple(finite_real(base ** n * _closed(ratio, n + 1)) for n in range(count))
    residual = max(abs(a - b) for a, b in zip(measured, predicted, strict=True))
    return CausalResponse(x, h, measured, predicted, residual)


def periodic_response(h: tuple[float, ...], count: int, harmonic: int) -> PeriodicResponse:
    """Filtra un tono de frecuencia harmonic/count ciclos por muestra con un FIR real."""
    _integer(count)
    _integer(harmonic)
    if count < 1 or not h:
        raise ValueError("Se requieren un periodo positivo y un filtro no vacío.")
    h = tuple(finite_real(value) for value in h)
    frequency = (harmonic % count) / count
    x = tuple(exponential(n, frequency) for n in range(count))
    measured = convolve(x, h, mode="periodic")
    transfer = 0j
    scale = 0.0
    for k, weight in enumerate(h):
        transfer += weight * exponential(-(k % count), frequency)
        scale += abs(weight)
    predicted = tuple(transfer * value for value in x)
    residual = max(abs(a - b) for a, b in zip(measured, predicted, strict=True))
    # x[0] = 1, así que la primera salida mide directamente el factor complejo.
    gain = abs(measured[0])
    phase = None if gain <= 1e-12 * scale else math.atan2(measured[0].imag, measured[0].real)
    return PeriodicResponse(x, measured, predicted, transfer, gain, phase, residual)
