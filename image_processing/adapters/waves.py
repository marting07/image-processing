"""Carta de prueba RGB con ondas de color de distinta frecuencia."""

from math import sin, tau

import numpy as np


def waves(width: int, height: int) -> np.ndarray:
    """Crea bandas curvas de color sin recurrir a archivos."""
    if not (1 <= width <= 1024 and 1 <= height <= 1024):
        raise ValueError("El tamaño debe estar entre 1 y 1024 píxeles.")
    colors = (
        (24, 29, 83), (54, 57, 177), (29, 131, 234), (55, 220, 215),
        (245, 241, 167), (255, 156, 77), (238, 66, 85), (151, 45, 142),
    )
    palette = []
    for i, a in enumerate(colors):
        b = colors[(i + 1) % len(colors)]
        for k in range(128):
            palette.append(tuple((128 * x + (y - x) * k + 64) // 128 for x, y in zip(a, b)))

    image = np.empty((height, width, 3), dtype=np.uint8)
    for y in range(height):
        v = y / height
        for x in range(width):
            u = x / width
            t = v + 0.19 * sin(tau * (u * 0.83 + v * 0.3)) + 0.24 * (u - 0.48)
            phase = 1.35 * t + 0.14 * sin(tau * (2 * u - 0.7 * v)) + 0.04 * sin(21 * t)
            image[y, x] = palette[int((phase % 1) * len(palette))]
    return image
