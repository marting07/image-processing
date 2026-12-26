"""Recorte alineado de un rostro y corrección de su iluminación."""

from collections.abc import Sequence

import numpy as np

from .geometry import sampled_values, sampling_points
from .matrix import Matrix


def aligned_patch(plane: np.ndarray, transform: Matrix, side: int) -> list[float]:
    """Muestrea side × side valores. transform lleva cada posición del recorte a la imagen.

    Fuera de la imagen se repite el píxel del borde.
    """
    height, width = plane.shape
    (a, b, c), (d, e, f), _ = transform
    output = []
    for y in range(side):
        for x in range(side):
            u = min(width - 1.0, max(0.0, a * x + b * y + c))
            v = min(height - 1.0, max(0.0, d * x + e * y + f))
            output += sampled_values(plane, sampling_points(u, v, width, height, "bilinear"))
    return output


def remove_plane(values: Sequence[float], side: int) -> list[float]:
    """Resta el plano gₓ x + g_y y que mejor ajusta los valores, sin cambiar su media.

    En una cuadrícula completa las dos coordenadas centradas son ortogonales, así que cada
    pendiente se obtiene por separado.
    """
    if side < 2 or len(values) != side * side:
        raise ValueError("Se requiere una cuadrícula cuadrada de al menos 2 × 2.")
    middle = (side - 1) / 2
    spread = side * side * (side * side - 1) / 12
    across = sum((i % side - middle) * v for i, v in enumerate(values)) / spread
    down = sum((i // side - middle) * v for i, v in enumerate(values)) / spread
    return [v - across * (i % side - middle) - down * (i // side - middle)
            for i, v in enumerate(values)]
