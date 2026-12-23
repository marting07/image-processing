"""Sumas 1D sin normalización. Los dos operandos empiezan en el índice cero."""

import cmath
from collections.abc import Sequence
from numbers import Complex, Real
from typing import NamedTuple

from .signals import delta

Scalar = float | complex
Signal = tuple[Scalar, ...]


class Term(NamedTuple):
    """Un sumando, con el índice solicitado y la fuente tras aplicar el borde."""

    k: int
    index: int
    source: int | None
    sample: Scalar
    weight: Scalar
    product: Scalar


def _finite(value: Scalar) -> Scalar:
    if not cmath.isfinite(value):
        raise ValueError("Las muestras y los resultados deben ser finitos.")
    return value


def _signal(values: Sequence[Scalar]) -> Signal:
    samples = []
    for value in values:
        if isinstance(value, bool) or not isinstance(value, Complex):
            raise TypeError("Se requieren muestras reales o complejas.")
        samples.append(_finite(float(value) if isinstance(value, Real) else complex(value)))
    if not samples:
        raise ValueError("Se requiere al menos una muestra.")
    return tuple(samples)


def indices(size: int, width: int, method: str, mode: str = "full") -> range:
    """Índices físicos de salida. El recorte conserva el origen de la entrada."""
    if type(size) is not int or type(width) is not int:
        raise TypeError("Las longitudes deben ser enteras.")
    if size < 1 or width < 1:
        raise ValueError("Las longitudes deben ser positivas.")
    if method not in ("correlation", "convolution"):
        raise ValueError("Método desconocido.")
    if mode in ("same", "periodic"):
        return range(size)
    if mode != "full":
        raise ValueError("Modo de soporte desconocido.")
    if method == "correlation":
        return range(1 - width, size)
    return range(size + width - 1)


def _terms(x: Signal, h: Signal, n: int, method: str, mode: str):
    correlation = method == "correlation"
    for k, coefficient in enumerate(h):
        index = n + k if correlation else n - k
        source = index % len(x) if mode == "periodic" else index
        if not 0 <= source < len(x):
            source = None
        sample = 0.0 if source is None else x[source]
        weight = coefficient.conjugate() if correlation else coefficient
        yield Term(k, index, source, sample, weight, _finite(sample * weight))


def terms(
    x: Sequence[Scalar], h: Sequence[Scalar], n: int, method: str, mode: str = "full"
) -> tuple[Term, ...]:
    """Incluye todos los pesos, aun si leen ceros fuera de la señal."""
    if type(n) is not int:
        raise TypeError("El índice debe ser entero.")
    if n not in indices(len(x), len(h), method, mode):
        raise ValueError("Índice fuera del soporte de salida.")
    return tuple(_terms(_signal(x), _signal(h), n, method, mode))


def _filter(x: Signal, h: Signal, method: str, mode: str) -> Signal:
    result = []
    for n in indices(len(x), len(h), method, mode):
        total = 0.0
        for term in _terms(x, h, n, method, mode):
            total += term.product
        result.append(_finite(total))
    return tuple(result)


def correlate(x: Sequence[Scalar], h: Sequence[Scalar], mode: str = "full") -> Signal:
    """Σ conj(h[k]) x[n+k]. Un rezago positivo busca h a la derecha."""
    return _filter(_signal(x), _signal(h), "correlation", mode)


def convolve(x: Sequence[Scalar], h: Sequence[Scalar], mode: str = "full") -> Signal:
    """Σ h[k] x[n−k]. La muestra h[0] multiplica a x[n]."""
    return _filter(_signal(x), _signal(h), "convolution", mode)


def maxima(values: Sequence[float], start: int = 0) -> tuple[int, ...]:
    """Todos los índices de máximo global real, por igualdad exacta."""
    if type(start) is not int:
        raise TypeError("El origen debe ser entero.")
    samples = _signal(values)
    positions = []
    best = -float("inf")
    for n, value in enumerate(samples, start):
        if isinstance(value, complex):
            raise TypeError("Se requieren valores reales para ordenar los máximos.")
        if value > best:
            best = value
            positions.clear()
        if value == best:
            positions.append(n)
    return tuple(positions)


def reconstruct(x: Sequence[Scalar]) -> Signal:
    """Superpone los impulsos x[k] δ[n−k] en la ventana de entrada."""
    samples = _signal(x)
    result = [0.0] * len(samples)
    for k, weight in enumerate(samples):
        for n in range(len(samples)):
            result[n] += weight * delta(n - k)
    return tuple(result)
