"""Suavizado, gradiente y Hessiano por convolución separable en gris."""

from collections.abc import Callable
from concurrent.futures import CancelledError
from math import atan2, degrees, hypot, nan

import numpy as np

from image_processing.core.image import validate_image

from .neighborhood import border_index, validate_border
from .spatial_kernels import difference_kernel, gaussian_derivative, smooth_kernel


def convolve_axis(
    plane: np.ndarray,
    kernel: tuple[float, ...],
    border: str,
    cancelled: Callable[[], bool] | None,
    *,
    vertical: bool = False,
) -> np.ndarray:
    """Convoluciona filas o columnas sin copiar la entrada al cambiar de eje."""
    output = np.empty(plane.shape, dtype=np.float64)
    source = memoryview(plane.T if vertical else plane)
    target = memoryview(output.T if vertical else output)
    height, width = source.shape
    radius = len(kernel) // 2
    windows = []
    for center in range(width):
        pairs = []
        for offset, weight in enumerate(kernel, -radius):
            index = border_index(center - offset, width, border)
            if index is not None and weight != 0:
                pairs.append((index, weight))
        windows.append(pairs)

    for y in range(height):
        if cancelled is not None and cancelled():
            raise CancelledError
        for x, pairs in enumerate(windows):
            total = 0.0
            for index, weight in pairs:
                total += source[y, index] * weight
            target[y, x] = total
    return output


def gaussian_gradient(plane: np.ndarray, radius: int, sigma: float, border: str, *,
                      cancelled: Callable[[], bool] | None = None) -> tuple[np.ndarray, np.ndarray]:
    """Dx y Dy con derivada de gaussiana en un eje y suavizado en el otro."""
    smooth = smooth_kernel("gaussian", radius, sigma)
    slope = gaussian_derivative(1, radius, sigma)
    return tuple(convolve_axis(convolve_axis(plane, horizontal, border, cancelled),
                               vertical, border, cancelled, vertical=True)
                 for horizontal, vertical in ((slope, smooth), (smooth, slope)))


def analyze(
    plane: np.ndarray,
    kind: str,
    radius: int,
    sigma: float,
    method: str,
    border: str,
    *,
    cancelled: Callable[[], bool] | None = None,
) -> dict[str, np.ndarray]:
    """Devuelve nueve planos float64. El ángulo en grados crece hacia abajo."""
    validate_image(plane)
    if plane.ndim != 2 or max(plane.shape) > 512:
        raise ValueError("Se requiere un plano gris de hasta 512 × 512.")
    validate_border(border)
    if not isinstance(method, str):
        raise TypeError("El método debe ser una cadena.")
    if method not in ("central", "smoothed", "gaussian"):
        raise ValueError("Método de derivación desconocido.")
    if method == "gaussian" and kind != "gaussian":
        raise ValueError("Las derivadas gaussianas requieren suavizado gaussiano.")

    def horizontal(data, kernel):
        return convolve_axis(data, kernel, border, cancelled)

    def vertical(data, kernel):
        return convolve_axis(data, kernel, border, cancelled, vertical=True)

    g = smooth_kernel(kind, radius, sigma)
    smooth_x = horizontal(plane, g)
    smooth = vertical(smooth_x, g)
    if method == "gaussian":
        first = gaussian_derivative(1, radius, sigma)
        second = gaussian_derivative(2, radius, sigma)
        # La mixta comparte la primera pasada con dx, sin suavizar dos veces.
        first_x = horizontal(plane, first)
        dx = vertical(first_x, g)
        dxx = vertical(horizontal(plane, second), g)
        dy = vertical(smooth_x, first)
        dyy = vertical(smooth_x, second)
    else:
        data = smooth if method == "smoothed" else plane
        first = difference_kernel(1)
        second = difference_kernel(2)
        first_x = dx = horizontal(data, first)
        dxx = horizontal(data, second)
        dy = vertical(data, first)
        dyy = vertical(data, second)
    dxy = vertical(first_x, first)

    laplacian = np.empty(plane.shape, dtype=np.float64)
    magnitude = np.empty(plane.shape, dtype=np.float64)
    angle = np.empty(plane.shape, dtype=np.float64)
    height, width = plane.shape
    for y in range(height):
        if cancelled is not None and cancelled():
            raise CancelledError
        for x in range(width):
            gx, gy = float(dx[y, x]), float(dy[y, x])
            length = hypot(gx, gy)
            laplacian[y, x] = float(dxx[y, x]) + float(dyy[y, x])
            magnitude[y, x] = length
            angle[y, x] = degrees(atan2(gy, gx)) if length > 1e-10 else nan

    return {
        "smooth": smooth, "dx": dx, "dy": dy,
        "dxx": dxx, "dxy": dxy, "dyy": dyy,
        "laplacian": laplacian, "magnitude": magnitude, "angle": angle,
    }
