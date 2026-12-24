"""Coincidencia entre una máscara estimada y la esperada."""

from collections.abc import Callable
from concurrent.futures import CancelledError
from typing import NamedTuple

import numpy as np

from image_processing.core.image import validate_image


class Overlap(NamedTuple):
    """Píxeles comunes, sobrantes y faltantes. Sin objeto en ambas, iou es None."""

    common: int
    extra: int
    missing: int
    iou: float | None


def overlap(
    estimated: np.ndarray,
    expected: np.ndarray,
    *,
    cancelled: Callable[[], bool] | None = None,
) -> Overlap:
    """Divide la intersección de los blancos entre su unión."""
    for mask in (estimated, expected):
        validate_image(mask)
        if mask.ndim != 2:
            raise ValueError("Cada máscara debe ser un plano.")
    if estimated.shape != expected.shape:
        raise ValueError("Las máscaras deben tener el mismo tamaño.")
    first, second = memoryview(estimated), memoryview(expected)
    common = extra = missing = 0
    height, width = estimated.shape
    for y in range(height):
        for x in range(width):
            if x % 512 == 0 and cancelled is not None and cancelled():
                raise CancelledError
            a, b = first[y, x], second[y, x]
            if a not in (0, 255) or b not in (0, 255):
                raise ValueError("Las máscaras solo admiten niveles 0 y 255.")
            if a and b:
                common += 1
            elif a:
                extra += 1
            elif b:
                missing += 1
    union = common + extra + missing
    return Overlap(common, extra, missing, common / union if union else None)
