"""Horn multiescala. Cada pasada lleva el segundo fotograma hacia el primero y corrige."""

from collections.abc import Callable
from concurrent.futures import CancelledError
from typing import NamedTuple

import numpy as np

from .horn_flow import Derivatives, build_system, conjugate, difference, smooth
from .pyramid import pyramid


MAX_LEVELS, MAX_WARPS = 4, 10


class Stage(NamedTuple):
    """Campo tras una pasada, en píxeles de su nivel. El nivel 0 es el original."""

    level: int
    shape: tuple[int, int]
    flow: tuple[float, ...]
    iterations: int
    converged: bool


def warp_back(rows, flow, *, cancelled: Callable[[], bool] | None = None):
    """Lee el plano en p + w(p) con interpolación bilineal.

    inside marca los destinos dentro del cuadro. Los demás toman el borde más cercano.
    """
    height, width = len(rows), len(rows[0])
    half = height * width
    output, inside = [], []
    for y in range(height):
        if cancelled is not None and cancelled():
            raise CancelledError
        line = []
        for x in range(width):
            i = y * width + x
            a, b = x + flow[i], y + flow[i + half]
            inside.append(0 <= a <= width - 1 and 0 <= b <= height - 1)
            a, b = min(width - 1, max(0, a)), min(height - 1, max(0, b))
            left, top = min(int(a), max(0, width - 2)), min(int(b), max(0, height - 2))
            right, bottom = min(left + 1, width - 1), min(top + 1, height - 1)
            p, q = a - left, b - top
            line.append((1 - q) * ((1 - p) * rows[top][left] + p * rows[top][right])
                        + q * ((1 - p) * rows[bottom][left] + p * rows[bottom][right]))
        output.append(line)
    return output, inside


def enlarge(flow, shape, target) -> list[float]:
    """Pasa el campo al nivel siguiente. Interpola en (x/2, y/2) y duplica los vectores."""
    height, width = shape
    half = height * width
    rows, columns = target
    output = []
    for part in (flow[:half], flow[half:]):
        for y in range(rows):
            top, q = y // 2, (y % 2) / 2
            bottom = min(top + 1, height - 1)
            for x in range(columns):
                left, p = x // 2, (x % 2) / 2
                right = min(left + 1, width - 1)
                output.append(2 * (
                    (1 - q) * ((1 - p) * part[top * width + left] + p * part[top * width + right])
                    + q * ((1 - p) * part[bottom * width + left] + p * part[bottom * width + right])))
    return output


def linearize(first, second, flow, *, cancelled=None) -> Derivatives:
    """Brillo linealizado alrededor de flow, escrito para el campo total w.

    I₂(p + w₀) + ∇I · (w − w₀) − I₁(p) equivale a ∇I · w + It con
    It = I₂(p + w₀) − I₁(p) − ∇I · w₀. Fuera del cuadro no hay dato y todo se anula.
    """
    moved, inside = warp_back(second, flow, cancelled=cancelled)
    d = difference(first, moved, cancelled=cancelled)
    half = len(inside)
    gx = tuple(g if seen else 0.0 for g, seen in zip(d.x, inside, strict=True))
    gy = tuple(g if seen else 0.0 for g, seen in zip(d.y, inside, strict=True))
    gt = tuple(t - a * u - b * v if seen else 0.0 for t, a, b, u, v, seen in
               zip(d.t, gx, gy, flow[:half], flow[half:], inside, strict=True))
    return Derivatives(gx, gy, gt, d.shape)


def multiscale(first: np.ndarray, second: np.ndarray, *, alpha: float, levels: int, warps: int,
               passes: int, tolerance: float, limit: int,
               cancelled: Callable[[], bool] | None = None) -> tuple[Stage, ...]:
    """Devuelve el campo tras cada pasada, del nivel más grueso al original.

    La pirámide deja de reducir cuando un eje mide menos de 32 píxeles.
    """
    if type(levels) is not int or not 1 <= levels <= MAX_LEVELS:
        raise ValueError(f"Elija de 1 a {MAX_LEVELS} niveles.")
    if type(warps) is not int or not 1 <= warps <= MAX_WARPS:
        raise ValueError(f"Elija de 1 a {MAX_WARPS} pasadas por nivel.")
    if first.shape != second.shape:
        raise ValueError("Los fotogramas deben tener el mismo tamaño.")
    planes = [[smooth(p.tolist(), passes, cancelled=cancelled)
               for p in pyramid(image, cancelled, levels=levels)] for image in (first, second)]
    stages, flow, shape = [], None, None
    for level in range(len(planes[0]) - 1, -1, -1):
        a, b = planes[0][level], planes[1][level]
        size = len(a), len(a[0])
        flow = [0.0] * (2 * size[0] * size[1]) if flow is None else enlarge(flow, shape, size)
        shape = size
        for _ in range(warps):
            system = build_system(linearize(a, b, flow, cancelled=cancelled), alpha)
            run = conjugate(system, flow, tolerance, limit, cancelled=cancelled)
            flow = run.values
            stages.append(Stage(level, shape, flow, len(run.history) - 1, run.converged))
    return tuple(stages)
