"""Alineación bilineal y comparación sobre un soporte geométrico común."""

from collections.abc import Callable
from concurrent.futures import CancelledError
from dataclasses import dataclass
from math import sqrt

import numpy as np

from image_processing.core.image import validate_image
from image_processing.operations.geometry import round_sample, sampling_points
from image_processing.operations.matrix import Matrix, inverse, matrix, project


@dataclass(frozen=True)
class Alignment:
    aligned: np.ndarray
    before: np.ndarray
    after: np.ndarray
    valid: np.ndarray
    count: int
    initial: float
    final: float


def _affine_inverse(transform: Matrix) -> Matrix:
    if transform[2][:2] != (0, 0):
        raise ValueError("Se requiere una transformación afín.")
    return inverse(transform)


def _support(width: int, height: int, truth: Matrix,
             cancelled: Callable[[], bool] | None) -> np.ndarray:
    """Reproduce la decisión de fondo de warp en la rejilla móvil."""
    backward = _affine_inverse(matrix(truth))
    support = np.zeros((height, width), dtype=bool)
    for y in range(height):
        for x in range(width):
            if cancelled is not None and x % 512 == 0 and cancelled():
                raise CancelledError
            uv = project(backward, x, y)
            if uv is not None:
                support[y, x] = bool(sampling_points(*uv, width, height, "nearest"))
    return support


def alignment(
    reference: np.ndarray,
    moving: np.ndarray,
    transform: Matrix,
    *,
    truth: Matrix | None = None,
    cancelled: Callable[[], bool] | None = None,
) -> Alignment:
    """Proyecta referencia a móvil y mide ambos RMSE antes de cuantizar.

    La síntesis conocida solo restringe las diferencias y los RMSE. Sin
    muestras en común no hay RMSE definido y se lanza ValueError.
    """
    validate_image(reference)
    validate_image(moving)
    if reference.ndim != 2 or reference.shape != moving.shape:
        raise ValueError("Se requieren dos planos de gris del mismo tamaño.")
    transform = matrix(transform)
    _affine_inverse(transform)  # Comprueba la invertibilidad sin invertir el sentido.
    height, width = reference.shape
    support = None if truth is None else _support(width, height, truth, cancelled)
    aligned = np.zeros(reference.shape, dtype=np.uint8)
    before = np.zeros(reference.shape, dtype=np.uint8)
    after = np.zeros(reference.shape, dtype=np.uint8)
    valid = np.zeros(reference.shape, dtype=bool)
    target, source = memoryview(reference), memoryview(moving)
    initial = final = 0.0
    count = 0
    for y in range(height):
        for x in range(width):
            if cancelled is not None and x % 512 == 0 and cancelled():
                raise CancelledError
            uv = project(transform, x, y)
            if uv is None:
                continue
            points = sampling_points(*uv, width, height, "bilinear")
            if not points:
                continue
            value = 0.0
            common = support is None or support[y, x]
            for i, j, weight in points:
                if weight:
                    value += source[j, i] * weight
                    if support is not None and not support[j, i]:
                        common = False
            aligned[y, x] = round_sample(value)
            if not common:
                continue
            pixel = target[y, x]
            first = abs(pixel - source[y, x])
            last = abs(pixel - value)
            valid[y, x] = True
            before[y, x] = first
            after[y, x] = round_sample(last)
            initial += first * first
            final += last * last
            count += 1
    if not count:
        raise ValueError("No hay píxeles válidos en común para medir el error.")
    return Alignment(aligned, before, after, valid, count,
                     sqrt(initial / count), sqrt(final / count))
