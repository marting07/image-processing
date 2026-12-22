"""Correspondencias rectificadas por bloques, con d = x_izquierda − x_derecha."""

from collections.abc import Callable
from concurrent.futures import CancelledError
from dataclasses import dataclass

import numpy as np

from image_processing.core.image import validate_image


@dataclass(frozen=True)
class Matches:
    """Disparidades válidas y mínimos locales derechos. −1 indica ausencia."""

    disparity: np.ndarray
    reverse: np.ndarray
    status: np.ndarray  # 0 válida, 1 soporte insuficiente, 2 empate, 3 inconsistente
    cost: np.ndarray  # Mejor coste izquierdo, incluso si se rechaza. −1 sin ventana.


def _validate(left, right, size, maximum, metric):
    validate_image(left)
    validate_image(right)
    if left.ndim != 2 or left.shape != right.shape:
        raise ValueError("Se requieren dos planos grises del mismo tamaño.")
    height, width = left.shape
    if max(height, width) > 512:
        raise ValueError("Cada eje admite hasta 512 muestras.")
    if type(size) is not int or not 3 <= size <= 15 or size % 2 == 0 or size > height:
        raise ValueError("La ventana debe ser impar, de 3 a 15, y caber en la imagen.")
    if type(maximum) is not int or not 1 <= maximum <= min(64, width - size):
        raise ValueError("La disparidad máxima debe estar entre 1 y min(64, ancho − ventana).")
    if not isinstance(metric, str) or metric not in ("sad", "ssd"):
        raise ValueError("La métrica debe ser sad o ssd.")


def costs_at(left: np.ndarray, right: np.ndarray, x: int, y: int, *,
             size: int = 7, maximum: int = 16, metric: str = "sad") -> tuple[int | None, ...]:
    """Recorre directamente las ventanas para inspeccionar un centro izquierdo."""
    _validate(left, right, size, maximum, metric)
    height, width = left.shape
    if type(x) is not int or type(y) is not int or not (0 <= x < width and 0 <= y < height):
        raise ValueError("El centro debe ser un píxel de la imagen.")
    r = size // 2
    costs = []
    a, b = memoryview(left), memoryview(right)
    for d in range(maximum + 1):
        if x - d < r or x + r >= width or y < r or y + r >= height:
            costs.append(None)
            continue
        total = 0
        for j in range(y - r, y + r + 1):
            for i in range(x - r, x + r + 1):
                delta = a[j, i] - b[j, i - d]
                total += abs(delta) if metric == "sad" else delta * delta
        costs.append(total)
    return tuple(costs)


def match(left: np.ndarray, right: np.ndarray, *, size: int = 7,
          maximum: int = 16, metric: str = "sad",
          cancelled: Callable[[], bool] | None = None) -> Matches:
    """Busca mínimos únicos en ambos sentidos y exige regreso al mismo píxel."""
    _validate(left, right, size, maximum, metric)
    height, width = left.shape
    r = size // 2
    a, b = memoryview(left), memoryview(right)
    result = Matches(
        np.full(left.shape, -1, dtype=np.int16),
        np.full(left.shape, -1, dtype=np.int16),
        np.full(left.shape, 1, dtype=np.uint8),
        np.full(left.shape, -1, dtype=np.int64),
    )
    disparity, reverse = memoryview(result.disparity), memoryview(result.reverse)
    status, cost = memoryview(result.status), memoryview(result.cost)
    squared = metric == "ssd"
    limit = size * size * 255 * 255 + 1
    # Cada disparidad conserva solo una suma vertical por columna izquierda.
    columns = [[0] * width for _ in range(maximum + 1)]
    for bottom in range(height):
        best_l, best_r = [limit] * width, [limit] * width
        dl, dr = [-1] * width, [-1] * width
        for d, sums in enumerate(columns):
            if cancelled is not None and cancelled():
                raise CancelledError
            for i in range(d, width):
                delta = a[bottom, i] - b[bottom, i - d]
                sums[i] += delta * delta if squared else abs(delta)
                if bottom >= size:
                    old = a[bottom - size, i] - b[bottom - size, i - d]
                    sums[i] -= old * old if squared else abs(old)
            if bottom < size - 1:
                continue
            # Deslizar horizontalmente. El mismo coste compite por ambos centros.
            total = 0
            for i in range(d, d + size - 1):
                total += sums[i]
            for i in range(d + size - 1, width):
                total += sums[i]
                x = i - r
                u = x - d
                if total < best_l[x]:
                    best_l[x], dl[x] = total, d
                elif total == best_l[x]:
                    dl[x] = -1
                if total < best_r[u]:
                    best_r[u], dr[u] = total, d
                elif total == best_r[u]:
                    dr[u] = -1
                total -= sums[i - size + 1]

        if bottom < size - 1:
            continue
        y = bottom - r
        # Los centros extremos de cada búsqueda solo admiten d = 0.
        dr[width - r - 1] = -1
        cost[y, r] = best_l[r]
        reverse[y, r] = dr[r]
        for x in range(r + 1, width - r):
            cost[y, x] = best_l[x]
            reverse[y, x] = dr[x]
            d = dl[x]
            if d == -1:
                status[y, x] = 2
            elif dr[x - d] != d:
                status[y, x] = 3
            else:
                status[y, x] = 0
                disparity[y, x] = d
    return result
