"""Haar 1D por semisumas y semidiferencias, apartados 6.3 a 6.3.3."""

from collections.abc import Iterable
from math import sqrt

from .sample_values import finite_real


TABLE_65_SIGNAL = (56, 40, 8, 24, 48, 48, 40, 16)
type Row = tuple[float, ...]


def _row(samples: Iterable[float]) -> Row:
    values = tuple(finite_real(value, "La muestra") for value in samples)
    if not values:
        raise ValueError("Se requiere al menos una muestra.")
    return values


def _approximation_size(size: int, levels: int) -> int:
    if type(levels) is not int:
        raise TypeError("El número de niveles debe ser entero.")
    if not 1 <= levels < size.bit_length() or size % (1 << levels):
        raise ValueError("Se requieren niveles positivos y longitud múltiplo de 2^niveles.")
    return size >> levels


def haar_analysis(samples: Iterable[float], levels: int) -> tuple[Row, ...]:
    """Devuelve X₁ a X_L. Cada fila contiene A_j, D_j, …, D₁."""
    row = _row(samples)
    size = len(row)
    _approximation_size(size, levels)
    steps = []
    for _ in range(levels):
        half = size // 2
        output = list(row)
        for i in range(half):
            even = row[2 * i] * 0.5
            odd = row[2 * i + 1] * 0.5
            output[i] = even + odd
            output[half + i] = even - odd
        row = tuple(output)
        steps.append(row)
        size = half
    return tuple(steps)


def haar_synthesis(coefficients: Iterable[float], levels: int) -> tuple[Row, ...]:
    """Deshace un nivel por fila desde X_(L−1) hasta la señal reconstruida."""
    row = _row(coefficients)
    half = _approximation_size(len(row), levels)
    steps = []
    for _ in range(levels):
        output = list(row)
        for i in range(half):
            low, high = row[i], row[half + i]
            output[2 * i] = finite_real(low + high)
            output[2 * i + 1] = finite_real(low - high)
        row = tuple(output)
        steps.append(row)
        half *= 2
    return tuple(steps)


def threshold_details(
    coefficients: Iterable[float], levels: int, threshold: float
) -> Row:
    """Anula detalles de magnitud menor o igual al umbral y conserva A_L."""
    row = _row(coefficients)
    start = _approximation_size(len(row), levels)
    threshold = finite_real(threshold, "El umbral")
    if threshold < 0:
        raise ValueError("El umbral debe ser no negativo.")
    return row[:start] + tuple(
        0.0 if abs(value) <= threshold else value for value in row[start:]
    )


def count_nonzero(coefficients: Iterable[float]) -> int:
    """Cuenta valores distintos de cero, incluida la aproximación."""
    return sum(value != 0 for value in _row(coefficients))


def signal_rmse(original: Iterable[float], restored: Iterable[float]) -> float:
    """Error cuadrático medio en raíz, en unidades de la señal."""
    reference = _row(original)
    errors = []
    for x, y in zip(reference, _row(restored), strict=True):
        errors.append(abs(finite_real(x - y)))
    scale = max(errors)
    if scale == 0:
        return 0.0
    total = 0.0
    for error in errors:
        total += (error / scale) ** 2
    return scale * sqrt(total / len(reference))
