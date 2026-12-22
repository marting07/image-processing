"""Recorrido inverso de una homografía sobre centros de píxel."""

from collections.abc import Callable
from concurrent.futures import CancelledError
from math import floor

import numpy as np

from image_processing.core.image import validate_image
from image_processing.operations.matrix import Matrix, inverse, project


Points = tuple[tuple[int, int, float], ...]
_EDGE_EPSILON = 1e-9
_INDEX_EPSILON = 1e-12
# Una diferencia de 255 entre vecinos amplifica el error de la coordenada.
_SAMPLE_EPSILON = 1e-9


def _round_half_up(value: float, tolerance: float) -> int:
    """Desempata hacia arriba incluso si la proyección perdió unas cifras."""
    lower = floor(value)
    return lower + int(value - lower >= 0.5 - tolerance)


def nearest_index(value: float) -> int:
    return _round_half_up(value, _INDEX_EPSILON)


def round_sample(value: float) -> int:
    return _round_half_up(value, _SAMPLE_EPSILON)


def _check_interpolation(interpolation: str) -> None:
    if not isinstance(interpolation, str):
        raise TypeError("La interpolación debe ser una cadena.")
    if interpolation not in ("nearest", "bilinear"):
        raise ValueError("Interpolación desconocida.")


def sampling_points(
    u: float, v: float, width: int, height: int, interpolation: str
) -> Points:
    """Devuelve (columna, fila, peso) por vecino, o una tupla vacía para el fondo."""
    _check_interpolation(interpolation)
    if type(width) is not int or type(height) is not int:
        raise TypeError("Las dimensiones deben ser enteras.")
    if width < 1 or height < 1:
        raise ValueError("Las dimensiones deben ser positivas.")
    return _points(u, v, width - 1, height - 1, interpolation)


def _points(u: float, v: float, right: int, bottom: int, interpolation: str) -> Points:
    # Admitir solo el error de cálculo junto al borde, antes de elegir el vecino.
    if not (-_EDGE_EPSILON <= u <= right + _EDGE_EPSILON
            and -_EDGE_EPSILON <= v <= bottom + _EDGE_EPSILON):
        return ()
    if u < 0 or u > right:
        u = 0.0 if u < 0 else float(right)
    if v < 0 or v > bottom:
        v = 0.0 if v < 0 else float(bottom)
    if interpolation == "nearest":
        return ((nearest_index(u), nearest_index(v), 1.0),)

    x, y = int(u), int(v)
    dx, dy = u - x, v - y
    # En el último centro el vecino siguiente tiene peso cero y repite el índice.
    x1 = x + 1 if x < right else x
    y1 = y + 1 if y < bottom else y
    return (
        (x, y, (1 - dx) * (1 - dy)),
        (x1, y, dx * (1 - dy)),
        (x, y1, (1 - dx) * dy),
        (x1, y1, dx * dy),
    )


def sampled_values(image: np.ndarray, points: Points) -> tuple[float, ...]:
    """Acumula los vecinos de sampling_points sin cuantizar, en gris o en RGB."""
    validate_image(image)
    return _values(memoryview(image), points)


def _values(source: memoryview, points: Points) -> tuple[float, ...]:
    if source.ndim == 2:
        gray = 0.0
        for x, y, weight in points:
            gray += source[y, x] * weight
        return (gray,)
    red = green = blue = 0.0
    for x, y, weight in points:
        red += source[y, x, 0] * weight
        green += source[y, x, 1] * weight
        blue += source[y, x, 2] * weight
    return red, green, blue


def warp(
    image: np.ndarray,
    h: Matrix,
    interpolation: str = "bilinear",
    *,
    stride: int = 1,
    cancelled: Callable[[], bool] | None = None,
) -> np.ndarray:
    """Transforma con H de origen a destino. El paso solo reduce la rejilla de salida."""
    validate_image(image)
    _check_interpolation(interpolation)
    if type(stride) is not int:
        raise TypeError("El paso debe ser un entero.")
    if stride < 1:
        raise ValueError("El paso debe ser positivo.")

    backward = inverse(h)
    height, width = image.shape[:2]
    xs, ys = range(0, width, stride), range(0, height, stride)
    output = np.zeros((len(ys), len(xs), *image.shape[2:]), dtype=np.uint8)
    source, destination = memoryview(image), memoryview(output)
    gray = image.ndim == 2
    for j, y in enumerate(ys):
        for i, x in enumerate(xs):
            if cancelled is not None and i % 512 == 0 and cancelled():
                raise CancelledError
            uv = project(backward, x, y)
            if uv is None:
                continue
            points = _points(uv[0], uv[1], width - 1, height - 1, interpolation)
            if not points:
                continue
            # Una combinación convexa de muestras uint8 permanece en [0, 255].
            values = _values(source, points)
            if gray:
                destination[j, i] = round_sample(values[0])
            else:
                for channel, value in enumerate(values):
                    destination[j, i, channel] = round_sample(value)
    return output
