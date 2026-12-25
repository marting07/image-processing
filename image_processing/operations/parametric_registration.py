"""Registro directo con traslación, modelo afín u homografía por composición inversa."""

from collections.abc import Callable
from concurrent.futures import CancelledError
from math import hypot, sqrt
from typing import NamedTuple

import numpy as np

from image_processing.core.image import validate_image

from .matrix import IDENTITY, Matrix, inverse, matrix, multiply, project
from .normal_equations import solve
from .pyramid import pyramid


# Posiciones de cada modelo entre los ocho parámetros (a, b, c, d, e, f, g, h).
MODELS = {"translation": (2, 5), "affine": (0, 1, 2, 3, 4, 5), "projective": tuple(range(8))}
MAX_LEVELS = 4
# Cambio de las esquinas, en píxeles del nivel, con el que se detiene.
TOLERANCE = 0.01
ATTEMPTS = 8


class Step(NamedTuple):
    """Error tras un paso aceptado. El paso 0 describe el inicio del nivel."""

    level: int
    iteration: int
    rmse: float
    change: float


class Fit(NamedTuple):
    matrix: Matrix
    history: tuple[Step, ...]
    converged: bool


class Template(NamedTuple):
    """Muestras (x, y, I₁, J) de la referencia. to_unit lleva las esquinas a [−1, 1]."""

    samples: tuple[tuple, ...]
    to_unit: Matrix
    corners: tuple[tuple[int, int], ...]


def _check(cancelled):
    if cancelled is not None and cancelled():
        raise CancelledError


def _template(rows, model, cancelled):
    """El gradiente y el jacobiano se calculan una vez por nivel."""
    height, width = len(rows), len(rows[0])
    cx, cy = (width - 1) / 2, (height - 1) / 2
    scale = max(cx, cy)
    samples = []
    for y in range(1, height - 1):
        _check(cancelled)
        for x in range(1, width - 1):
            gx = scale * (rows[y][x + 1] - rows[y][x - 1]) / 2
            gy = scale * (rows[y + 1][x] - rows[y - 1][x]) / 2
            if gx == gy == 0:
                row = None
            else:
                a, b = (x - cx) / scale, (y - cy) / scale
                along = gx * a + gy * b
                full = gx * a, gx * b, gx, gy * a, gy * b, gy, -along * a, -along * b
                row = tuple(full[i] for i in model)
            samples.append((x, y, rows[y][x], row))
    unit = ((1 / scale, 0.0, -cx / scale), (0.0, 1 / scale, -cy / scale), IDENTITY[2])
    corners = tuple((x, y) for y in (0, height - 1) for x in (0, width - 1))
    return Template(tuple(samples), unit, corners)


def _residuals(template, moving, h, share, cancelled):
    """I₂(Hx) − I₁(x) de cada muestra, o None si el destino sale del cuadro."""
    _check(cancelled)
    (a, b, c), (d, e, f), (g, i, j) = h
    height, width = len(moving), len(moving[0])
    output, total, count = [], 0.0, 0
    for x, y, value, _ in template.samples:
        w = g * x + i * y + j
        gap = None
        if w > 1e-6:
            u, v = (a * x + b * y + c) / w, (d * x + e * y + f) / w
            if 0 <= u < width - 1 and 0 <= v < height - 1:
                left, top = int(u), int(v)
                p, q = u - left, v - top
                upper, lower = moving[top], moving[top + 1]
                gap = ((1 - q) * ((1 - p) * upper[left] + p * upper[left + 1])
                       + q * ((1 - p) * lower[left] + p * lower[left + 1])) - value
                total += gap * gap
                count += 1
        output.append(gap)
    if count < share * len(output) or not count:
        raise ValueError("Solapamiento insuficiente para el registro.")
    return output, sqrt(total / count)


def _normal(template, residuals, size):
    """Sumas JᵀJ y −Jᵀr sobre las muestras que siguen dentro."""
    hessian, gradient = [[0.0] * size for _ in range(size)], [0.0] * size
    for (_, _, _, row), gap in zip(template.samples, residuals, strict=True):
        if gap is None or row is None:
            continue
        for i, value in enumerate(row):
            gradient[i] -= value * gap
            line = hessian[i]
            for j in range(i + 1):
                line[j] += value * row[j]
    for i in range(size):
        for j in range(i):
            hessian[j][i] = hessian[i][j]
    return hessian, gradient


