"""Flujo local de la primera imagen a la segunda por Lucas–Kanade piramidal."""

from collections.abc import Callable
from concurrent.futures import CancelledError
from dataclasses import dataclass
from math import hypot, sqrt

import numpy as np

from image_processing.core.image import validate_image
from image_processing.operations.pyramid import pyramid, sample


@dataclass(frozen=True, slots=True)
class Step:
    """Sistema de una iteración con desplazamiento previo en píxeles del nivel."""

    level: int
    iteration: int
    u: float
    v: float
    xx: float
    xy: float
    yy: float
    bx: float
    by: float
    du: float
    dv: float


@dataclass(frozen=True, slots=True)
class Vector:
    """Solo 'ok' tiene desplazamiento válido. El nivel 0 da el diagnóstico final."""

    x: int
    y: int
    u: float
    v: float
    status: str
    eigen: float
    rmse: float
    history: tuple[Step, ...]


def _template(first, x, y, radius):
    patch = []
    xx = xy = yy = 0.0
    for j in range(y - radius, y + radius + 1):
        for i in range(x - radius, x + radius + 1):
            gx = (first[j, i + 1] - first[j, i - 1]) * 0.5
            gy = (first[j + 1, i] - first[j - 1, i]) * 0.5
            xx += gx * gx
            xy += gx * gy
            yy += gy * gy
            patch.append((i, j, first[j, i], gx, gy))
    return patch, xx, xy, yy


def _fits(image, x, y, radius, u=0.0, v=0.0):
    height, width = image.shape
    return (x - radius + u >= 0 and x + radius + u < width - 1
            and y - radius + v >= 0 and y + radius + v < height - 1)


def _refine(first, second, x, y, radius, u, v, level, iterations, history, cancelled):
    patch, xx, xy, yy = _template(first, x, y, radius)
    eigen = max(0.0, (xx + yy - hypot(xx - yy, 2 * xy)) / (2 * len(patch)))
    if eigen < 0.02:
        return "texture", eigen, 0.0, u, v
    det = xx * yy - xy * xy
    for iteration in range(1, iterations + 1):
        if cancelled is not None and cancelled():
            raise CancelledError
        if not _fits(second, x, y, radius, u, v):
            return "border", eigen, 0.0, u, v
        bx = by = 0.0
        for i, j, value, gx, gy in patch:
            residual = value - sample(second, i + u, j + v)
            bx += gx * residual
            by += gy * residual
        du = (yy * bx - xy * by) / det
        dv = (xx * by - xy * bx) / det
        history.append(Step(level, iteration, u, v, xx, xy, yy, bx, by, du, dv))
        length = hypot(du, dv)
        if length > radius:
            return "unsteady", eigen, 0.0, u, v
        u += du
        v += dv
        if not _fits(second, x, y, radius, u, v):
            return "border", eigen, 0.0, u, v
        if length <= 0.03:
            # Evaluar el residuo en la posición actualizada, incluso en la última iteración.
            error = 0.0
            for i, j, value, _, _ in patch:
                residual = value - sample(second, i + u, j + v)
                error += residual * residual
            rmse = sqrt(error / len(patch))
            status = "ok" if rmse <= max(2.0, sqrt((xx + yy) / len(patch))) else "unsteady"
            return status, eigen, rmse, u, v
    return "unsteady", eigen, 0.0, u, v


def _track(planes, x, y, radius, iterations, cancelled):
    history = []
    u = v = 0.0
    for level in reversed(range(len(planes))):
        first, second = planes[level]
        scale = 1 << level
        i, j = (x + scale // 2) // scale, (y + scale // 2) // scale
        u *= 2
        v *= 2
        # El margen de la rejilla garantiza la plantilla del nivel fino.
        if level and (i <= radius or j <= radius or not _fits(first, i, j, radius)):
            continue
        status, eigen, rmse, a, b = _refine(
            first, second, i, j, radius, u, v, level, iterations, history, cancelled
        )
        if status == "ok":
            u, v = a, b
        elif level == 0:
            u = v = 0.0
    return Vector(x, y, u, v, status, eigen, rmse, tuple(history))


def _centers(length, radius, step):
    middle = length // 2
    start = middle - ((middle - radius - 1) // step) * step
    return range(start, length - radius - 1, step)


def lucas_kanade(first: np.ndarray, second: np.ndarray, *, size: int = 11,
                 step: int = 16, levels: int = 3, iterations: int = 12,
                 cancelled: Callable[[], bool] | None = None) -> tuple[Vector, ...]:
    """Estima traslaciones locales en una rejilla centrada, por filas."""
    validate_image(first)
    validate_image(second)
    if first.ndim != 2 or first.shape != second.shape:
        raise ValueError("Se requieren dos planos grises del mismo tamaño.")
    height, width = first.shape
    if min(height, width) < 32 or max(height, width) > 512:
        raise ValueError("Cada eje debe tener entre 32 y 512 muestras.")
    if type(size) is not int or not 5 <= size <= 21 or size % 2 == 0:
        raise ValueError("La ventana debe ser impar, de 5 a 21.")
    if type(step) is not int or not 8 <= step <= 64:
        raise ValueError("El paso debe estar entre 8 y 64.")
    if type(levels) is not int or not 1 <= levels <= 4:
        raise ValueError("La pirámide admite entre 1 y 4 niveles.")
    if type(iterations) is not int or not 1 <= iterations <= 30:
        raise ValueError("Se admiten entre 1 y 30 iteraciones por nivel.")
    planes = [(memoryview(a), memoryview(b)) for a, b in zip(
        pyramid(first, cancelled, levels=levels), pyramid(second, cancelled, levels=levels)
    )]
    radius = size // 2
    vectors = []
    for y in _centers(height, radius, step):
        for x in _centers(width, radius, step):
            if cancelled is not None and cancelled():
                raise CancelledError
            vectors.append(_track(planes, x, y, radius, iterations, cancelled))
    return tuple(vectors)
