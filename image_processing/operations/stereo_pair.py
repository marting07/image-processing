"""Proyección de una vista izquierda con disparidades enteras conocidas."""

from collections.abc import Callable
from concurrent.futures import CancelledError
from dataclasses import dataclass

import numpy as np

from image_processing.core.image import validate_image


@dataclass(frozen=True)
class Simulation:
    right: np.ndarray
    truth: np.ndarray  # En la rejilla izquierda. -1 indica una muestra sin pareja.


def simulate(
    left: np.ndarray,
    scene: str = "layers",
    shift: int = 12,
    *,
    cancelled: Callable[[], bool] | None = None,
) -> Simulation:
    """Proyecta xR = xL - d. Los huecos quedan negros en la vista derecha.

    La rampa empieza en shift // 3 incluso si hay una sola fila. La elipse
    se centra entre los centros de los píxeles extremos de cada eje.
    """
    validate_image(left)
    if left.ndim != 2:
        raise ValueError("La vista izquierda debe ser un plano gris.")
    height, width = left.shape
    if not isinstance(scene, str) or type(shift) is not int:
        raise TypeError("Se requieren una escena de texto y un desplazamiento entero.")
    if scene not in ("flat", "layers", "ramp"):
        raise ValueError("Escena estereoscópica desconocida.")
    limit = min(64, width - 1)
    if not 0 <= shift <= limit:
        raise ValueError(f"El desplazamiento debe estar entre 0 y {limit}.")

    right = np.zeros(left.shape, dtype=np.uint8)
    truth = np.full(left.shape, -1, dtype=np.int16)
    background = shift // 3
    cx, cy = (width - 1) / 2, (height - 1) / 2
    for y in range(height):
        if cancelled is not None and cancelled():
            raise CancelledError
        occupied = bytearray(width)
        row_shift = shift
        if scene == "ramp":
            # Redondeo de medios hacia arriba con aritmética entera.
            span = max(1, height - 1)
            row_shift = background + ((shift - background) * y + span // 2) // span
        elif scene == "layers":
            dy = (y - cy) / (0.39 * height)
        # Para un mismo xR gana el mayor xL, pues d = xL - xR.
        for x in range(width - 1, -1, -1):
            if x % 16384 == 0 and cancelled is not None and cancelled():
                raise CancelledError
            d = row_shift
            if scene == "layers":
                dx = (x - cx) / (0.26 * width)
                if dx * dx + dy * dy > 1:
                    d = background
            xr = x - d
            if xr >= 0 and not occupied[xr]:
                occupied[xr] = 1
                right[y, xr] = left[y, x]
                truth[y, x] = d
    return Simulation(right, truth)