def increment(change, model) -> Matrix:
    """W(δ) en coordenadas centradas, con el último elemento igual a uno."""
    full = [0.0] * 8
    for i, value in zip(model, change, strict=True):
        full[i] = value
    a, b, c, d, e, f, g, h = full
    return (1 + a, b, c), (d, 1 + e, f), (g, h, 1.0)


def _compose(h, change, model, template):
    """H W(δ)⁻¹ en píxeles y desplazamiento máximo de las esquinas."""
    unit = template.to_unit
    back = multiply(inverse(unit), multiply(inverse(increment(change, model)), unit))
    result = multiply(h, back)
    last = result[2][2]
    if last <= 0:
        raise ValueError("La transformación invierte el plano.")
    result = tuple(tuple(value / last for value in row) for row in result)
    moved = 0.0
    for x, y in template.corners:
        first, second = project(h, x, y), project(result, x, y)
        if first is None or second is None:
            raise ValueError("Una esquina llega al horizonte.")
        moved = max(moved, hypot(first[0] - second[0], first[1] - second[1]))
    return result, moved


def _fit_level(first, second, h, model, level, limit, history, share, cancelled):
    template = _template(first, model, cancelled)
    residuals, error = _residuals(template, second, h, share, cancelled)
    history.append(Step(level, 0, error, 0.0))
    damping = 0.01
    for iteration in range(1, limit + 1):
        hessian, gradient = _normal(template, residuals, len(model))
        for _ in range(ATTEMPTS):
            change = solve(hessian, gradient, damping)
            try:
                candidate, moved = _compose(h, change, model, template)
                trial, rmse = _residuals(template, second, candidate, share, cancelled)
            except ValueError:  # La propuesta sale del soporte o degenera.
                rmse = float("inf")
            if rmse < error:
                break
            damping *= 10
        else:
            # Ningún paso reduce el error. El nivel está en un mínimo.
            return h, True
        h, residuals, error = candidate, trial, rmse
        history.append(Step(level, iteration, error, moved))
        damping /= 3
        if moved < TOLERANCE:
            return h, True
    return h, False


def register(first: np.ndarray, second: np.ndarray, model: str, *, levels: int = 3,
             limit: int = 30, start: Matrix = IDENTITY, share: float = 0.5,
             cancelled: Callable[[], bool] | None = None) -> Fit:
    """Busca H de la referencia a la móvil tal que I₂(Hx) ≈ I₁(x), de grueso a fino.

    start es la estimación inicial y share, la fracción mínima de la referencia dentro de la móvil.
    """
    for plane in (first, second):
        validate_image(plane)
        if plane.ndim != 2:
            raise ValueError("Se requieren planos en escala de grises.")
    if first.shape != second.shape:
        raise ValueError("Las dos imágenes deben tener el mismo tamaño.")
    if min(first.shape) < 16:
        raise ValueError("Se requieren al menos 16 píxeles por eje.")
    if model not in MODELS:
        raise ValueError("Modelo desconocido.")
    if type(levels) is not int or not 1 <= levels <= MAX_LEVELS:
        raise ValueError(f"Elija de 1 a {MAX_LEVELS} niveles.")
    if type(limit) is not int or not 1 <= limit <= 200:
        raise ValueError("Elija de 1 a 200 iteraciones por nivel.")
    if not 0 < share <= 1:
        raise ValueError("El solapamiento mínimo debe estar entre 0 y 1.")
    chosen = MODELS[model]
    planes = [[plane.tolist() for plane in pyramid(image, cancelled, levels=levels)]
              for image in (first, second)]
    (a, b, c), (d, e, f), (g, i, j) = matrix(start)
    # El inicio se expresa en píxeles del nivel más grueso.
    k = 2 ** (len(planes[0]) - 1)
    h, history, converged = ((a, b, c / k), (d, e, f / k), (g * k, i * k, j)), [], False
    for level in range(len(planes[0]) - 1, -1, -1):
        if history:
            # Un píxel del nivel grueso representa el doble de distancia.
            (a, b, c), (d, e, f), (g, i, j) = h
            h = (a, b, 2 * c), (d, e, 2 * f), (g / 2, i / 2, j)
        h, converged = _fit_level(planes[0][level], planes[1][level], h, chosen, level, limit,
                                  history, share, cancelled)
    return Fit(h, tuple(history), converged)
