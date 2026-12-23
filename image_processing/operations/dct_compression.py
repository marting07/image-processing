"""Recorte de bajas frecuencias de la DCT-II global y por bloques de 8 × 8."""

from collections.abc import Callable
from concurrent.futures import CancelledError
from math import inf, log10, sqrt
from typing import NamedTuple

import numpy as np

from image_processing.core.image import validate_image
from image_processing.operations.dct_planes import dct2d
from image_processing.operations.neighborhood import border_index


Cancel = Callable[[], bool] | None


class Prepared(NamedTuple):
    original: np.ndarray
    global_coefficients: np.ndarray
    block_coefficients: np.ndarray


class Reconstruction(NamedTuple):
    restored: np.ndarray
    mask: np.ndarray
    count: int
    rmse: float
    maximum: float
    psnr: float
    energy: float | None


class Comparison(NamedTuple):
    global_result: Reconstruction
    block_result: Reconstruction


def _check(cancelled: Cancel) -> None:
    if cancelled is not None and cancelled():
        raise CancelledError


def _extend(plane: np.ndarray) -> np.ndarray:
    h, w = plane.shape
    rows, cols = h + (-h) % 8, w + (-w) % 8
    extended = np.empty((rows, cols), dtype=np.uint8)
    extended[:h, :w] = plane
    for x in range(w, cols):
        extended[:h, x] = plane[:, border_index(x, w, "reflect")]
    for y in range(h, rows):
        extended[y] = extended[border_index(y, h, "reflect")]
    return extended


def _blocks(plane: np.ndarray, inverse: bool, cancelled: Cancel) -> np.ndarray:
    rows, cols = plane.shape
    result = np.empty(plane.shape, dtype=np.float64)
    for y in range(0, rows, 8):
        for x in range(0, cols, 8):
            _check(cancelled)
            tile = plane[y:y+8, x:x+8]
            result[y:y+8, x:x+8] = dct2d(tile, inverse=inverse)
    return result


def prepare(plane: np.ndarray, *, cancelled: Cancel = None) -> Prepared:
    """Conserva el original y ambos espectros sobre el mismo soporte extendido."""
    validate_image(plane)
    if plane.ndim != 2 or max(plane.shape) > 512:
        raise ValueError("Se requiere un plano de hasta 512 × 512.")
    _check(cancelled)
    extended = _extend(plane)
    spectrum = dct2d(extended, cancelled=cancelled)
    tiles = _blocks(extended, False, cancelled)
    return Prepared(plane.copy(), spectrum, tiles)


def _budget(size: int, percent: int) -> int:
    if type(percent) is not int:
        raise TypeError("El porcentaje debe ser entero.")
    if not 1 <= percent <= 100:
        raise ValueError("Elige un porcentaje de 1 a 100.")
    return (size * percent + 50) // 100


def _mask(rows: int, cols: int, count: int, cancelled: Cancel) -> np.ndarray:
    """En una diagonal se prefiere la frecuencia vertical menor."""
    mask = np.zeros((rows, cols), dtype=np.uint8)
    for diagonal in range(rows + cols - 1):
        _check(cancelled)
        for v in range(max(0, diagonal - cols + 1), min(rows, diagonal + 1)):
            mask[v, diagonal - v] = 255
            count -= 1
            if count == 0:
                return mask
    raise ValueError("Presupuesto mayor que el área de la máscara.")


def _reconstruct(original: np.ndarray, coefficients: np.ndarray, count: int,
                 blocks: bool, cancelled: Cancel) -> Reconstruction:
    rows, cols = coefficients.shape
    if blocks:
        tile = _mask(8, 8, count, cancelled)
        mask = np.empty((rows, cols), dtype=np.uint8)
        for y in range(0, rows, 8):
            _check(cancelled)
            for x in range(0, cols, 8):
                mask[y:y+8, x:x+8] = tile
        count *= coefficients.size // 64
    else:
        mask = _mask(rows, cols, count, cancelled)

    filtered = coefficients.copy()
    kept = lost = 0.0
    for v, line in enumerate(filtered):
        _check(cancelled)
        for u in range(cols):
            value = float(line[u])
            if mask[v, u]:
                kept += value * value
            else:
                lost += value * value
                line[u] = 0.0
    energy = kept / (kept + lost) if kept + lost else None
    if blocks:
        restored = _blocks(filtered, True, cancelled)
    else:
        restored = dct2d(filtered, inverse=True, cancelled=cancelled)

    h, w = original.shape
    if restored.shape != original.shape:
        restored = restored[:h, :w].copy()
    squares = maximum = 0.0
    for y, row in enumerate(original):
        _check(cancelled)
        for x in range(w):
            difference = float(restored[y, x]) - int(row[x])
            squares += difference * difference
            maximum = max(maximum, abs(difference))
    rmse = sqrt(squares / original.size)
    psnr = 20 * log10(255 / rmse) if rmse else inf
    return Reconstruction(restored, mask, count, rmse, maximum, psnr, energy)


def global_only(prepared: Prepared, percent: int, *,
                cancelled: Cancel = None) -> Reconstruction:
    """Figura 6.17 con el presupuesto redondeado una sola vez por imagen."""
    coefficients = prepared.global_coefficients
    count = _budget(coefficients.size, percent)
    return _reconstruct(prepared.original, coefficients, count, False, cancelled)


def compare(prepared: Prepared, percent: int, *,
            cancelled: Cancel = None) -> Comparison:
    """Iguala el número de posiciones retenidas después de redondear por bloque."""
    per_block = _budget(64, percent)
    count = per_block * (prepared.block_coefficients.size // 64)
    return Comparison(
        _reconstruct(prepared.original, prepared.global_coefficients, count,
                     False, cancelled),
        _reconstruct(prepared.original, prepared.block_coefficients, per_block,
                     True, cancelled),
    )
