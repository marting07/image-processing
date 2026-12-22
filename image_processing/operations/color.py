"""Transformaciones de color por píxel."""

from collections.abc import Callable
from concurrent.futures import CancelledError

import numpy as np

from image_processing.core.image import validate_image


def gray_value(red: int, green: int, blue: int) -> int:
    """Redondea el promedio de tres muestras. Los restos posibles son 0, 1 y 2."""
    return (int(red) + int(green) + int(blue) + 1) // 3


def to_grayscale(image: np.ndarray, *, cancelled: Callable[[], bool] | None = None) -> np.ndarray:
    """Devuelve una copia gris o el promedio RGB al entero más cercano."""
    validate_image(image)
    if image.ndim == 2:
        return image.copy()

    height, width, _ = image.shape
    output = np.empty((height, width), dtype=np.uint8)
    for y in range(height):
        if cancelled is not None and cancelled():
            raise CancelledError
        for x in range(width):
            output[y, x] = gray_value(image[y, x, 0], image[y, x, 1], image[y, x, 2])
    return output


def extract_channel(image: np.ndarray, channel: int) -> np.ndarray:
    """Copia en una matriz gris el canal rojo (0), verde (1) o azul (2)."""
    validate_image(image)
    if image.ndim != 3:
        raise ValueError("La extracción de canales requiere una imagen RGB.")
    if type(channel) is not int:
        raise TypeError("El canal debe ser un entero.")
    if not 0 <= channel <= 2:
        raise ValueError("El canal debe ser 0, 1 o 2.")
    return image[:, :, channel].copy()
