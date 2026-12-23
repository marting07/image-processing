"""Mapas visibles de la práctica de coseno. Las métricas conservan su precisión."""

from concurrent.futures import CancelledError
from typing import NamedTuple

import numpy as np

from image_processing.operations.dct_compression import (
    Cancel, Prepared, Reconstruction, compare, global_only,
)
from image_processing.operations.geometry import round_sample


class View(NamedTuple):
    result: Reconstruction
    image: np.ndarray
    error: np.ndarray


def _display(plane, result, cancelled):
    image = np.empty(plane.shape, dtype=np.uint8)
    error = np.empty(plane.shape, dtype=np.uint8)
    for y, row in enumerate(plane):
        if cancelled is not None and cancelled():
            raise CancelledError
        for x, original in enumerate(row):
            value = float(result.restored[y, x])
            image[y, x] = min(255, max(0, round_sample(value)))
            error[y, x] = min(255, round_sample(4 * abs(value - int(original))))
    return View(result, image, error)


def render(prepared: Prepared, percent: int, figure: bool, *,
           cancelled: Cancel = None) -> tuple[View, ...]:
    if figure:
        results = (global_only(prepared, percent, cancelled=cancelled),)
    else:
        results = compare(prepared, percent, cancelled=cancelled)
    return tuple(_display(prepared.original, result, cancelled) for result in results)
