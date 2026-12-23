"""Dos cálculos independientes por propiedad de la DFT, sin centrar ni cuantizar."""

from cmath import exp, isfinite
from math import gcd, tau

from .fourier import _values, transform1d
from .sequence_filter import convolve

IDENTITIES = {
    "5.5.1": "Periodicidad · k y k + N",
    "5.5.2": "Linealidad compleja",
    "5.5.3": "Retardo circular de 3 muestras",
    "5.5.4": "Desplazamiento de 2 frecuencias",
    "5.5.5": "Conjugación",
    "5.5.6": "Inversión temporal",
    "5.5.7": "Escalamiento coprimo",
    "5.5.7b": "Escalamiento con solapamiento",
    "5.5.8": "Convolución circular",
    "5.5.9": "Producto puntual",
    "5.5.10": "Diferencia temporal",
    "5.5.11": "Diferencia en frecuencia",
    "5.5.11b": "Derivada respecto a ω",
    "5.5.12": "Simetría hermítica de la parte real",
    "5.5.13": "Energía de Parseval",
}

Vector = tuple[complex, ...]


def _spectrum(x: Vector, omega: float) -> complex:
    """Espectro de soporte finito sin reducir ω a los índices de la DFT."""
    total = 0j
    for n, value in enumerate(x):
        total += value * exp(-1j * omega * n)
    return total


def _energy(x: Vector) -> complex:
    total = 0j
    for value in x:
        total += value * value.conjugate()
    return total


def _compare(key: str, x: Vector, delay: int) -> tuple[Vector, Vector]:
    size = len(x)
    indices = range(size)
    step = 1j * tau / size
    if key == "5.5.12":
        x = tuple(complex(z.real) for z in x)
    spectrum = transform1d(x)

    if key == "5.5.1":
        return spectrum, tuple(_spectrum(x, tau * (k + size) / size) for k in indices)

    if key in ("5.5.2", "5.5.8", "5.5.9"):
        y = (1 + 0j, 2j, -1 + 0j)[:size] + (0j,) * max(0, size - 3)
        other = transform1d(y)
        if key == "5.5.2":
            a, b = 1 + 2j, -1j
            mixed = tuple(a * x[n] + b * y[n] for n in indices)
            return transform1d(mixed), tuple(a * spectrum[k] + b * other[k] for k in indices)
        if key == "5.5.8":
            direct = convolve(x, y, "periodic")
            return transform1d(direct), tuple(spectrum[k] * other[k] for k in indices)
        product = tuple(x[n] * y[n] for n in indices)
        circular = convolve(spectrum, other, "periodic")
        return transform1d(product), tuple(z / size for z in circular)

    if key == "5.5.3":
        shifted = tuple(x[(n - delay) % size] for n in indices)
        return transform1d(shifted), tuple(
            exp(-step * delay * k) * spectrum[k] for k in indices
        )
    if key == "5.5.4":
        modulated = tuple(exp(step * 2 * n) * x[n] for n in indices)
        return transform1d(modulated), tuple(spectrum[(k - 2) % size] for k in indices)
    if key == "5.5.5":
        conjugated = tuple(z.conjugate() for z in x)
        return transform1d(conjugated), tuple(spectrum[-k].conjugate() for k in indices)
    if key == "5.5.6":
        reversed_x = tuple(x[-n] for n in indices)
        return transform1d(reversed_x), tuple(spectrum[-k] for k in indices)
    if key in ("5.5.7", "5.5.7b"):
        factor = 2
        if key == "5.5.7":
            while gcd(factor, size) != 1:
                factor += 1
        else:
            while factor < size and size % factor:
                factor += 1
        scaled = tuple(x[factor * n % size] for n in indices)
        # Cada tono p contribuye a la casilla a·p, aun cuando ya esté ocupada.
        folded = [0j] * size
        for p, value in enumerate(spectrum):
            folded[factor * p % size] += value
        return transform1d(scaled), tuple(folded)
    if key == "5.5.10":
        difference = tuple(x[n] - x[n - 1] for n in indices)
        return transform1d(difference), tuple(
            (1 - exp(-step * k)) * spectrum[k] for k in indices
        )
    if key == "5.5.11":
        weighted = tuple((1 - exp(step * n)) * x[n] for n in indices)
        return transform1d(weighted), tuple(spectrum[k] - spectrum[k - 1] for k in indices)
    if key == "5.5.11b":
        h = 1e-5
        weighted = tuple(-1j * n * x[n] for n in indices)
        differences = []
        for k in indices:
            omega = tau * k / size
            differences.append((_spectrum(x, omega + h) - _spectrum(x, omega - h)) / (2 * h))
        return transform1d(weighted), tuple(differences)
    if key == "5.5.12":
        return spectrum, tuple(spectrum[-k].conjugate() for k in indices)
    if key == "5.5.13":
        return (_energy(x),), (_energy(spectrum) / size,)
    raise ValueError("Propiedad de Fourier desconocida.")


def identity(key: str, samples, *, delay: int = 3) -> tuple[Vector, Vector]:
    """Contrasta ambos lados en orden natural. Solo 5.5.3 usa el retardo entero."""
    if type(delay) is not int:
        raise TypeError("El retardo debe ser entero.")
    x = _values(samples)
    left, right = _compare(key, x, delay % len(x))
    if not all(isfinite(z) for side in (left, right) for z in side):
        raise ValueError("El resultado de la identidad debe ser finito.")
    return left, right
