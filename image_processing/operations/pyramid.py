"""Pirámide binomial y muestreo para registro y flujo óptico."""

from collections.abc import Callable
from concurrent.futures import CancelledError

import numpy as np

from image_processing.core.image import validate_image


def _halve_rows(image, cancelled):
    """Binomial con réplica y decimación en columnas. Transpone para el otro eje."""
    height, width = image.shape
    result = np.empty(((width + 1) // 2, height), dtype=np.float64)
    source, target = memoryview(image), memoryview(result)
    last = width - 1
    for y in range(height):
        if cancelled is not None and cancelled():
            raise CancelledError
        for x in range(0, width, 2):
            target[x // 2, y] = (
                source[y, max(0, x - 2)] + 4 * source[y, max(0, x - 1)]
                + 6 * source[y, x] + 4 * source[y, min(last, x + 1)]
                + source[y, min(last, x + 2)]
            ) / 16
    return result


def pyramid(
    image: np.ndarray, cancelled: Callable[[], bool] | None = None, *, levels: int = 5,
) -> list[np.ndarray]:
    """Conserva el plano original y reduce por dos mientras ambos ejes midan al menos 32."""
    validate_image(image)
    if image.ndim != 2:
        raise ValueError("Se requiere un plano de gris.")
    if type(levels) is not int:
        raise TypeError("El número de niveles debe ser entero.")
    if not 1 <= levels <= 5:
        raise ValueError("Elija de 1 a 5 niveles.")
    planes = [image]
    while min(image.shape) >= 32 and len(planes) < levels:
        image = _halve_rows(_halve_rows(image, cancelled), cancelled)
        planes.append(image)
    return planes


def sample(source: memoryview, x: float, y: float) -> float:
    """Interpola sin cuantizar. El llamador garantiza 0 ≤ x < ancho−1 y 0 ≤ y < alto−1."""
    i, j = int(x), int(y)
    u, v = x - i, y - j
    upper = (1 - u) * source[j, i] + u * source[j, i + 1]
    lower = (1 - u) * source[j + 1, i] + u * source[j + 1, i + 1]
    return (1 - v) * upper + v * lower
