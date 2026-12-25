"""Tensor de estructura, valores propios y máximos locales de la respuesta."""

from collections.abc import Callable
from concurrent.futures import CancelledError
from math import atan2, ceil, degrees, hypot, isfinite
from typing import NamedTuple

import numpy as np

from image_processing.core.image import validate_image

from .spatial_derivatives import convolve_axis
from .spatial_kernels import gaussian_derivative, smooth_kernel


BORDER = "reflect"
# Por debajo de este valor la respuesta de un plano uint8 es solo redondeo.
FLOOR = 1e-6


class Tensor(NamedTuple):
    """Planos float64. major ≥ minor ≥ 0 en niveles² por píxel²."""

    dx: np.ndarray
    dy: np.ndarray
    xx: np.ndarray
    xy: np.ndarray
    yy: np.ndarray
    major: np.ndarray
    minor: np.ndarray
    margin: int


class Point(NamedTuple):
    x: int
    y: int
    response: float


def support(sigma: float) -> int:
    """Radio que alcanza tres desviaciones. Con σ ≤ 2.5 no supera 8."""
    if type(sigma) not in (int, float):
        raise TypeError("La desviación debe ser real.")
    if not 0.6 <= sigma <= 2.5:
        raise ValueError("La desviación debe estar entre 0.6 y 2.5 píxeles.")
    return ceil(3 * sigma)


def eigenvalues(xx: float, xy: float, yy: float) -> tuple[float, float]:
    """Valores propios de una matriz simétrica semidefinida, de mayor a menor."""
    trace, gap = xx + yy, hypot(xx - yy, 2 * xy)
    return (trace + gap) / 2, max(0.0, (trace - gap) / 2)


def direction(xx: float, xy: float, yy: float) -> float | None:
    """Ángulo en [0°, 180°) del cambio máximo. Con λ₁ = λ₂ no hay dirección."""
    if hypot(xx - yy, 2 * xy) <= 1e-9 * (xx + yy) + 1e-12:
        return None
    # El segundo módulo evita devolver 180 al redondear un ángulo negativo mínimo.
    return degrees(atan2(2 * xy, xx - yy)) / 2 % 180 % 180


def structure_tensor(plane: np.ndarray, derivative: float, window: float, *,
                     cancelled: Callable[[], bool] | None = None) -> Tensor:
    """Promedia los productos del gradiente gaussiano con una ventana gaussiana."""
    validate_image(plane)
    if plane.ndim != 2 or max(plane.shape) > 512:
        raise ValueError("Se requiere un plano gris de hasta 512 × 512.")
    near, wide = support(derivative), support(window)
    smooth = smooth_kernel("gaussian", near, derivative)
    slope = gaussian_derivative(1, near, derivative)

    def separable(data, horizontal, vertical):
        return convolve_axis(convolve_axis(data, horizontal, BORDER, cancelled),
                             vertical, BORDER, cancelled, vertical=True)

    dx, dy = separable(plane, slope, smooth), separable(plane, smooth, slope)
    products = tuple(np.empty(plane.shape, dtype=np.float64) for _ in range(3))
    height, width = plane.shape
    for y in range(height):
        if cancelled is not None and cancelled():
            raise CancelledError
        for x in range(width):
            gx, gy = float(dx[y, x]), float(dy[y, x])
            products[0][y, x] = gx * gx
            products[1][y, x] = gx * gy
            products[2][y, x] = gy * gy

    weights = smooth_kernel("gaussian", wide, window)
    xx, xy, yy = (separable(product, weights, weights) for product in products)
    major = np.empty(plane.shape, dtype=np.float64)
    minor = np.empty(plane.shape, dtype=np.float64)
    for y in range(height):
        if cancelled is not None and cancelled():
            raise CancelledError
        for x in range(width):
            major[y, x], minor[y, x] = eigenvalues(float(xx[y, x]), float(xy[y, x]), float(yy[y, x]))
    return Tensor(dx, dy, xx, xy, yy, major, minor, near + wide)


def corner_response(tensor: Tensor, method: str, k: float = 0.05, *,
                    cancelled: Callable[[], bool] | None = None) -> np.ndarray:
    """λ₂ de Shi y Tomasi, o λ₁λ₂ − k(λ₁ + λ₂)² de Harris y Stephens."""
    if method not in ("minimum", "harris"):
        raise ValueError("Respuesta desconocida.")
    if method == "minimum":
        return tensor.minor.copy()
    if type(k) not in (int, float):
        raise TypeError("k debe ser real.")
    # Con λ₁ = λ₂ la respuesta es λ²(1 − 4k), nula en k = 0.25.
    if not 0 < k < 0.25:
        raise ValueError("k debe estar entre 0 y 0.25.")
    height, width = tensor.major.shape
    output = np.empty((height, width), dtype=np.float64)
    for y in range(height):
        if cancelled is not None and cancelled():
            raise CancelledError
        for x in range(width):
            a, b = float(tensor.major[y, x]), float(tensor.minor[y, x])
            output[y, x] = a * b - k * (a + b) ** 2
    return output


def _is_maximum(response, x, y, radius, margin):
    height, width = response.shape
    value = response[y, x]
    for j in range(max(margin, y - radius), min(height - margin, y + radius + 1)):
        for i in range(max(margin, x - radius), min(width - margin, x + radius + 1)):
            other = response[j, i]
            # En un empate gana el primero por filas.
            if other > value or (other == value and (j, i) < (y, x)):
                return False
    return True


def local_maxima(response: np.ndarray, fraction: float, radius: int, margin: int = 0, *,
                 cancelled: Callable[[], bool] | None = None) -> tuple[Point, ...]:
    """Máximos de su ventana de lado 2·radius + 1, de mayor a menor respuesta.

    Se exige una fracción del máximo global. margin descarta la franja en la
    que la extensión del borde interviene en el tensor.
    """
    if type(fraction) not in (int, float) or type(radius) is not int or type(margin) is not int:
        raise TypeError("Se requieren una fracción real, un radio entero y un margen entero.")
    if not isfinite(fraction) or not 0 < fraction <= 1 or radius < 1 or margin < 0:
        raise ValueError("Se requieren una fracción entre 0 y 1, radio positivo y margen no negativo.")
    height, width = response.shape
    values = memoryview(np.ascontiguousarray(response, dtype=np.float64))
    peak = 0.0
    for y in range(margin, height - margin):
        for x in range(margin, width - margin):
            peak = max(peak, values[y, x])
    if peak <= FLOOR:
        return ()
    limit = max(FLOOR, fraction * peak)
    points = []
    for y in range(margin, height - margin):
        if cancelled is not None and cancelled():
            raise CancelledError
        for x in range(margin, width - margin):
            if values[y, x] >= limit and _is_maximum(values, x, y, radius, margin):
                points.append(Point(x, y, values[y, x]))
    points.sort(key=lambda p: (-p.response, p.y, p.x))
    return tuple(points)
