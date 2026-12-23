"""Recorte de bajas frecuencias de la DCT-II global y por bloques de 8 × 8."""

from typing import NamedTuple

import numpy as np

from image_processing.core.image import validate_image
from image_processing.operations.compression import (
    Cancel, Reconstruction, apply_mask, check_cancelled, extend_blocks, measure,
)
from image_processing.operations.dct_planes import dct2d


class Prepared(NamedTuple):
    original: np.ndarray
    global_coefficients: np.ndarray
    block_coefficients: np.ndarray


class Comparison(NamedTuple):
    global_result: Reconstruction
    block_result: Reconstruction


def _blocks(plane: np.ndarray, inverse: bool, cancelled: Cancel) -> np.ndarray:
    rows, cols = plane.shape
    result = np.empty(plane.shape, dtype=np.float64)
    for y in range(0, rows, 8):
        for x in range(0, cols, 8):
            check_cancelled(cancelled)
            tile = plane[y:y+8, x:x+8]
            result[y:y+8, x:x+8] = dct2d(tile, inverse=inverse)
    return result


def prepare(plane: np.ndarray, *, cancelled: Cancel = None) -> Prepared:
    """Conserva el original y ambos espectros sobre el mismo soporte extendido."""
    validate_image(plane)
    if plane.ndim != 2 or max(plane.shape) > 512:
        raise ValueError("Se requiere un plano de hasta 512 × 512.")
    check_cancelled(cancelled)
    extended = extend_blocks(plane)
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
        check_cancelled(cancelled)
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
            check_cancelled(cancelled)
            for x in range(0, cols, 8):
                mask[y:y+8, x:x+8] = tile
        count *= coefficients.size // 64
    else:
        mask = _mask(rows, cols, count, cancelled)

    filtered, energy = apply_mask(coefficients, mask, cancelled)
    if blocks:
        restored = _blocks(filtered, True, cancelled)
    else:
        restored = dct2d(filtered, inverse=True, cancelled=cancelled)

    return measure(original, restored, mask, count, energy, cancelled)


def global_only(prepared: Prepared, percent: int, *,
                cancelled: Cancel = None) -> Reconstruction:
    """Figura 6.17 con el presupuesto redondeado una sola vez por imagen."""
    coefficients = prepared.global_coefficients
    count = _budget(coefficients.size, percent)
    return _reconstruct(prepared.original, coefficients, count, False, cancelled)


def compare(prepared: Prepared, percent: int, *,
            cancelled: Cancel = None) -> Comparison:
    """Iguala el número de posiciones retenidas después de redondear por bloque."""
    return compare_count(prepared, _budget(64, percent), cancelled=cancelled)


def compare_count(prepared: Prepared, per_block: int, *,
                  cancelled: Cancel = None) -> Comparison:
    """Presupuesto exacto de una máscara espacial por cada 64 posiciones."""
    if type(per_block) is not int or not 1 <= per_block <= 64:
        raise ValueError("Se requieren de 1 a 64 posiciones por bloque.")
    count = per_block * (prepared.block_coefficients.size // 64)
    return Comparison(
        _reconstruct(prepared.original, prepared.global_coefficients, count,
                     False, cancelled),
        _reconstruct(prepared.original, prepared.block_coefficients, per_block,
                     True, cancelled),
    )
