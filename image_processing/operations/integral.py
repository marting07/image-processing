"""Prefijos de un plano gris y sumas exactas en rectángulos inclusivos."""

from collections.abc import Callable
from concurrent.futures import CancelledError

import numpy as np

from image_processing.core.image import validate_image


def _plane_size(plane: np.ndarray) -> tuple[int, int]:
    validate_image(plane)
    if plane.ndim != 2:
        raise ValueError("Se requiere un plano gris.")
    height, width = plane.shape
    return width, height


def _table_size(table: np.ndarray) -> tuple[int, int]:
    if not isinstance(table, np.ndarray) or table.dtype != np.int64:
        raise TypeError("Se requiere una tabla de prefijos int64.")
    if table.ndim != 2 or min(table.shape) < 2:
        raise ValueError("La tabla debe incluir una fila y una columna adicionales.")
    height, width = table.shape
    return width - 1, height - 1


def _rectangle(width: int, height: int, x0: int, y0: int, x1: int, y1: int) -> None:
    if any(type(i) is not int for i in (x0, y0, x1, y1)):
        raise TypeError("Las coordenadas deben ser enteras.")
    if not (0 <= x0 <= x1 < width and 0 <= y0 <= y1 < height):
        raise ValueError("Rectángulo invertido o fuera de la imagen.")


def _radii(rx: int, ry: int) -> None:
    if type(rx) is not int or type(ry) is not int:
        raise TypeError("Los radios deben ser enteros.")
    if rx < 0 or ry < 0:
        raise ValueError("Los radios deben ser no negativos.")


def integral_image(
    plane: np.ndarray, *, cancelled: Callable[[], bool] | None = None,
) -> np.ndarray:
    """Construye P[y+1,x+1] con el prefijo hasta (x,y) y ceros arriba e izquierda."""
    width, height = _plane_size(plane)
    if 255 * width * height > 2**63 - 1:
        raise OverflowError("La suma máxima de la imagen excede int64.")
    table = np.zeros((height + 1, width + 1), dtype=np.int64)
    # memoryview lee enteros Python, incluso en vistas con paso negativo.
    source, prefix = memoryview(plane), memoryview(table)
    for y in range(height):
        if cancelled is not None and cancelled():
            raise CancelledError
        row_sum = 0
        for x in range(width):
            row_sum += source[y, x]
            prefix[y + 1, x + 1] = prefix[y, x + 1] + row_sum
    return table


def _terms(
    prefix: memoryview, x0: int, y0: int, x1: int, y1: int,
) -> tuple[int, int, int, int]:
    return (prefix[y1 + 1, x1 + 1], prefix[y0, x1 + 1],
            prefix[y1 + 1, x0], prefix[y0, x0])


def rectangle_terms(
    table: np.ndarray, x0: int, y0: int, x1: int, y1: int,
) -> tuple[int, int, int, int]:
    """Lee A, B, C y D sin aplicar signos en la tabla de integral_image."""
    _rectangle(*_table_size(table), x0, y0, x1, y1)
    return _terms(memoryview(table), x0, y0, x1, y1)


def rectangle_sum(table: np.ndarray, x0: int, y0: int, x1: int, y1: int) -> int:
    """Suma en tiempo constante desde (x0,y0) hasta (x1,y1), ambos incluidos."""
    a, b, c, d = rectangle_terms(table, x0, y0, x1, y1)
    return a - b - c + d


def direct_sum(
    plane: np.ndarray, x0: int, y0: int, x1: int, y1: int,
    *, cancelled: Callable[[], bool] | None = None,
) -> int:
    """Referencia independiente que recorre los píxeles del rectángulo."""
    _rectangle(*_plane_size(plane), x0, y0, x1, y1)
    source = memoryview(plane)
    total = 0
    for y in range(y0, y1 + 1):
        if cancelled is not None and cancelled():
            raise CancelledError
        for x in range(x0, x1 + 1):
            total += source[y, x]
    return total


def clipped_box(
    width: int, height: int, x: int, y: int, rx: int, ry: int,
) -> tuple[int, int, int, int]:
    """Recorta la caja centrada en (x,y) y devuelve x0, y0, x1, y1."""
    if type(width) is not int or type(height) is not int:
        raise TypeError("Las dimensiones deben ser enteras.")
    _rectangle(width, height, x, y, x, y)
    _radii(rx, ry)
    return (max(0, x - rx), max(0, y - ry),
            min(width - 1, x + rx), min(height - 1, y + ry))


def box_sums(
    table: np.ndarray, rx: int, ry: int, *, cancelled: Callable[[], bool] | None = None,
) -> np.ndarray:
    """Convolución de caja sin normalizar, con ceros fuera de la imagen."""
    width, height = _table_size(table)
    _radii(rx, ry)
    rx, ry = min(rx, width - 1), min(ry, height - 1)
    output = np.empty((height, width), dtype=np.int64)
    prefix, target = memoryview(table), memoryview(output)
    for y in range(height):
        if cancelled is not None and cancelled():
            raise CancelledError
        y0, y1 = max(0, y - ry), min(height - 1, y + ry)
        for x in range(width):
            x0, x1 = max(0, x - rx), min(width - 1, x + rx)
            a, b, c, d = _terms(prefix, x0, y0, x1, y1)
            target[y, x] = a - b - c + d
    return output
