"""Ruido sal y pimienta y mediana sobre ventanas recortadas (7.9)."""

from collections.abc import Callable
from concurrent.futures import CancelledError
from random import Random
from typing import NamedTuple

import numpy as np

from image_processing.core.image import validate_image


WINDOW_SIZES = (1, 3, 5, 7)


class ImpulseNoise(NamedTuple):
    image: np.ndarray
    salt: int
    pepper: int


class FilterComparison(NamedTuple):
    median: np.ndarray
    mean: np.ndarray


def _validate_plane(plane: np.ndarray) -> None:
    validate_image(plane)
    if plane.ndim != 2:
        raise ValueError("Se requiere un solo plano.")


def impulse_noise(
    plane: np.ndarray,
    probability: float,
    seed: int = 79,
    *,
    cancelled: Callable[[], bool] | None = None,
) -> ImpulseNoise:
    """Cuenta los impulsos sorteados, incluso si coinciden con la intensidad previa."""
    _validate_plane(plane)
    if type(probability) not in (int, float):
        raise TypeError("La probabilidad debe ser un número real.")
    if not 0 <= probability <= 1:
        raise ValueError("La probabilidad debe estar entre 0 y 1.")
    if type(seed) is not int:
        raise TypeError("La semilla debe ser entera.")

    rng = Random(seed)
    image = plane.copy()
    height, width = plane.shape
    salt = pepper = 0
    for y in range(height):
        for x in range(width):
            if x % 512 == 0 and cancelled is not None and cancelled():
                raise CancelledError
            p, q = rng.random(), rng.random()
            if probability > 0 and p <= probability:
                if q < 0.5:
                    image[y, x] = 0
                    pepper += 1
                else:
                    image[y, x] = 255
                    salt += 1
    return ImpulseNoise(image, salt, pepper)


def _radius(size: int) -> int:
    if type(size) is not int:
        raise TypeError("El tamaño debe ser entero.")
    if size not in WINDOW_SIZES:
        raise ValueError("El tamaño debe ser 1, 3, 5 o 7.")
    return size // 2


def _quicksort(values: list[int], left: int, right: int) -> None:
    """Partición descendente en tres grupos para no reordenar los empates."""
    pivot = values[(left + right) // 2]
    first = i = left
    last = right
    while i <= last:
        if values[i] > pivot:
            values[first], values[i] = values[i], values[first]
            first += 1
            i += 1
        elif values[i] < pivot:
            values[i], values[last] = values[last], values[i]
            last -= 1
        else:
            i += 1
    if first - left > 1:
        _quicksort(values, left, first - 1)
    if right - last > 1:
        _quicksort(values, last + 1, right)


def _window(source: memoryview, x: int, y: int, radius: int) -> tuple[list[int], int]:
    height, width = source.shape
    columns = range(max(0, x - radius), min(width, x + radius + 1))
    values = []
    total = 0
    for row in range(max(0, y - radius), min(height, y + radius + 1)):
        for column in columns:
            value = source[row, column]
            values.append(value)
            total += value
    _quicksort(values, 0, len(values) - 1)
    return values, total


def window_values(plane: np.ndarray, x: int, y: int, size: int) -> tuple[int, ...]:
    """Muestras válidas de mayor a menor alrededor de la columna x y la fila y."""
    _validate_plane(plane)
    if type(x) is not int or type(y) is not int:
        raise TypeError("Las coordenadas deben ser enteras.")
    height, width = plane.shape
    if not (0 <= x < width and 0 <= y < height):
        raise ValueError("El centro debe estar dentro de la imagen.")
    values, _ = _window(memoryview(plane), x, y, _radius(size))
    return tuple(values)


def compare_filters(
    plane: np.ndarray,
    size: int,
    *,
    cancelled: Callable[[], bool] | None = None,
) -> FilterComparison:
    """Mediana inferior uint8 y media float64 sin redondear sobre los mismos vecinos."""
    _validate_plane(plane)
    radius = _radius(size)
    height, width = plane.shape
    source = memoryview(plane)
    median = np.empty(plane.shape, dtype=np.uint8)
    mean = np.empty(plane.shape, dtype=np.float64)
    for y in range(height):
        for x in range(width):
            if x % 512 == 0 and cancelled is not None and cancelled():
                raise CancelledError
            values, total = _window(source, x, y, radius)
            n = len(values)
            median[y, x] = values[n // 2]
            mean[y, x] = total / n
    return FilterComparison(median, mean)
