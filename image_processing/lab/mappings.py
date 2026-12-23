"""Comparaciones de geometría sobre el lienzo de entrada completo."""

from concurrent.futures import CancelledError
from dataclasses import dataclass

import numpy as np

from image_processing.operations.forward import Forward, forward_map
from image_processing.operations.geometry import sampling_points, warp
from image_processing.operations.homography import Fit, Point, estimate_homography, reprojection_rmse
from image_processing.operations.log_polar import log_polar
from image_processing.operations.matrix import Matrix, affine, inverse, project


def scale_example():
    image = np.array([[1 + 6*y + x for x in range(6)] for y in range(4)], dtype=np.uint8)
    return image, affine(6, 4, sx=1.5, sy=1.5, centered=False)


@dataclass(frozen=True)
class Comparison:
    direct: Forward
    backward: np.ndarray
    mask: np.ndarray
    interior: int


def compare_maps(image, matrix: Matrix, interpolation, rounding, *, cancelled=None):
    """Clasifica huecos dentro del soporte inverso, colisiones y fondo sin usar el color."""
    direct = forward_map(image, matrix, rounding=rounding, cancelled=cancelled)
    backward = warp(image, matrix, interpolation, cancelled=cancelled)
    h, w = image.shape[:2]
    inv = inverse(matrix)
    mask = np.zeros((h, w), np.uint8)
    marks, counts = memoryview(mask), memoryview(direct.counts)
    interior = 0
    for y in range(h):
        for x in range(w):
            if x % 512 == 0 and cancelled is not None and cancelled():
                raise CancelledError
            if counts[y, x] > 1:
                marks[y, x] = 2
            elif counts[y, x] == 0:
                uv = project(inv, x, y)
                if uv is not None and sampling_points(*uv, w, h, interpolation):
                    marks[y, x] = 1
                    interior += 1
                else:
                    marks[y, x] = 3
    return Comparison(direct, backward, mask, interior)


@dataclass(frozen=True)
class PolarPair:
    polar: np.ndarray
    restored: np.ndarray
    mae: float


def polar_pair(image, interpolation, *, cancelled=None):
    polar = log_polar(image, interpolation=interpolation, cancelled=cancelled)
    restored = log_polar(polar, inverse=True, interpolation=interpolation, cancelled=cancelled)
    # Comparar todas las muestras, incluidas las que reciben fondo en la ida.
    error = 0
    for i, (a, b) in enumerate(zip(image.flat, restored.flat, strict=True)):
        if i % 16384 == 0 and cancelled is not None and cancelled():
            raise CancelledError
        error += abs(int(a) - int(b))
    return PolarPair(polar, restored, error / image.size)


@dataclass(frozen=True)
class Correspondence:
    source: Point
    target: Point
    reserved: bool = False


def example_pairs(width, height):
    """Genera cuatro controles y dos comprobaciones con una proyectiva conocida."""
    w, h = width - 1, height - 1
    if w < 1 or h < 1:
        return ()
    matrix = ((0.92, 0.08*w/h, 0.03*w), (0.08*h/w, 0.87, 0.08*h), (0.18/w, -0.07/h, 1.0))
    points = ((0.1, 0.1), (0.9, 0.1), (0.9, 0.9), (0.1, 0.9), (0.5, 0.5), (0.3, 0.65))
    return tuple(Correspondence((x*w, y*h), project(matrix, x*w, y*h), i >= 4)
                 for i, (x, y) in enumerate(points))


@dataclass(frozen=True)
class Projection:
    fit: Fit
    check_rmse: float | None
    image: np.ndarray


def fit_pairs(image, pairs, interpolation, *, cancelled=None):
    train = [p for p in pairs if not p.reserved]
    checks = [p for p in pairs if p.reserved]
    fit = estimate_homography([p.source for p in train], [p.target for p in train])
    error = None
    if checks:
        error = reprojection_rmse(fit.matrix, [p.source for p in checks], [p.target for p in checks])
    output = warp(image, fit.matrix, interpolation, cancelled=cancelled)
    return Projection(fit, error, output)
