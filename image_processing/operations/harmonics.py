"""Ejemplos de Calderón y síntesis de un periodo mediante coeficientes de la DFT."""

from collections.abc import Sequence

from .fourier import transform1d


FOUR = (1, 4, 1, 1)
PULSE = (1, 1, 1, 0, 0, 0, 0, 1, 1)
EIGHT = (3, 2, 1, 5, 9, 4, 7, 6)


def harmonic_sum(samples: Sequence[complex], count: int) -> tuple[complex, ...]:
    """Conserva las frecuencias 0 ≤ k < count sin añadir sus conjugadas."""
    return synthesize(transform1d(samples), count)


def synthesize(spectrum: Sequence[complex], count: int) -> tuple[complex, ...]:
    """Reconstruye un prefijo de los coeficientes en orden natural."""
    if type(count) is not int:
        raise TypeError("El número de coeficientes debe ser entero.")
    if not 0 <= count <= len(spectrum):
        raise ValueError("El número de coeficientes debe estar entre cero y N.")
    partial = tuple(spectrum[:count]) + (0j,) * (len(spectrum) - count)
    return transform1d(partial, "dft", inverse=True)


def operation_counts(n: int) -> tuple[int, int]:
    """Cuenta productos de la DFT y mariposas de la FFT para un vector."""
    if type(n) is not int:
        raise TypeError("La longitud debe ser entera.")
    if n < 1 or n & (n - 1):
        raise ValueError("La longitud debe ser una potencia de dos.")
    levels = n.bit_length() - 1
    return n * n, (n // 2) * levels
