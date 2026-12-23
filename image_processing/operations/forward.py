"""Mapeo de centros de origen al lienzo de destino con conteo de llegadas."""

from collections.abc import Callable
from concurrent.futures import CancelledError
from dataclasses import dataclass

import numpy as np

from image_processing.core.image import validate_image
from image_processing.operations.geometry import sampling_points
from image_processing.operations.matrix import Matrix, inverse, matrix as make_matrix, project


@dataclass(frozen=True)
class Forward:
    """Huecos y colisiones cuentan destinos con cero y con dos o más llegadas."""

    image: np.ndarray
    counts: np.ndarray
    holes: int
    collisions: int
    outside: int


def forward_map(
    image: np.ndarray,
    matrix: Matrix,
    *,
    rounding: str = "nearest",
    cancelled: Callable[[], bool] | None = None,
) -> Forward:
    """Proyecta por filas. En cada destino queda el último origen que llegó.

    nearest desempata hacia arriba y floor reproduce el piso del cuadro 1.1.
    Los huecos quedan negros. Los orígenes en el horizonte o fuera del dominio
    cerrado de centros antes de redondear se contabilizan en outside.
    """
    validate_image(image)
    if rounding not in ("nearest", "floor"):
        raise ValueError("El redondeo debe ser nearest o floor.")
    # El primer vecino bilineal es el piso de ambos índices dentro del dominio.
    mode = "nearest" if rounding == "nearest" else "bilinear"
    h = make_matrix(matrix)
    inverse(h)  # Exigir el mismo contrato de invertibilidad que warp.
    height, width = image.shape[:2]
    output = np.zeros(image.shape, dtype=np.uint8)
    counts = np.zeros((height, width), dtype=np.intp)
    visits = memoryview(counts)
    holes = height * width
    collisions = outside = 0
    for y in range(height):
        for x in range(width):
            if cancelled is not None and x % 512 == 0 and cancelled():
                raise CancelledError
            uv = project(h, x, y)
            points = () if uv is None else sampling_points(*uv, width, height, mode)
            if not points:
                outside += 1
                continue
            u, v, _ = points[0]
            previous = visits[v, u]
            if previous == 0:
                holes -= 1
            elif previous == 1:
                collisions += 1
            visits[v, u] = previous + 1
            output[v, u] = image[y, x]
    return Forward(output, counts, holes, collisions, outside)
