"""Registro afín directo por mínimos cuadrados (Calderón, §8.1)."""

from collections.abc import Callable
from concurrent.futures import CancelledError
from dataclasses import dataclass
from math import hypot, sqrt

import numpy as np

from image_processing.core.image import validate_image
from image_processing.operations.matrix import IDENTITY, Matrix
from image_processing.operations.normal_equations import solve


@dataclass(frozen=True)
class Step:
    level: int
    iteration: int
    rmse: float
    delta: float
    damping: float


@dataclass(frozen=True)
class Fit:
    matrix: Matrix
    history: tuple[Step, ...]
    reason: str


def _check(cancelled):
    if cancelled is not None and cancelled():
        raise CancelledError


def _halve_rows(image, cancelled):
    """Binomial con réplica y decimación en columnas. Transpone para el otro eje."""
    height, width = image.shape
    result = np.empty(((width + 1) // 2, height), dtype=np.float64)
    source, target = memoryview(image), memoryview(result)
    last = width - 1
    for y in range(height):
        _check(cancelled)
        for x in range(0, width, 2):
            target[x // 2, y] = (
                source[y, max(0, x - 2)] + 4 * source[y, max(0, x - 1)]
                + 6 * source[y, x] + 4 * source[y, min(last, x + 1)]
                + source[y, min(last, x + 2)]
            ) / 16
    return result


def _pyramid(image, cancelled):
    levels = [image]
    while min(image.shape) >= 32 and len(levels) < 5:
        image = _halve_rows(_halve_rows(image, cancelled), cancelled)
        levels.append(image)
    return levels


def _axis(length):
    margin = length // 5
    return range(margin, length - margin, (length + 127) // 128)


def _sample(source, x, y):
    i, j = int(x), int(y)
    u, v = x - i, y - j
    upper = (1 - u) * source[j, i] + u * source[j, i + 1]
    lower = (1 - u) * source[j + 1, i] + u * source[j + 1, i + 1]
    return (1 - v) * upper + v * lower


def _evaluate(reference, moving, matrix, cancelled, *, linearize):
    """Mantiene las mismas muestras al comparar candidatos de un nivel."""
    (a, b, c), (d, e, f), _ = matrix
    height, width = reference.shape
    xs, ys = _axis(width), _axis(height)
    # Basta comprobar los extremos de cada forma afín. Reservar ±1 para ∇I.
    for y in (ys[0], ys[-1]):
        for x in (xs[0], xs[-1]):
            if not (1 <= a*x + b*y + c < width - 2
                    and 1 <= d*x + e*y + f < height - 2):
                raise ValueError("Solapamiento insuficiente para el registro.")
    hessian = [[0.0] * 6 for _ in range(6)]
    gradient = [0.0] * 6
    total = 0.0
    for y in ys:
        _check(cancelled)
        for x in xs:
            u, v = a*x + b*y + c, d*x + e*y + f
            residual = _sample(moving, u, v) - reference[y, x]
            total += residual * residual
            if not linearize:
                continue
            gx = (_sample(moving, u+1, v) - _sample(moving, u-1, v)) / 2
            gy = (_sample(moving, u, v+1) - _sample(moving, u, v-1)) / 2
            dx, dy = x - (width-1)/2, y - (height-1)/2
            jac = (gx*dx, gx*dy, gx, gy*dx, gy*dy, gy)
            for i, value in enumerate(jac):
                gradient[i] += value * residual
                for j in range(i + 1):
                    hessian[i][j] += value * jac[j]
    for i in range(6):
        for j in range(i):
            hessian[j][i] = hessian[i][j]
    return sqrt(total / (len(xs) * len(ys))), hessian, gradient


def _update(matrix, change, shape):
    height, width = shape
    cx, cy = (width - 1)/2, (height - 1)/2
    (a, b, c), (d, e, f), _ = matrix
    p, q, r, s, t, w = change
    delta = max(hypot(p*x + q*y + r, s*x + t*y + w)
                for x in (-cx, cx) for y in (-cy, cy))
    return (
        (a+p, b+q, c+r - p*cx - q*cy),
        (d+s, e+t, f+w - s*cx - t*cy),
        IDENTITY[2],
    ), delta


def _fit_level(reference, moving, start, level, method, iterations, history, cancelled):
    damping = 0.01 if method == "lm" else 0.0
    current = start
    for iteration in range(1, iterations + 1):
        error, h, g = _evaluate(reference, moving, current, cancelled, linearize=True)
        if iteration == 1:
            history.append(Step(level, 0, error, 0.0, damping))
        change = solve(h, g, damping)
        if error == 0:
            return current, "Residuo nulo"
        for _ in range(8):
            candidate, delta = _update(current, change, reference.shape)
            (a, b, _), (d, e, _), _ = candidate
            # Evitar reflexiones y el colapso sobre una zona pequeña.
            if a*e - b*d > 0.25:
                try:
                    trial, _, _ = _evaluate(
                        reference, moving, candidate, cancelled, linearize=False
                    )
                except ValueError:  # La propuesta sale del soporte común.
                    trial = float("inf")
                if trial < error:
                    current = candidate
                    history.append(Step(level, iteration, trial, delta, damping))
                    if delta < 0.01:
                        return current, "Cambio inferior a 0,01 píxeles"
                    damping /= 3
                    break
            if method == "lm":
                damping *= 10
                change = solve(h, g, damping)
            else:
                change = tuple(value / 2 for value in change)
        else:
            return current, "Sin descenso del error"
    return current, "Límite de iteraciones"


def register(
    reference: np.ndarray, moving: np.ndarray, method: str = "lm", *,
    iterations: int = 20, cancelled: Callable[[], bool] | None = None,
) -> Fit:
    """Estima P desde identidad para I₂(P(x,y)) ≈ I₁(x,y). Iteraciones por nivel."""
    for plane in (reference, moving):
        validate_image(plane)
        if plane.ndim != 2 or not all(32 <= size <= 512 for size in plane.shape):
            raise ValueError("Se requieren planos de 32 a 512 píxeles por eje.")
    if reference.shape != moving.shape:
        raise ValueError("Ambos planos deben tener el mismo tamaño.")
    if not isinstance(method, str) or type(iterations) is not int:
        raise TypeError("Se requiere un método de texto y un número entero de iteraciones.")
    if method not in ("gn", "lm") or not 1 <= iterations <= 100:
        raise ValueError("Elija gn o lm y de 1 a 100 iteraciones.")
    ref = memoryview(reference)
    # La segunda imagen podría aportar textura espuria por el relleno negro.
    _, h, g = _evaluate(ref, ref, IDENTITY, cancelled, linearize=True)
    solve(h, g)
    first = _pyramid(reference, cancelled)
    second = _pyramid(moving, cancelled)
    current = IDENTITY
    history = []
    for level in reversed(range(len(first))):
        (a, b, c), (d, e, f), row = current
        start = ((a, b, 2*c), (d, e, 2*f), row)
        current, reason = _fit_level(
            memoryview(first[level]), memoryview(second[level]), start,
            level, method, iterations, history, cancelled,
        )
    return Fit(current, tuple(history), reason)
