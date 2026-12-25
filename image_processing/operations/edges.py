"""Bordes por gradiente, supresión de no máximos y umbral con histéresis."""

from collections.abc import Callable
from concurrent.futures import CancelledError
from math import hypot, isfinite
from typing import NamedTuple

import numpy as np

from image_processing.core.image import validate_image

from .components import connected_components
from .spatial_derivatives import convolve_axis, gaussian_gradient
from .spatial_kernels import difference_kernel, smooth_kernel
from .structure_tensor import support


BORDER = "reflect"
# Un gradiente menor en un plano uint8 procede solo del redondeo.
FLOOR = 1e-6


class Gradient(NamedTuple):
    """Planos float64 en niveles por píxel. thin es cero fuera de los máximos."""

    dx: np.ndarray
    dy: np.ndarray
    magnitude: np.ndarray
    thin: np.ndarray


class Edges(NamedTuple):
    """states vale 0 sin máximo, 1 bajo el umbral, 2 débil suelto, 3 débil unido y 4 fuerte."""

    states: np.ndarray
    mask: np.ndarray
    counts: tuple[int, int, int, int, int]
    pieces: int


def across(magnitude, x: int, y: int, gx: float, gy: float) -> tuple[float, float]:
    """Magnitud a ambos lados en la dirección del gradiente.

    La recta corta el contorno de la vecindad de 3 × 3 entre dos centros y se
    interpola entre ellos. El orden no depende del signo del gradiente.
    """
    # Un gx que solo es redondeo no debe decidir el sentido de un borde horizontal.
    upright = abs(gx) <= 1e-9 * abs(gy)
    if gy < 0 if upright else gx < 0:
        gx, gy = -gx, -gy
    if gx >= abs(gy):
        step = 1 if gy >= 0 else -1
        t = abs(gy) / gx
        before = (1 - t) * magnitude[y, x - 1] + t * magnitude[y - step, x - 1]
        after = (1 - t) * magnitude[y, x + 1] + t * magnitude[y + step, x + 1]
        return before, after
    step = 1 if gy > 0 else -1
    t = abs(gx / gy)
    before = (1 - t) * magnitude[y - step, x] + t * magnitude[y - step, x - 1]
    after = (1 - t) * magnitude[y + step, x] + t * magnitude[y + step, x + 1]
    return before, after


def thin_edges(dx, dy, magnitude, *, cancelled: Callable[[], bool] | None = None) -> np.ndarray:
    """Conserva la magnitud solo donde es máxima a través del borde.

    Un borde entre dos píxeles da dos valores iguales y se toma el primero. La
    tolerancia evita que el redondeo decida el empate de forma distinta en cada fila.
    """
    gx, gy, m = (memoryview(np.ascontiguousarray(plane, dtype=np.float64))
                 for plane in (dx, dy, magnitude))
    height, width = m.shape
    output = np.zeros((height, width), dtype=np.float64)
    for y in range(1, height - 1):
        if cancelled is not None and cancelled():
            raise CancelledError
        for x in range(1, width - 1):
            value = m[y, x]
            if value <= FLOOR:
                continue
            before, after = across(m, x, y, gx[y, x], gy[y, x])
            slack = 1e-9 * value
            if value > before + slack and value >= after - slack:
                output[y, x] = value
    return output


def edge_gradient(plane: np.ndarray, operator: str, sigma: float = 1.0, *,
                  cancelled: Callable[[], bool] | None = None) -> Gradient:
    """Deriva con gaussianas o con Sobel normalizado y adelgaza la magnitud."""
    validate_image(plane)
    if plane.ndim != 2 or max(plane.shape) > 512:
        raise ValueError("Se requiere un plano gris de hasta 512 × 512.")
    if operator == "gaussian":
        dx, dy = gaussian_gradient(plane, support(sigma), sigma, BORDER, cancelled=cancelled)
    elif operator == "sobel":
        # Pesos (1, 2, 1)/4 y (1, 0, −1)/2. Equivale a la máscara de Sobel entre ocho.
        smooth, slope = smooth_kernel("binomial", 1), difference_kernel(1)
        dx, dy = (convolve_axis(convolve_axis(plane, a, BORDER, cancelled),
                                b, BORDER, cancelled, vertical=True)
                  for a, b in ((slope, smooth), (smooth, slope)))
    else:
        raise ValueError("Operador de gradiente desconocido.")
    magnitude = np.empty(plane.shape, dtype=np.float64)
    for y in range(plane.shape[0]):
        if cancelled is not None and cancelled():
            raise CancelledError
        for x in range(plane.shape[1]):
            magnitude[y, x] = hypot(float(dx[y, x]), float(dy[y, x]))
    return Gradient(dx, dy, magnitude, thin_edges(dx, dy, magnitude, cancelled=cancelled))


def hysteresis(thin: np.ndarray, low: float, high: float, *,
               cancelled: Callable[[], bool] | None = None) -> Edges:
    """Acepta los máximos de al menos high y los de al menos low unidos a ellos.

    La unión se busca por grupos de ocho vecinos con las regiones de 13A.
    """
    if any(type(level) not in (int, float) for level in (low, high)):
        raise TypeError("Los umbrales deben ser reales.")
    if not (isfinite(high) and 0 < low <= high):
        raise ValueError("Se requiere 0 < umbral bajo ≤ umbral alto.")
    height, width = thin.shape
    candidates = np.zeros((height, width), dtype=np.uint8)
    for y in range(height):
        if cancelled is not None and cancelled():
            raise CancelledError
        for x in range(width):
            if thin[y, x] >= low:
                candidates[y, x] = 255
    labels = connected_components(candidates, 8, cancelled=cancelled).labels
    accepted = set()
    for y in range(height):
        for x in range(width):
            if thin[y, x] >= high:
                accepted.add(int(labels[y, x]))
    states = np.zeros((height, width), dtype=np.uint8)
    mask = np.zeros((height, width), dtype=np.uint8)
    counts = [0] * 5
    for y in range(height):
        if cancelled is not None and cancelled():
            raise CancelledError
        for x in range(width):
            value = float(thin[y, x])
            if value >= high:
                state = 4
            elif value >= low:
                state = 3 if int(labels[y, x]) in accepted else 2
            else:
                state = 1 if value > 0 else 0
            states[y, x] = state
            counts[state] += 1
            if state >= 3:
                mask[y, x] = 255
    return Edges(states, mask, tuple(counts), len(accepted))
