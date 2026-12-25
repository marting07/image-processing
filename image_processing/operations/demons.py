"""Registro no paramétrico con el método de los demonios de Thirion."""

from collections.abc import Callable
from concurrent.futures import CancelledError
from math import sqrt
from typing import NamedTuple

import numpy as np

from image_processing.core.image import validate_image

from .horn_flow import difference, smooth
from .multiscale_flow import enlarge, warp_back
from .pyramid import pyramid


MAX_LEVELS, MAX_ITERATIONS = 4, 200
# Se detiene cuando la mejora relativa del RMSE en WINDOW iteraciones es menor que IMPROVEMENT.
IMPROVEMENT, WINDOW = 0.01, 5


class Step(NamedTuple):
    """RMSE de brillo tras una iteración. La iteración 0 describe el inicio del nivel."""

    level: int
    iteration: int
    rmse: float


class Fit(NamedTuple):
    """flow contiene primero las u de todos los píxeles y después las v."""

    flow: tuple[float, ...]
    history: tuple[Step, ...]


def force(gap: float, gx: float, gy: float) -> tuple[float, float]:
    """Empuje de un píxel con gap = I₁(p) − I₂(p + w). Mide como mucho medio píxel."""
    size = gx * gx + gy * gy + gap * gap
    if size < 1e-12:
        return 0.0, 0.0
    return gap * gx / size, gap * gy / size


def _smooth_flow(flow, shape, passes, cancelled):
    """Suaviza cada componente. Equivale a una gaussiana de varianza passes / 2."""
    height, width = shape
    half = height * width
    output = []
    for part in (flow[:half], flow[half:]):
        rows = [list(part[y * width:(y + 1) * width]) for y in range(height)]
        for row in smooth(rows, passes, cancelled=cancelled):
            output.extend(row)
    return output


def _compare(first, second, flow, cancelled):
    """Diferencia por píxel, nula fuera de la móvil, y RMSE de los que están dentro."""
    moved, inside = warp_back(second, flow, cancelled=cancelled)
    values = (v for row in moved for v in row)
    gaps = [a - b if seen else 0.0 for a, b, seen in zip(first, values, inside, strict=True)]
    count = sum(inside)
    if not count:
        raise ValueError("Solapamiento insuficiente para el registro.")
    return gaps, sqrt(sum(g * g for g in gaps) / count)


def demons(first: np.ndarray, second: np.ndarray, *, levels: int = 3, limit: int = 60,
           passes: int = 4, cancelled: Callable[[], bool] | None = None) -> Fit:
    """Busca w tal que I₂(p + w) ≈ I₁(p). passes regula la suavidad del campo."""
    for plane in (first, second):
        validate_image(plane)
        if plane.ndim != 2:
            raise ValueError("Se requieren planos en escala de grises.")
    if first.shape != second.shape:
        raise ValueError("Las dos imágenes deben tener el mismo tamaño.")
    if type(levels) is not int or not 1 <= levels <= MAX_LEVELS:
        raise ValueError(f"Elija de 1 a {MAX_LEVELS} niveles.")
    if type(limit) is not int or not 1 <= limit <= MAX_ITERATIONS:
        raise ValueError(f"Elija de 1 a {MAX_ITERATIONS} iteraciones por nivel.")
    planes = [[p.tolist() for p in pyramid(image, cancelled, levels=levels)]
              for image in (first, second)]
    flow, shape, history = None, None, []
    for level in range(len(planes[0]) - 1, -1, -1):
        rows, moving = planes[0][level], planes[1][level]
        size = len(rows), len(rows[0])
        flow = [0.0] * (2 * size[0] * size[1]) if flow is None else enlarge(flow, shape, size)
        shape = size
        # El gradiente de la referencia no cambia durante el nivel.
        gradient = difference(rows, rows, cancelled=cancelled)
        target = [float(v) for row in rows for v in row]
        gaps, error = _compare(target, moving, flow, cancelled)
        errors = [error]
        while len(errors) <= limit:
            if cancelled is not None and cancelled():
                raise CancelledError
            pushes = [force(*values) for values in zip(gaps, gradient.x, gradient.y, strict=True)]
            total = [w + d for w, d in zip(flow, [u for u, _ in pushes] + [v for _, v in pushes],
                                           strict=True)]
            flow = _smooth_flow(total, shape, passes, cancelled)
            gaps, error = _compare(target, moving, flow, cancelled)
            errors.append(error)
            if (len(errors) > WINDOW
                    and errors[-1 - WINDOW] - error <= IMPROVEMENT * errors[-1 - WINDOW]):
                break
        history.extend(Step(level, k, e) for k, e in enumerate(errors))
    return Fit(tuple(flow), tuple(history))


def determinants(flow, shape) -> list[float]:
    """Cambio local de área de p + w(p). Un valor negativo indica que el campo se pliega."""
    height, width = shape
    half = height * width
    u = [flow[y * width:(y + 1) * width] for y in range(height)]
    v = [flow[half + y * width:half + (y + 1) * width] for y in range(height)]

    def slope(rows, y, x, along):
        """Diferencia central, o hacia dentro en el borde."""
        if along:
            a, b = max(0, x - 1), min(width - 1, x + 1)
            return (rows[y][b] - rows[y][a]) / (b - a) if b > a else 0.0
        a, b = max(0, y - 1), min(height - 1, y + 1)
        return (rows[b][x] - rows[a][x]) / (b - a) if b > a else 0.0

    return [(1 + slope(u, y, x, True)) * (1 + slope(v, y, x, False))
            - slope(u, y, x, False) * slope(v, y, x, True)
            for y in range(height) for x in range(width)]
