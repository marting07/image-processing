"""Flujo óptico denso de Horn y Schunck con borde libre.

La incógnita w contiene primero las u de todos los píxeles y después las v.
"""

from collections.abc import Callable
from concurrent.futures import CancelledError
from math import isfinite, sqrt
from typing import NamedTuple

import numpy as np

from image_processing.core.image import validate_image

from .matrix import finite_real
from .membrane import Energy
from .regularization import Run, conjugate_gradient


MAX_ITERATIONS, MAX_PASSES = 5000, 20


class Derivatives(NamedTuple):
    """Ix, Iy e It por filas, en niveles por píxel y niveles por par."""

    x: tuple[float, ...]
    y: tuple[float, ...]
    t: tuple[float, ...]
    shape: tuple[int, int]


class System(NamedTuple):
    """Ecuaciones normales. data es el lado derecho y degree, el número de vecinos."""

    data: tuple[float, ...]
    derivatives: Derivatives
    degree: tuple[int, ...]
    weight: float


def _check(cancelled):
    if cancelled is not None and cancelled():
        raise CancelledError


def smooth(rows, passes, *, cancelled=None):
    """Aplica passes veces el binomial [1, 2, 1] / 4 en cada eje, con réplica del borde."""
    if type(passes) is not int or not 0 <= passes <= MAX_PASSES:
        raise ValueError(f"El suavizado previo debe tener entre 0 y {MAX_PASSES} pasadas.")
    for _ in range(2 * passes):
        output = []
        for row in rows:
            _check(cancelled)
            padded = [row[0], *row, row[-1]]
            output.append([(p + 2 * q + r) / 4 for p, q, r in zip(padded, row, padded[2:])])
        # La transposición deja listo el otro eje.
        rows = [list(column) for column in zip(*output)]
    return rows


def derivatives(first: np.ndarray, second: np.ndarray, passes: int = 0, *,
                cancelled=None) -> Derivatives:
    """Gradiente central de la media de los fotogramas y diferencia temporal.

    Antes suaviza ambos fotogramas passes veces. En el borde se repite el último píxel.
    """
    for plane in (first, second):
        validate_image(plane)
        if plane.ndim != 2:
            raise ValueError("Se requieren planos en escala de grises.")
    if first.shape != second.shape:
        raise ValueError("Los fotogramas deben tener el mismo tamaño.")
    a, b = (smooth(plane.tolist(), passes, cancelled=cancelled) for plane in (first, second))
    return difference(a, b, cancelled=cancelled)


def difference(first, second, *, cancelled=None) -> Derivatives:
    """Derivadas de dos planos dados como listas de filas."""
    height, width = len(first), len(first[0])
    mean = [[(p + q) / 2 for p, q in zip(r, s, strict=True)]
            for r, s in zip(first, second, strict=True)]
    gx, gy, gt = [], [], []
    for y, row in enumerate(mean):
        _check(cancelled)
        above, below = mean[max(0, y - 1)], mean[min(height - 1, y + 1)]
        padded = [row[0], *row, row[-1]]
        gx.extend((right - left) / 2 for left, right in zip(padded, padded[2:]))
        gy.extend((q - p) / 2 for p, q in zip(above, below, strict=True))
        gt.extend(float(q - p) for p, q in zip(first[y], second[y], strict=True))
    return Derivatives(tuple(gx), tuple(gy), tuple(gt), (height, width))


def build_system(field: Derivatives, alpha: float) -> System:
    """Anula las derivadas de la energía. alpha se mide en niveles de gris."""
    alpha = finite_real(alpha)
    if alpha <= 0:
        raise ValueError("El peso α debe ser positivo.")
    height, width = field.shape
    if height * width < 2:
        raise ValueError("Se necesitan al menos dos píxeles.")
    degree = tuple((y > 0) + (y < height - 1) + (x > 0) + (x < width - 1)
                   for y in range(height) for x in range(width))
    data = tuple(-g * t for part in (field.x, field.y) for g, t in zip(part, field.t, strict=True))
    return System(data, field, degree, alpha * alpha)


def _around(values, width):
    """Suma de los vecinos que existen arriba, abajo, a la izquierda y a la derecha."""
    left, right = [0.0, *values[:-1]], [*values[1:], 0.0]
    rows = len(values) // width
    left[::width] = right[width - 1::width] = [0.0] * rows
    border = [0.0] * width
    return [a + b + c + d for a, b, c, d in
            zip(left, right, border + values[:-width], values[width:] + border, strict=True)]


