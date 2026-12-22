"""Patrones sintéticos para experimentos reproducibles."""

import numpy as np


def generate_pattern(kind: str, width: int, height: int) -> np.ndarray:
    """Genera un impulso, una rampa o un tablero en gris, o barras en RGB.

    Cada lado admite de 1 a 1024 píxeles. Las coordenadas empiezan en cero.
    """
    if not isinstance(kind, str):
        raise TypeError("El nombre del patrón debe ser una cadena.")
    if type(width) is not int or type(height) is not int:
        raise TypeError("El ancho y el alto deben ser enteros.")
    if not (1 <= width <= 1024 and 1 <= height <= 1024):
        raise ValueError("El ancho y el alto deben estar entre 1 y 1024.")

    if kind == "impulse":
        image = np.zeros((height, width), dtype=np.uint8)
        image[height // 2, width // 2] = 180
    elif kind == "ramp":
        image = np.empty((height, width), dtype=np.uint8)
        # Una columna representa el extremo negro. Los medios suben.
        span = max(1, width - 1)
        for x in range(width):
            value = (255 * x + span // 2) // span
            for y in range(height):
                image[y, x] = value
    elif kind == "checkerboard":
        image = np.empty((height, width), dtype=np.uint8)
        side = max(1, min(width, height) // 8)
        for y in range(height):
            for x in range(width):
                image[y, x] = 255 * ((x // side + y // side) % 2)
    elif kind == "bars":
        image = np.zeros((height, width, 3), dtype=np.uint8)
        for x in range(width):
            channel = 3 * x // width
            for y in range(height):
                image[y, x, channel] = 255
    else:
        raise ValueError("Patrón desconocido. Usa impulse, ramp, checkerboard o bars.")
    return image
