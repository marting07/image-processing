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


def compose_rgb(red: np.ndarray, green: np.ndarray, blue: np.ndarray) -> np.ndarray:
    """Copia tres planos uint8 del mismo tamaño en una imagen RGB independiente."""
    planes = (red, green, blue)
    for plane in planes:
        validate_image(plane)
        if plane.ndim != 2:
            raise ValueError("Cada canal debe ser un plano bidimensional.")
        if plane.shape != red.shape:
            raise ValueError("Los tres planos deben tener las mismas dimensiones.")

    height, width = red.shape
    image = np.empty((height, width, 3), dtype=np.uint8)
    for channel, plane in enumerate(planes):
        image[:, :, channel] = plane
    return image
