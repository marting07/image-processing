"""Convolución y correlación bidimensionales con pesos enteros con signo."""

from collections.abc import Callable
from concurrent.futures import CancelledError
from dataclasses import dataclass

import numpy as np

from image_processing.core.image import validate_image
from image_processing.operations.detail import Term
from image_processing.operations.neighborhood import WINDOW_SIZES, border_index, validate_border


def _integer(value, lower, upper, name):
    if type(value) is not int:
        raise TypeError(f"{name} debe ser un entero.")
    if not lower <= value <= upper:
        raise ValueError(f"{name} debe estar entre {lower} y {upper}.")


@dataclass(frozen=True)
class Kernel:
    weights: tuple[tuple[int, ...], ...]
    divisor: int = 1
    offset: int = 0

    def __post_init__(self):
        if type(self.weights) is not tuple:
            raise TypeError("La matriz de pesos debe ser una tupla de tuplas.")
        size = len(self.weights)
        if size not in WINDOW_SIZES:
            raise ValueError("El tamaño debe ser impar entre 1 y 15.")
        for row in self.weights:
            if type(row) is not tuple:
                raise TypeError("Cada fila debe ser una tupla.")
            if len(row) != size:
                raise ValueError("La matriz de pesos debe ser cuadrada.")
            for weight in row:
                _integer(weight, -999, 999, "Cada peso")
        _integer(self.divisor, 1, 99999, "El divisor")
        _integer(self.offset, -255, 255, "El desplazamiento")

    def effective(self, operation: str) -> tuple[tuple[int, ...], ...]:
        """La convolución gira la matriz 180 grados alrededor de su centro."""
        if not isinstance(operation, str):
            raise TypeError("La operación debe ser una cadena.")
        if operation == "correlation":
            return self.weights
        if operation == "convolution":
            return tuple(row[::-1] for row in self.weights[::-1])
        raise ValueError("Operación de núcleo desconocida.")

    def rounded(self, total: int) -> int:
        """Redondea los medios hacia arriba incluso si la suma es negativa."""
        return (total + self.divisor // 2) // self.divisor + self.offset

    def quantize(self, total: int) -> int:
        return min(255, max(0, self.rounded(total)))


def _effective_weights(kernel: Kernel, operation: str, border: str):
    if not isinstance(kernel, Kernel):
        raise TypeError("Se requiere un núcleo válido.")
    validate_border(border)
    return kernel.effective(operation)


def _indices(center, length, border, size):
    start = center - size // 2
    return tuple(border_index(start + i, length, border) for i in range(size))


def pixel_terms(
    image, x, y, kernel: Kernel, operation, border, channel=0
) -> tuple[tuple[Term, ...], ...]:
    """Incluye las muestras exteriores nulas para mostrar la ventana completa."""
    validate_image(image)
    height, width = image.shape[:2]
    _integer(x, 0, width - 1, "La columna")
    _integer(y, 0, height - 1, "La fila")
    _integer(channel, 0, 0 if image.ndim == 2 else 2, "El canal")
    weights = _effective_weights(kernel, operation, border)
    columns = _indices(x, width, border, len(weights))
    rows = _indices(y, height, border, len(weights))
    source = memoryview(image if image.ndim == 2 else image[:, :, channel])
    terms = []
    for sy, row in zip(rows, weights):
        line = []
        for sx, weight in zip(columns, row):
            if sy is None or sx is None:
                line.append(Term(None, 0, weight))
            else:
                line.append(Term((sx, sy), source[sy, sx], weight))
        terms.append(tuple(line))
    return tuple(terms)


def apply_kernel(
    image: np.ndarray,
    kernel: Kernel,
    operation: str,
    border: str,
    *,
    stride: int = 1,
    cancelled: Callable[[], bool] | None = None,
) -> np.ndarray:
    """Muestrea los centros con el paso indicado y conserva los vecinos originales."""
    validate_image(image)
    weights = _effective_weights(kernel, operation, border)
    if type(stride) is not int:
        raise TypeError("El paso debe ser un entero.")
    if stride < 1:
        raise ValueError("El paso debe ser positivo.")

    height, width = image.shape[:2]
    xs, ys = range(0, width, stride), range(0, height, stride)
    output = np.empty((len(ys), len(xs), *image.shape[2:]), dtype=np.uint8)
    source = memoryview(image)
    destination = memoryview(output)
    size = len(weights)
    # Reutiliza los índices de hasta 512 columnas, sin copiar ventanas por píxel.
    block_size = 512
    for start in range(0, len(xs), block_size):
        if cancelled is not None and cancelled():
            raise CancelledError
        columns = [_indices(x, width, border, size) for x in xs[start:start + block_size]]
        for out_y, y in enumerate(ys):
            if cancelled is not None and cancelled():
                raise CancelledError
            rows = _indices(y, height, border, size)
            active = [
                (sy, j, weight)
                for sy, row in zip(rows, weights) if sy is not None
                for j, weight in enumerate(row) if weight
            ]
            for out_x, indices in enumerate(columns, start):
                if image.ndim == 2:
                    total = 0
                    for sy, j, weight in active:
                        sx = indices[j]
                        if sx is not None:
                            total += source[sy, sx] * weight
                    destination[out_y, out_x] = kernel.quantize(total)
                else:
                    red = green = blue = 0
                    for sy, j, weight in active:
                        sx = indices[j]
                        if sx is not None:
                            red += source[sy, sx, 0] * weight
                            green += source[sy, sx, 1] * weight
                            blue += source[sy, sx, 2] * weight
                    destination[out_y, out_x, 0] = kernel.quantize(red)
                    destination[out_y, out_x, 1] = kernel.quantize(green)
                    destination[out_y, out_x, 2] = kernel.quantize(blue)
    return output
