"""Medidas de una figura binaria a partir de sus píxeles."""

from collections.abc import Callable, Sequence
from concurrent.futures import CancelledError
from math import gcd, pi, sqrt
from typing import NamedTuple

import numpy as np

from .components import Region


class Shape(NamedTuple):
    """area, proportion y extent usan la caja. Las otras cuatro no dependen del giro.

    fill compara la figura con la elipse que tiene sus mismos momentos y vale 1 en una elipse.
    elongation es el cociente entre los ejes menor y mayor de esa elipse. solidity divide los
    píxeles de la figura entre los que caben en su envolvente convexa. rectangle divide el área
    de la envolvente entre la del menor rectángulo que la contiene.
    """

    area: float
    proportion: float
    extent: float
    fill: float
    elongation: float
    solidity: float
    rectangle: float


def convex_hull(points: Sequence[tuple[int, int]]) -> list[tuple[int, int]]:
    """Cadena monótona de Andrew. Omite los puntos alineados."""
    ordered = sorted(set(points))
    if len(ordered) < 3:
        return ordered

    def half(sequence):
        chain = []
        for x, y in sequence:
            while len(chain) > 1:
                (ax, ay), (bx, by) = chain[-2:]
                if (bx - ax) * (y - ay) - (by - ay) * (x - ax) > 0:
                    break
                chain.pop()
            chain.append((x, y))
        return chain[:-1]

    return half(ordered) + half(reversed(ordered))


def rectangle_share(hull: Sequence[tuple[int, int]]) -> float:
    """Área del polígono convexo entre la del menor rectángulo que lo contiene.

    Un lado del menor rectángulo descansa sobre un lado del polígono, así que basta probarlos.
    Un segmento o un punto vale 1.
    """
    if len(hull) < 3:
        return 1.0
    double, best = 0, None
    for (ax, ay), (bx, by) in zip(hull, (*hull[1:], *hull[:1])):
        double += ax * by - bx * ay
        dx, dy = bx - ax, by - ay
        along = [dx * x + dy * y for x, y in hull]
        across = [dx * y - dy * x for x, y in hull]
        # Cada extensión sale multiplicada por la longitud del lado.
        area = (max(along) - min(along)) * (max(across) - min(across)) / (dx * dx + dy * dy)
        best = area if best is None else min(best, area)
    return abs(double) / 2 / best


def lattice_points(hull: Sequence[tuple[int, int]]) -> int:
    """Puntos enteros dentro y sobre un polígono de vértices enteros.

    El teorema de Pick da A = I + B/2 − 1, así que I + B = A + B/2 + 1.
    """
    double = border = 0
    for (ax, ay), (bx, by) in zip(hull, (*hull[1:], *hull[:1])):
        double += ax * by - bx * ay
        border += gcd(bx - ax, by - ay)
    return (abs(double) + border) // 2 + 1


def measure(labels: np.ndarray, region: Region, *,
            cancelled: Callable[[], bool] | None = None) -> Shape:
    """Mide la región de un plano de etiquetas. Cada píxel es un cuadrado de lado 1."""
    marks = memoryview(labels)
    xx = yy = xy = 0.0
    ends = []
    for y in range(region.top, region.bottom + 1):
        if cancelled is not None and cancelled():
            raise CancelledError
        first = last = None
        dy = y - region.y
        for x in range(region.left, region.right + 1):
            if marks[y, x] != region.label:
                continue
            first, last = x if first is None else first, x
            dx = x - region.x
            xx += dx * dx
            yy += dy * dy
            xy += dx * dy
        if first is not None:
            ends.extend(((first, y), (last, y)))
    area = region.area
    # Un cuadrado de lado 1 tiene un segundo momento de 1/12 respecto a su centro.
    xx, yy = xx + area / 12, yy + area / 12
    hull = convex_hull(ends)
    middle, gap = (xx + yy) / 2, sqrt(((xx - yy) / 2) ** 2 + xy * xy)
    width, height = region.right - region.left + 1, region.bottom - region.top + 1
    return Shape(area, min(width, height) / max(width, height), area / (width * height),
                 area * area / (4 * pi * sqrt(xx * yy - xy * xy)),
                 sqrt((middle - gap) / (middle + gap)),
                 area / lattice_points(hull), rectangle_share(hull))
