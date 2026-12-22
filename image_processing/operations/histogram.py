"""Conteos de intensidad por canal en imágenes grises y RGB."""

from collections.abc import Callable
from concurrent.futures import CancelledError

import numpy as np

from image_processing.core.image import validate_image


Histogram = tuple[tuple[int, ...], ...]


def histogram(
    image: np.ndarray, *, cancelled: Callable[[], bool] | None = None
) -> Histogram:
    """Devuelve 256 conteos por canal, en orden gris o rojo, verde y azul."""
    validate_image(image)
    height, width = image.shape[:2]
    channels = 1 if image.ndim == 2 else 3
    counts = [[0] * 256 for _ in range(channels)]
    # La vista conserva los pasos de la matriz y devuelve enteros de Python.
    samples = memoryview(image)
    block_size = 16_384
    for y in range(height):
        for start in range(0, width, block_size):
            if cancelled is not None and cancelled():
                raise CancelledError
            end = min(start + block_size, width)
            if channels == 1:
                for x in range(start, end):
                    counts[0][samples[y, x]] += 1
            else:
                for x in range(start, end):
                    counts[0][samples[y, x, 0]] += 1
                    counts[1][samples[y, x, 1]] += 1
                    counts[2][samples[y, x, 2]] += 1
    return tuple(tuple(channel) for channel in counts)
