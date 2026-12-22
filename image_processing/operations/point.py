"""Transformaciones puntuales de intensidad para imágenes grises y RGB."""

from collections.abc import Callable
from concurrent.futures import CancelledError

import numpy as np

from image_processing.core.image import validate_image


def _apply_table(
    image: np.ndarray, table: bytearray, cancelled: Callable[[], bool] | None
) -> np.ndarray:
    """Recorre por fila y por bloque los bytes de una copia contigua.

    Cada muestra uint8 ocupa un byte. La vista permite leerla como entero
    de Python y reemplazarla individualmente sin tocar la imagen de entrada.
    """
    height, width = image.shape[:2]
    output = image.copy(order="C")
    samples = memoryview(output).cast("B")
    channels = 1 if image.ndim == 2 else 3
    row_size = width * channels
    block_size = 16_384 * channels
    for y in range(height):
        end = (y + 1) * row_size
        for start in range(y * row_size, end, block_size):
            if cancelled is not None and cancelled():
                raise CancelledError
            for i in range(start, min(start + block_size, end)):
                samples[i] = table[samples[i]]
    return output


def brightness(
    image: np.ndarray, delta: int, *, cancelled: Callable[[], bool] | None = None
) -> np.ndarray:
    """Suma un entero de −255 a 255 a cada muestra y satura entre 0 y 255."""
    validate_image(image)
    if type(delta) is not int:
        raise TypeError("El ajuste de brillo debe ser un entero.")
    if not -255 <= delta <= 255:
        raise ValueError("El ajuste de brillo debe estar entre -255 y 255.")

    table = bytearray(256)
    for value in range(256):
        table[value] = min(255, max(0, value + delta))
    return _apply_table(image, table, cancelled)


def negative(
    image: np.ndarray, *, cancelled: Callable[[], bool] | None = None
) -> np.ndarray:
    """Devuelve el complemento de cada muestra respecto de 255."""
    validate_image(image)
    table = bytearray(256)
    for value in range(256):
        table[value] = 255 - value
    return _apply_table(image, table, cancelled)
