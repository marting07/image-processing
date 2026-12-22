"""Vistas de Fourier y medición del error de la transformada inversa."""

from collections.abc import Callable
from concurrent.futures import CancelledError
import math

import numpy as np

from image_processing.core.image import validate_image


def _validate_index(index, length):
    if type(index) is not int or type(length) is not int:
        raise TypeError("El índice y la longitud deben ser enteros.")
    if not 0 <= index < length:
        raise ValueError("El índice debe pertenecer al eje.")


def frequency_index(index: int, length: int, centered: bool) -> int:
    """Convierte la posición visible al índice natural del coeficiente."""
    _validate_index(index, length)
    if type(centered) is not bool:
        raise TypeError("El centrado debe ser booleano.")
    return (index - length // 2) % length if centered else index


def signed_frequency(index: int, length: int) -> int:
    """Frecuencia en ciclos por eje. Nyquist se representa con signo negativo."""
    _validate_index(index, length)
    return index if index < (length + 1) // 2 else index - length


def _validate_complex(matrix):
    if not isinstance(matrix, np.ndarray) or matrix.dtype != np.complex128:
        raise TypeError("Se requiere una matriz complex128.")
    if matrix.ndim != 2 or matrix.size == 0:
        raise ValueError("La matriz debe ser bidimensional y no vacía.")


def _magnitude(value):
    size = math.hypot(value.real, value.imag)
    if not math.isfinite(size):
        raise ValueError("La magnitud debe ser finita.")
    return size


def spectrum_views(
    coefficients: np.ndarray,
    *,
    centered: bool = True,
    logarithmic: bool = True,
    cancelled: Callable[[], bool] | None = None,
) -> tuple[np.ndarray, np.ndarray]:
    """Normaliza la magnitud o log1p(magnitud) respecto del máximo.

    La fase de −π a π se codifica de 0 a 255. Si la magnitud no supera
    10⁻¹² del máximo, se asigna 128 para ocultar fases debidas al redondeo.
    El centrado solo modifica las posiciones en las dos vistas.
    """
    _validate_complex(coefficients)
    if type(centered) is not bool or type(logarithmic) is not bool:
        raise TypeError("El centrado y la escala logarítmica deben ser booleanos.")
    height, width = coefficients.shape
    peak = 0.0
    for y in range(height):
        if cancelled is not None and cancelled():
            raise CancelledError
        for x in range(width):
            peak = max(peak, _magnitude(complex(coefficients[y, x])))

    scale = math.log1p(peak) if logarithmic else peak
    threshold = peak * 1e-12
    magnitude = np.empty(coefficients.shape, dtype=np.uint8)
    phase = np.empty(coefficients.shape, dtype=np.uint8)
    columns = [frequency_index(x, width, centered) for x in range(width)]
    for y in range(height):
        if cancelled is not None and cancelled():
            raise CancelledError
        row = frequency_index(y, height, centered)
        for x, column in enumerate(columns):
            value = complex(coefficients[row, column])
            size = _magnitude(value)
            level = math.log1p(size) if logarithmic else size
            magnitude[y, x] = int(255 * (level / scale) + 0.5) if scale else 0
            angle = math.atan2(value.imag, value.real) if size > threshold else 0.0
            phase[y, x] = int(127.5 * (1 + angle / math.pi) + 0.5)
    return magnitude, phase


def reconstruction(
    inverted: np.ndarray,
    original: np.ndarray,
    *,
    cancelled: Callable[[], bool] | None = None,
) -> tuple[np.ndarray, float, float]:
    """Cuantiza la parte real y mide el error complejo antes del redondeo."""
    _validate_complex(inverted)
    validate_image(original)
    if original.shape != inverted.shape:
        raise ValueError("La imagen gris y la inversa deben tener la misma forma.")
    height, width = inverted.shape
    output = np.empty(original.shape, dtype=np.uint8)
    maximum = 0.0
    squares = 0.0
    for y in range(height):
        if cancelled is not None and cancelled():
            raise CancelledError
        for x in range(width):
            value = complex(inverted[y, x])
            error = _magnitude(value - int(original[y, x]))
            # Suma de cuadrados en unidades del máximo para evitar desbordes.
            if error > maximum:
                squares = squares * (maximum / error) ** 2 + 1
                maximum = error
            elif error:
                squares += (error / maximum) ** 2
            output[y, x] = int(min(255, max(0, value.real)) + 0.5)
    return output, maximum, maximum * math.sqrt(squares / original.size)
