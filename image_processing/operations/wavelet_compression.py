"""Máscaras de subbandas Haar sobre el soporte de la comparación con 8D."""

import numpy as np

from image_processing.core.image import validate_image
from image_processing.operations.compression import (
    Cancel, Reconstruction, apply_mask, check_cancelled, extend_blocks, measure,
)
from image_processing.operations.wavelet_planes import wavelet2d


def _mask(shape, levels, keep):
    h, w = shape
    rows, cols = h >> levels, w >> levels
    mask = np.zeros(shape, dtype=np.uint8)
    if keep == "all":
        mask[:] = 255
        return mask, h * w
    mask[:rows, :cols] = 255
    if keep == "LL":
        return mask, rows * cols
    # Añadir solo un detalle del nivel más profundo, sin tocar niveles finos.
    y = rows if keep in ("Hy", "HH") else 0
    x = cols if keep in ("Hx", "HH") else 0
    mask[y:y+rows, x:x+cols] = 255
    return mask, 2 * rows * cols


def compress(plane: np.ndarray, levels: int, keep: str = "LL", *,
             cancelled: Cancel = None) -> tuple[np.ndarray, Reconstruction]:
    """Devuelve la TDW completa y el resultado de sintetizar las bandas elegidas."""
    validate_image(plane)
    if plane.ndim != 2 or max(plane.shape) > 512:
        raise ValueError("Se requiere un plano de hasta 512 × 512.")
    if type(levels) is not int or not 1 <= levels <= 3:
        raise ValueError("La práctica de compresión admite de uno a tres niveles.")
    if keep not in ("LL", "Hx", "Hy", "HH", "all"):
        raise ValueError("Selección de bandas desconocida.")
    check_cancelled(cancelled)
    spectrum = wavelet2d(extend_blocks(plane), levels, cancelled=cancelled)
    mask, count = _mask(spectrum.shape, levels, keep)
    filtered, energy = apply_mask(spectrum, mask, cancelled)
    restored = wavelet2d(filtered, levels, inverse=True, cancelled=cancelled)
    return spectrum, measure(plane, restored, mask, count, energy, cancelled)
