"""Remuestreo entre el lienzo cartesiano y una rejilla log-polar."""

from collections.abc import Callable
from concurrent.futures import CancelledError
from math import atan2, cos, exp, hypot, log, sin, tau

import numpy as np

from image_processing.core.image import validate_image
from image_processing.operations.geometry import (
    Points, round_sample, sampled_values, sampling_points,
)


class LogPolarGrid:
    """Columnas de radio creciente y filas de ángulo horario desde el eje +x."""

    def __init__(self, width: int, height: int):
        if type(width) is not int or type(height) is not int:
            raise TypeError("Las dimensiones deben ser enteras.")
        if width < 1 or height < 1:
            raise ValueError("Las dimensiones deben ser positivas.")
        self.width = width
        self.height = height
        self.cx = (width - 1) / 2
        self.cy = (height - 1) / 2
        self.max_radius = hypot(self.cx, self.cy)
        # Reservar u=0 para el centro. El menor radio no nulo posible
        # de un centro de píxel es 0.5. Con dos columnas solo cabe el extremo.
        self.first_radius = self.max_radius if width == 2 else 0.5
        self.log_step = log(2 * self.max_radius) / (width - 2) if width > 2 else 0.0

    def to_cartesian(self, u: float, v: float) -> tuple[float, float]:
        """Convierte índices polares continuos en coordenadas del lienzo."""
        if self.width == 1:
            radius = 0.0
        elif u <= 1:
            radius = u * self.first_radius
        else:
            radius = self.first_radius * exp((u - 1) * self.log_step)
        angle = tau * (v % self.height) / self.height
        return self.cx + radius * cos(angle), self.cy + radius * sin(angle)

    def to_polar(self, x: float, y: float) -> tuple[float, float]:
        """Devuelve columna y fila polares. El centro toma la fila cero."""
        dx, dy = x - self.cx, y - self.cy
        radius = hypot(dx, dy)
        if radius == 0:
            return 0.0, 0.0
        if self.width == 1:
            u = 0.0
        elif self.width == 2 or radius <= self.first_radius:
            u = radius / self.first_radius
        else:
            u = 1 + log(radius / self.first_radius) / self.log_step
        v = (atan2(dy, dx) / tau * self.height) % self.height
        return u, v

    def source_points(
        self, x: int, y: int, *, inverse: bool = False, interpolation: str = "bilinear"
    ) -> Points:
        """Vecinos de entrada para un destino del inspector o del recorrido."""
        if not inverse:
            a, b = self.to_cartesian(x, y)
            return sampling_points(a, b, self.width, self.height, interpolation)
        u, v = self.to_polar(x, y)
        # Una fila virtual tras la última representa la primera, incluso
        # cuando el vecino más cercano redondea hacia la siguiente vuelta.
        points = sampling_points(u, v, self.width, self.height + 1, interpolation)
        if v < self.height - 1:
            return points
        return tuple((i, j % self.height, weight) for i, j, weight in points)


def log_polar(
    image: np.ndarray,
    *,
    inverse: bool = False,
    interpolation: str = "bilinear",
    cancelled: Callable[[], bool] | None = None,
) -> np.ndarray:
    """Genera la vista log-polar o reconstruye el lienzo con igual forma."""
    validate_image(image)
    if type(inverse) is not bool:
        raise TypeError("La dirección inversa debe indicarse con un booleano.")
    height, width = image.shape[:2]
    grid = LogPolarGrid(width, height)
    output = np.zeros(image.shape, dtype=np.uint8)
    for y in range(height):
        for x in range(width):
            if cancelled is not None and x % 512 == 0 and cancelled():
                raise CancelledError
            points = grid.source_points(x, y, inverse=inverse, interpolation=interpolation)
            if not points:
                continue
            values = sampled_values(image, points)
            if image.ndim == 2:
                output[y, x] = round_sample(values[0])
            else:
                for channel, value in enumerate(values):
                    output[y, x, channel] = round_sample(value)
    return output