def _split(values):
    half = len(values) // 2
    return list(values[:half]), list(values[half:])


def product(system: System, values) -> list[float]:
    """Aplica la matriz de las ecuaciones normales sin construirla."""
    field, weight = system.derivatives, system.weight
    u, v = _split(values)
    width = field.shape[1]
    # El producto Ix u + Iy v aparece en las dos ecuaciones de cada píxel.
    along = [a * p + b * q for a, b, p, q in zip(field.x, field.y, u, v, strict=True)]
    output = []
    for part, gradient in ((u, field.x), (v, field.y)):
        output.extend(g * s + weight * (n * p - m) for g, s, n, p, m in
                      zip(gradient, along, system.degree, part, _around(part, width), strict=True))
    return output


def horn(system: System, start, tolerance: float, limit: int, *,
         cancelled: Callable[[], bool] | None = None) -> Run:
    """Corrige la media de los vecinos con la ecuación de brillo de cada píxel.

    Todos los píxeles usan los valores de la iteración anterior.
    """
    if not 0 < tolerance < 1:
        raise ValueError("La tolerancia debe estar entre 0 y 1.")
    if type(limit) is not int or not 1 <= limit <= MAX_ITERATIONS:
        raise ValueError(f"El máximo de iteraciones debe estar entre 1 y {MAX_ITERATIONS}.")
    values = [finite_real(v) for v in start]
    if len(values) != len(system.data):
        raise ValueError("El inicio debe tener dos componentes por píxel.")
    gx, gy, gt, (_, width) = system.derivatives
    pivots = [system.weight * n for n in system.degree]
    inverse = [1 / n for n in system.degree]
    divisors = [k + a * a + b * b for k, a, b in zip(pivots, gx, gy, strict=True)]
    scale = sqrt(sum(d * d for d in system.data)) or 1.0
    u, v = _split(values)
    history = []
    while True:
        _check(cancelled)
        mean_u = [s * n for s, n in zip(_around(u, width), inverse, strict=True)]
        mean_v = [s * n for s, n in zip(_around(v, width), inverse, strict=True)]
        error = 0.0
        # Residuo de la solución actual, r = −∇I (∇I · w + It) + α²n (media − w).
        for a, b, t, k, p, q, m, n in zip(gx, gy, gt, pivots, u, v, mean_u, mean_v, strict=True):
            gap = a * p + b * q + t
            first, second = k * (m - p) - a * gap, k * (n - q) - b * gap
            error += first * first + second * second
        history.append(sqrt(error) / scale)
        if history[-1] <= tolerance or len(history) > limit:
            return Run(tuple(u + v), tuple(history), history[-1] <= tolerance)
        steps = [(a * m + b * n + t) / d for a, b, t, m, n, d in
                 zip(gx, gy, gt, mean_u, mean_v, divisors, strict=True)]
        u = [m - a * s for m, a, s in zip(mean_u, gx, steps, strict=True)]
        v = [n - b * s for n, b, s in zip(mean_v, gy, steps, strict=True)]


def conjugate(system: System, start, tolerance: float, limit: int, *, cancelled=None) -> Run:
    """Resuelve las mismas ecuaciones con el gradiente conjugado de 15A."""
    return conjugate_gradient(system, start, tolerance, limit, apply=product, cancelled=cancelled)


def energy(system: System, values) -> Energy:
    """Fidelidad al brillo y suavidad, con cada par de vecinos contado una vez."""
    field = system.derivatives
    u, v = _split(values)
    width = field.shape[1]
    fidelity = roughness = 0.0
    for a, b, t, p, q in zip(*field[:3], u, v, strict=True):
        fidelity += (a * p + b * q + t) ** 2
    for part in (u, v):
        for i, value in enumerate(part):
            if (i + 1) % width:
                roughness += (part[i + 1] - value) ** 2
            if i + width < len(part):
                roughness += (part[i + width] - value) ** 2
    total = fidelity + system.weight * roughness
    if not isfinite(total):
        raise ValueError("La energía excede la precisión disponible.")
    return Energy(fidelity, roughness, total)
