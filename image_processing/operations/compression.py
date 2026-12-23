"""Soporte, energía y error comunes a las bases ortonormales de 8D y 8E."""

from collections.abc import Callable
from concurrent.futures import CancelledError
from math import inf, log10, sqrt
from typing import NamedTuple

import numpy as np

from image_processing.operations.neighborhood import border_index


Cancel = Callable[[], bool] | None


class Reconstruction(NamedTuple):
    restored: np.ndarray
    mask: np.ndarray
    count: int
    rmse: float
    maximum: float
    psnr: float
    energy: float | None


def check_cancelled(cancelled: Cancel) -> None:
    if cancelled is not None and cancelled():
        raise CancelledError


def extend_blocks(plane: np.ndarray) -> np.ndarray:
    h, w = plane.shape
    rows, cols = h + (-h) % 8, w + (-w) % 8
    extended = np.empty((rows, cols), dtype=np.uint8)
    extended[:h, :w] = plane
    for x in range(w, cols):
        extended[:h, x] = plane[:, border_index(x, w, "reflect")]
    for y in range(h, rows):
        extended[y] = extended[border_index(y, h, "reflect")]
    return extended


def apply_mask(coefficients, mask, cancelled):
    """Devuelve la copia enmascarada y la fracción de energía en el soporte."""
    filtered = coefficients.copy()
    kept = lost = 0.0
    for v, line in enumerate(filtered):
        check_cancelled(cancelled)
        for u in range(len(line)):
            value = float(line[u])
            if mask[v, u]:
                kept += value * value
            else:
                lost += value * value
                line[u] = 0.0
    energy = kept / (kept + lost) if kept + lost else None
    return filtered, energy


def measure(original, restored, mask, count, energy, cancelled):
    """Recorta antes de medir, sin redondear los niveles reconstruidos."""
    h, w = original.shape
    if restored.shape != original.shape:
        restored = restored[:h, :w].copy()
    squares = maximum = 0.0
    for y, row in enumerate(original):
        check_cancelled(cancelled)
        for x in range(w):
            difference = float(restored[y, x]) - int(row[x])
            squares += difference * difference
            maximum = max(maximum, abs(difference))
    rmse = sqrt(squares / original.size)
    psnr = 20 * log10(255 / rmse) if rmse else inf
    return Reconstruction(restored, mask, count, rmse, maximum, psnr, energy)
