"""Figura 6.20 y comparación con DCT en el mismo plano y soporte."""

from typing import NamedTuple

import numpy as np

from image_processing.lab.compression import View, display
from image_processing.operations.compression import Cancel, check_cancelled
from image_processing.operations.dct_compression import Prepared, compare_count
from image_processing.operations.geometry import round_sample
from image_processing.operations.wavelet_compression import compress


class Study(NamedTuple):
    coefficients: np.ndarray
    preview: np.ndarray
    views: tuple[View, ...]


def _preview(spectrum, levels, cancelled):
    """LL en valores medios y detalles con signo alrededor del gris 128."""
    scale = 1 << levels
    rows, cols = (n // scale for n in spectrum.shape)
    out = np.empty(spectrum.shape, dtype=np.uint8)
    for y, row in enumerate(spectrum):
        check_cancelled(cancelled)
        for x, value in enumerate(row):
            v = float(value)
            level = v / scale if y < rows and x < cols else 128 + v
            out[y, x] = min(255, max(0, round_sample(level)))
    return out


def study(source: np.ndarray | Prepared, levels: int, keep: str, *,
          cancelled: Cancel = None) -> Study:
    """Un par de espectros DCT ya calculados activa la comparación entre bases."""
    compare = isinstance(source, Prepared)
    plane = source.original if compare else source
    spectrum, haar = compress(plane, levels, keep, cancelled=cancelled)
    preview = _preview(spectrum, levels, cancelled)
    views = [display(plane, haar, cancelled)]
    if compare:
        per_block = haar.count * 64 // spectrum.size
        for result in compare_count(source, per_block, cancelled=cancelled):
            views.append(display(plane, result, cancelled))
    return Study(spectrum, preview, tuple(views))
