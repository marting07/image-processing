"""Crecimiento de regiones por anchura desde semillas elegidas."""

from collections import deque
from collections.abc import Callable, Sequence
from concurrent.futures import CancelledError
from typing import NamedTuple

import numpy as np

from image_processing.core.image import validate_image


CRITERIA = ("seed", "mean", "neighbor")


class GrownRegion(NamedTuple):
    """Semilla y centroide en (x, y). La caja incluye ambos extremos."""

    label: int
    seed: tuple[int, int]
    area: int
    left: int
    top: int
    right: int
    bottom: int
    x: float
    y: float
    mean: float


class Growth(NamedTuple):
    """Etiquetas int32 con 0 sin asignar y pasos desde la semilla, −1 sin asignar."""

    labels: np.ndarray
    steps: np.ndarray
    regions: tuple[GrownRegion, ...]


def _validate(plane, seeds, criterion, tolerance, connectivity):
    validate_image(plane)
    if plane.ndim != 2:
        raise ValueError("Se requiere un solo plano.")
    if criterion not in CRITERIA:
        raise ValueError("Criterio de semejanza desconocido.")
    if type(tolerance) is not int or type(connectivity) is not int:
        raise TypeError("La tolerancia y la conectividad deben ser enteros.")
    if not 0 <= tolerance <= 255:
        raise ValueError("La tolerancia debe estar entre 0 y 255.")
    if connectivity not in (4, 8):
        raise ValueError("La conectividad debe ser 4 u 8.")
    height, width = plane.shape
    for x, y in seeds:
        if type(x) is not int or type(y) is not int:
            raise TypeError("Las coordenadas de la semilla deben ser enteras.")
        if not (0 <= x < width and 0 <= y < height):
            raise ValueError("La semilla debe estar dentro de la imagen.")
    if len(set(seeds)) != len(seeds):
        raise ValueError("Las semillas no se pueden repetir.")


def grow_regions(
    plane: np.ndarray,
    seeds: Sequence[tuple[int, int]],
    criterion: str,
    tolerance: int,
    connectivity: int,
    *,
    cancelled: Callable[[], bool] | None = None,
) -> Growth:
    """Añade vecinos cuya diferencia con la referencia no supera la tolerancia.

    La referencia es el nivel de la semilla, la media vigente de la región o
    el píxel desde el que se avanza. Todas las semillas crecen por turnos en
    una sola cola y cada píxel pertenece a la primera región que lo admite.
    """
    _validate(plane, seeds, criterion, tolerance, connectivity)
    height, width = plane.shape
    source = memoryview(plane)
    labels = np.zeros(plane.shape, dtype=np.int32)
    steps = np.full(plane.shape, -1, dtype=np.int32)
    marks, distance = memoryview(labels), memoryview(steps)
    offsets = [(dx, dy) for dy in (-1, 0, 1) for dx in (-1, 0, 1)
               if (dx or dy) and (connectivity == 8 or dx == 0 or dy == 0)]
    pending = deque()
    # Área, límites, sumas de x e y y suma de intensidad de cada región.
    sums = []
    for label, (x, y) in enumerate(seeds, 1):
        marks[y, x] = label
        distance[y, x] = 0
        pending.append((x, y))
        sums.append([1, x, y, x, y, x, y, source[y, x]])

    visited = 0
    while pending:
        if visited % 512 == 0 and cancelled is not None and cancelled():
            raise CancelledError
        visited += 1
        x, y = pending.popleft()
        label = marks[y, x]
        item = sums[label - 1]
        if criterion == "neighbor":
            reference = source[y, x]
        elif criterion == "seed":
            i, j = seeds[label - 1]
            reference = source[j, i]
        for dx, dy in offsets:
            i, j = x + dx, y + dy
            if not (0 <= i < width and 0 <= j < height) or marks[j, i]:
                continue
            value = source[j, i]
            if criterion == "mean":
                # |v − S/n| ≤ τ con enteros. La media cambia con cada admisión.
                similar = abs(value * item[0] - item[7]) <= tolerance * item[0]
            else:
                similar = abs(value - reference) <= tolerance
            if not similar:
                continue
            marks[j, i] = label
            distance[j, i] = distance[y, x] + 1
            pending.append((i, j))
            item[0] += 1
            item[1] = min(item[1], i)
            item[2] = min(item[2], j)
            item[3] = max(item[3], i)
            item[4] = max(item[4], j)
            item[5] += i
            item[6] += j
            item[7] += value
    regions = tuple(
        GrownRegion(label, seed, n, left, top, right, bottom, sx / n, sy / n, total / n)
        for label, (seed, (n, left, top, right, bottom, sx, sy, total))
        in enumerate(zip(seeds, sums, strict=True), 1)
    )
    return Growth(labels, steps, regions)
