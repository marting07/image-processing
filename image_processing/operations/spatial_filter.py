"""Referencia espacial de los filtros de frecuencia con extensión periódica."""

from collections.abc import Callable
from concurrent.futures import CancelledError

import numpy as np

from image_processing.core.image import validate_image
from image_processing.operations.neighborhood import horizontal_sums, normalization, weights


def _periodic(center: int, length: int, kernel: tuple[int, ...]):
    """Cada coeficiente cuenta, incluso si varios caen en la misma muestra."""
    radius = len(kernel) // 2
    return [((center + radius - i) % length, w) for i, w in enumerate(kernel)]


def spatial_filter(
    plane: np.ndarray,
    kind: str,
    high: bool,
    *,
    size: int = 5,
    cancelled: Callable[[], bool] | None = None,
) -> np.ndarray:
    """Convolución circular en float64, o entrada menos bajas si high es True."""
    validate_image(plane)
    if plane.ndim != 2:
        raise ValueError("Se requiere un solo plano.")
    if type(high) is not bool:
        raise TypeError("El selector de altas debe ser booleano.")
    kernel = weights(kind, size)
    divisor = normalization(kernel)
    height, width = plane.shape
    source = memoryview(plane)
    output = np.empty(plane.shape, dtype=np.float64)
    destination = memoryview(output)

    # Limitar las sumas horizontales a una franja y las filas de la ventana.
    for start in range(0, width, 512):
        if cancelled is not None and cancelled():
            raise CancelledError
        columns = [_periodic(x, width, kernel) for x in range(start, min(start + 512, width))]
        cache = {}
        for y in range(height):
            if cancelled is not None and cancelled():
                raise CancelledError
            neighbors = _periodic(y, height, kernel)
            cache = {i: cache[i] for i, _ in neighbors if i in cache}
            rows = []
            for i, weight in neighbors:
                if i not in cache:
                    if cancelled is not None and cancelled():
                        raise CancelledError
                    cache[i] = horizontal_sums(source, i, columns)
                rows.append((cache[i], weight))

            for j in range(len(columns)):
                total = 0
                for row, weight in rows:
                    total += row[j] * weight
                low = total / divisor
                x = start + j
                destination[y, x] = source[y, x] - low if high else low
    return output
