"""Práctica de registro. La transformación conocida se reserva para evaluar."""

from dataclasses import dataclass
from math import hypot

import numpy as np

from image_processing.core.image import validate_image
from image_processing.operations.alignment import Alignment, alignment
from image_processing.operations.color import to_grayscale
from image_processing.operations.geometry import warp
from image_processing.operations.matrix import Matrix, project
from image_processing.operations.registration import Fit, register


@dataclass(frozen=True)
class Pair:
    reference: np.ndarray
    moving: np.ndarray
    truth: Matrix | None


@dataclass(frozen=True)
class Registration:
    fit: Fit
    comparison: Alignment
    corner_error: float | None


def region(image):
    """Recorta el centro antes de enviar la referencia al proceso hijo."""
    validate_image(image)
    h, w = image.shape[:2]
    if min(w, h) < 32:
        raise ValueError("Registro requiere al menos 32 píxeles por eje.")
    x, y = max(0, w - 512) // 2, max(0, h - 512) // 2
    return image[y:y + 512, x:x + 512]


def prepare(reference, *, truth=None, moving=None, cancelled=None):
    """Simular una móvil o usar la segunda captura sobre la misma rejilla."""
    if (moving is None) == (truth is None):
        raise ValueError("Elige una transformación o una segunda imagen.")
    base = to_grayscale(region(reference), cancelled=cancelled)
    if moving is None:
        target = warp(base, truth, cancelled=cancelled)
    else:
        validate_image(moving)
        if moving.shape[:2] != reference.shape[:2]:
            raise ValueError("Las dos imágenes deben tener el mismo ancho y alto.")
        target = to_grayscale(region(moving), cancelled=cancelled)
    return Pair(base, target, truth)


def estimate(pair, method, iterations, *, cancelled=None):
    fit = register(pair.reference, pair.moving, method, iterations=iterations, cancelled=cancelled)
    comparison = alignment(pair.reference, pair.moving, fit.matrix, truth=pair.truth,
                           cancelled=cancelled)
    error = None
    if pair.truth is not None:
        h, w = pair.reference.shape
        error = 0.0
        for y in (0, h - 1):
            for x in (0, w - 1):
                u, v = project(fit.matrix, x, y)
                a, b = project(pair.truth, x, y)
                error = max(error, hypot(u - a, v - b))
    return Registration(fit, comparison, error)
