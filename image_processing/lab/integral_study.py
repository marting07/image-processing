"""Imagen integral, vistas de caja e inspección de la práctica 7E."""

from concurrent.futures import CancelledError
from typing import NamedTuple

import numpy as np

from image_processing.operations.color import to_grayscale
from image_processing.operations.integral import (
    box_sums, clipped_box, direct_sum, integral_image, rectangle_terms,
)


class Study(NamedTuple):
    """Solo la media conserva la escala de intensidad de la entrada."""

    plane: np.ndarray
    table: np.ndarray
    sums: np.ndarray
    prefix_view: np.ndarray
    sum_view: np.ndarray
    mean_view: np.ndarray
    peak: int


class Region(NamedTuple):
    """Cuatro prefijos en orden A, B, C, D y dos cálculos de la suma."""

    terms: tuple[int, int, int, int]
    total: int
    direct: int
    area: int
    mean: float


def _rows(height, cancelled):
    for y in range(height):
        if cancelled is not None and cancelled():
            raise CancelledError
        yield y


def _scale(value: int, peak: int) -> int:
    return (255 * value + peak // 2) // peak if peak else 0


def study(image, scene, rx, ry, *, cancelled=None) -> Study:
    """Escala cada vista de sumas con su máximo y omite el margen de ceros."""
    if scene == "image":
        plane = to_grayscale(image, cancelled=cancelled)
    elif scene == "example":
        plane = np.ones((5, 7), dtype=np.uint8)
    else:
        raise ValueError("Escena desconocida.")

    table = integral_image(plane, cancelled=cancelled)
    sums = box_sums(table, rx, ry, cancelled=cancelled)
    height, width = plane.shape
    prefixes = memoryview(table)
    boxes = memoryview(sums)
    prefix_peak = prefixes[height, width]  # Las intensidades son no negativas.
    peak = 0
    for y in _rows(height, cancelled):
        for x in range(width):
            peak = max(peak, boxes[y, x])

    # El ancho válido solo depende de la columna y el alto solo de la fila.
    widths = []
    for x in range(width):
        left, _, right, _ = clipped_box(width, height, x, 0, rx, ry)
        widths.append(right - left + 1)

    prefix_view = np.empty(plane.shape, dtype=np.uint8)
    sum_view = np.empty(plane.shape, dtype=np.uint8)
    mean_view = np.empty(plane.shape, dtype=np.uint8)
    for y in _rows(height, cancelled):
        _, top, _, bottom = clipped_box(width, height, 0, y, rx, ry)
        for x, span in enumerate(widths):
            area = span * (bottom - top + 1)
            prefix = prefixes[y + 1, x + 1]
            total = boxes[y, x]
            prefix_view[y, x] = _scale(prefix, prefix_peak)
            sum_view[y, x] = _scale(total, peak)
            mean_view[y, x] = (total + area // 2) // area
    return Study(plane, table, sums, prefix_view, sum_view, mean_view, peak)


def inspect_region(study: Study, x0, y0, x1, y1) -> Region:
    """Contrasta el rectángulo inclusivo con un recorrido de la entrada gris."""
    terms = rectangle_terms(study.table, x0, y0, x1, y1)
    a, b, c, d = terms
    total = a - b - c + d
    direct = direct_sum(study.plane, x0, y0, x1, y1)
    area = (x1 - x0 + 1) * (y1 - y0 + 1)
    return Region(terms, total, direct, area, total / area)
