"""Triangulación de un par estéreo rectificado y vista de profundidad."""

from collections.abc import Callable
from concurrent.futures import CancelledError
from dataclasses import dataclass
from math import isfinite, nan

import numpy as np

from image_processing.operations.matrix import finite_real


@dataclass(frozen=True)
class Depth:
    meters: np.ndarray
    count: int
    near: float | None
    far: float | None
    view: np.ndarray


def _scale(focal, baseline):
    for value in (focal, baseline):
        if type(value) not in (int, float):
            raise TypeError("La focal y la base deben ser números reales.")
        if finite_real(value) <= 0:
            raise ValueError("La focal y la base deben ser positivas y finitas.")
    scale = float(focal) * baseline / 1000
    if not isfinite(scale) or scale <= 0:
        raise ValueError("La escala de profundidad está fuera de rango.")
    return scale


def _meters(d, scale):
    if not -1 <= d <= 64:
        raise ValueError("La disparidad debe estar entre −1 y 64.")
    if d <= 0:
        return nan
    z = scale / d
    if z == 0:
        raise ValueError("La profundidad es demasiado pequeña para representarla.")
    return z


def distance(d: int, focal: float, baseline: float) -> float:
    """Calcula Z en metros con d y focal en píxeles y base en milímetros.

    Tanto el descarte (−1) como la disparidad cero carecen de Z finita.
    """
    if type(d) is not int and not isinstance(d, np.integer):
        raise TypeError("La disparidad debe ser entera.")
    return _meters(int(d), _scale(focal, baseline))


def depth_map(
    disparity: np.ndarray,
    focal: float = 700.0,
    baseline: float = 60.0,
    *,
    cancelled: Callable[[], bool] | None = None,
) -> Depth:
    """Conserva Z en doble precisión y reserva el negro para puntos sin Z."""
    if not isinstance(disparity, np.ndarray) or disparity.dtype != np.int16:
        raise TypeError("Se requiere una matriz de disparidades int16.")
    if disparity.ndim != 2 or disparity.size == 0:
        raise ValueError("La matriz debe ser bidimensional y no vacía.")
    scale = _scale(focal, baseline)
    height, width = disparity.shape
    meters = np.empty(disparity.shape, dtype=np.float64)
    view = np.zeros(disparity.shape, dtype=np.uint8)
    count = 0
    near = far = None
    for y in range(height):
        if cancelled is not None and cancelled():
            raise CancelledError
        for x in range(width):
            z = _meters(int(disparity[y, x]), scale)
            meters[y, x] = z
            if isfinite(z):
                count += 1
                if near is None or z < near:
                    near = z
                if far is None or z > far:
                    far = z

    if near is not None and far is not None:
        span = far - near
        for y in range(height):
            if cancelled is not None and cancelled():
                raise CancelledError
            for x in range(width):
                z = float(meters[y, x])
                if isfinite(z):
                    level = (far - z) / span if span else 1.0
                    view[y, x] = 1 + int(254 * level + 0.5)
    return Depth(meters, count, near, far, view)
