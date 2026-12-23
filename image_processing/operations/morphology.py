"""Dilatación y erosión binarias con elemento centrado y extensión por ceros."""

from collections.abc import Callable
from concurrent.futures import CancelledError
from typing import NamedTuple

import numpy as np

from image_processing.core.image import validate_image


class MorphologyResult(NamedTuple):
    image: np.ndarray
    intermediate: np.ndarray | None


def footprint(shape: str, size: int) -> tuple[tuple[int, int], ...]:
    """Desplazamientos activos (dx, dy) respecto al centro (0, 0), por filas."""
    if not isinstance(shape, str) or type(size) is not int:
        raise TypeError("Se requieren una forma y un tamaño entero.")
    if shape not in ("square", "cross"):
        raise ValueError("El elemento debe ser un cuadrado o una cruz.")
    if size not in (1, 3, 5, 7):
        raise ValueError("El tamaño debe ser 1, 3, 5 o 7.")
    radius = size // 2
    axis = range(-radius, radius + 1)
    return tuple(
        (dx, dy) for dy in axis for dx in axis
        if shape == "square" or dx == 0 or dy == 0
    )


def _strips(shape, cancelled):
    """Permite cancelar también en imágenes de una sola fila larga."""
    height, width = shape
    for y in range(height):
        for start in range(0, width, 512):
            if cancelled is not None and cancelled():
                raise CancelledError
            yield y, range(start, min(start + 512, width))


def _filter(mask, offsets, dilate, cancelled):
    height, width = mask.shape
    source = memoryview(mask)
    output = np.empty(mask.shape, dtype=np.uint8)
    # Un blanco decide el OR. Un negro, incluso exterior, decide el AND.
    decisive = 255 if dilate else 0
    for y, columns in _strips(mask.shape, cancelled):
        for x in columns:
            for dx, dy in offsets:
                i, j = x + dx, y + dy
                value = source[j, i] if 0 <= i < width and 0 <= j < height else 0
                if value == decisive:
                    output[y, x] = decisive
                    break
            else:
                output[y, x] = 255 - decisive
    return output


def morphology(
    mask: np.ndarray,
    operation: str,
    shape: str,
    size: int,
    *,
    cancelled: Callable[[], bool] | None = None,
) -> MorphologyResult:
    """Procesa un plano de 0 y 255. Cada pasada conserva el dominio original.

    El intermedio guarda la primera pasada de apertura o cierre, o la dilatación
    para el borde exterior. Como el centro está activo, x − dilatación(x) vale
    0 o −255. Se muestra su magnitud en blanco sin desbordamiento de uint8.
    """
    validate_image(mask)
    if mask.ndim != 2:
        raise ValueError("La máscara binaria debe ser un plano.")
    if not isinstance(operation, str):
        raise TypeError("La operación debe ser una cadena.")
    if operation not in ("dilation", "erosion", "opening", "closing", "edge"):
        raise ValueError("Operación morfológica desconocida.")
    offsets = footprint(shape, size)
    for y, columns in _strips(mask.shape, cancelled):
        for x in columns:
            if int(mask[y, x]) not in (0, 255):
                raise ValueError("La máscara solo admite niveles 0 y 255.")

    dilate = operation in ("dilation", "closing", "edge")
    first = _filter(mask, offsets, dilate, cancelled)
    if operation in ("dilation", "erosion"):
        return MorphologyResult(first, None)
    if operation == "edge":
        result = np.empty(mask.shape, dtype=np.uint8)
        for y, columns in _strips(mask.shape, cancelled):
            for x in columns:
                result[y, x] = abs(int(mask[y, x]) - int(first[y, x]))
    else:
        result = _filter(first, offsets, not dilate, cancelled)
    return MorphologyResult(result, first)
