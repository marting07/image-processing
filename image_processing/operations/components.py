"""Regiones conectadas de una máscara binaria con dos recorridos."""

from collections.abc import Callable
from concurrent.futures import CancelledError
from typing import NamedTuple

import numpy as np

from image_processing.core.image import validate_image


class Region(NamedTuple):
    """Área en píxeles, caja con límites inclusivos y centroide en (x, y)."""

    label: int
    area: int
    left: int
    top: int
    right: int
    bottom: int
    x: float
    y: float


class Components(NamedTuple):
    """Etiquetas int32 con fondo 0 y regiones numeradas desde 1 por filas."""

    labels: np.ndarray
    regions: tuple[Region, ...]


def _root(parents, label):
    while parents[label] != label:
        # Acercar cada nodo a su raíz acorta las consultas siguientes.
        parents[label] = parents[parents[label]]
        label = parents[label]
    return label


def _strips(shape, cancelled):
    height, width = shape
    for y in range(height):
        for start in range(0, width, 512):
            if cancelled is not None and cancelled():
                raise CancelledError
            yield y, range(start, min(start + 512, width))


def connected_components(
    mask: np.ndarray,
    connectivity: int,
    *,
    cancelled: Callable[[], bool] | None = None,
) -> Components:
    """Agrupa los blancos vecinos de un plano que solo contiene 0 y 255.

    El primer recorrido asigna etiquetas provisionales y anota equivalencias.
    El segundo las sustituye por números consecutivos y acumula las medidas.
    """
    validate_image(mask)
    if mask.ndim != 2:
        raise ValueError("La máscara binaria debe ser un plano.")
    if type(connectivity) is not int:
        raise TypeError("La conectividad debe ser un entero.")
    if connectivity not in (4, 8):
        raise ValueError("La conectividad debe ser 4 u 8.")

    # Vecinos ya visitados al recorrer por filas.
    visited = ((-1, 0), (0, -1)) if connectivity == 4 else ((-1, 0), (-1, -1), (0, -1), (1, -1))
    width = mask.shape[1]
    source = memoryview(mask)
    labels = np.zeros(mask.shape, dtype=np.int32)
    marks = memoryview(labels)
    parents = [0]
    for y, columns in _strips(mask.shape, cancelled):
        for x in columns:
            value = source[y, x]
            if value == 0:
                continue
            if value != 255:
                raise ValueError("La máscara solo admite niveles 0 y 255.")
            current = 0
            for dx, dy in visited:
                i, j = x + dx, y + dy
                if j < 0 or not 0 <= i < width or marks[j, i] == 0:
                    continue
                other = _root(parents, marks[j, i])
                if current == 0:
                    current = other
                elif other != current:
                    # La raíz menor pertenece al píxel más antiguo.
                    current, other = min(current, other), max(current, other)
                    parents[other] = current
            if current == 0:
                current = len(parents)
                parents.append(current)
            marks[y, x] = current

    numbers = {}
    sums = []
    for y, columns in _strips(mask.shape, cancelled):
        for x in columns:
            if marks[y, x] == 0:
                continue
            root = _root(parents, marks[y, x])
            number = numbers.get(root)
            if number is None:
                number = numbers[root] = len(numbers) + 1
                sums.append([0, x, y, x, y, 0, 0])
            marks[y, x] = number
            item = sums[number - 1]
            item[0] += 1
            item[1] = min(item[1], x)
            item[3] = max(item[3], x)
            item[4] = y
            item[5] += x
            item[6] += y
    regions = tuple(
        Region(i, area, left, top, right, bottom, sx / area, sy / area)
        for i, (area, left, top, right, bottom, sx, sy) in enumerate(sums, 1)
    )
    return Components(labels, regions)


def keep_large(
    components: Components,
    minimum: int,
    *,
    cancelled: Callable[[], bool] | None = None,
) -> Components:
    """Descarta las regiones con área menor que el mínimo y renumera el resto."""
    if type(minimum) is not int:
        raise TypeError("El área mínima debe ser un entero.")
    if minimum < 1:
        raise ValueError("El área mínima debe ser al menos 1.")
    numbers = [0]
    regions = []
    for region in components.regions:
        if region.area >= minimum:
            regions.append(region._replace(label=len(regions) + 1))
            numbers.append(len(regions))
        else:
            numbers.append(0)
    labels = components.labels.copy()
    marks = memoryview(labels)
    for y, columns in _strips(labels.shape, cancelled):
        for x in columns:
            marks[y, x] = numbers[marks[y, x]]
    return Components(labels, tuple(regions))
