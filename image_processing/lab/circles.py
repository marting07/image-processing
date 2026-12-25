"""Práctica 14D. Centros y radios por votación sobre circunferencias conocidas."""

from concurrent.futures import CancelledError
from math import hypot, sqrt
from typing import NamedTuple

import numpy as np

from image_processing.lab import edges as edge_lab
from image_processing.lab.lines import SPREAD
from image_processing.lab.segmentation import BACKGROUND, OBJECT, SIDE, with_noise
from image_processing.operations.hough_circles import (
    CenterVotes, Circle, Peak, find_centers, fit_circle, supporters, vote_centers,
)
from image_processing.operations.hough_lines import edge_pixels


# Distancia, en píxeles, a la que un borde pertenece a una circunferencia.
REACH = 1.5
# Error de centro y de radio con el que se acepta una circunferencia conocida.
MAX_ERROR = 2.0
DISCS = ((52.0, 56.0, 30.0), (66.0, 182.0, 34.0), (106.0, 196.0, 22.0), (212.5, 132.5, 12.0),
         (196.0, 246.0, 26.0))
RING = (170.0, 62.0, 38.0, 20.0)
# Cuadrado con lados entre píxeles, sin ninguna circunferencia que encontrar.
SQUARE = (127.5, 127.5, 167.5, 167.5)


class Field(NamedTuple):
    plane: np.ndarray
    mask: np.ndarray
    points: tuple[tuple[int, int, float], ...]
    accumulator: CenterVotes
    total: int
    spread: float | None
    expected: tuple[tuple[float, float, float], ...] | None


class Match(NamedTuple):
    """found empareja (detección, conocida, error del centro, error del radio)."""

    found: tuple[tuple[int, int, float, float], ...]
    extra: tuple[int, ...]
    missing: tuple[int, ...]
    center: float | None
    radius: float | None


class Detection(NamedTuple):
    """circles contiene parejas de celda votada y circunferencia ajustada."""

    circles: tuple[tuple[Peak, Circle], ...]
    match: Match | None


def known_circles():
    """Cinco discos y los dos contornos de un anillo."""
    a, b, outer, inner = RING
    return (*DISCS, (a, b, outer), (a, b, inner))


def scene(noise, *, cancelled=None):
    """Discos, uno cortado por el marco y dos solapados, un anillo y un cuadrado."""
    clean = np.empty((SIDE, SIDE), dtype=np.uint8)
    left, top, right, bottom = SQUARE
    a, b, outer, inner = RING
    for y in range(SIDE):
        if cancelled is not None and cancelled():
            raise CancelledError
        for x in range(SIDE):
            distance = hypot(x - a, y - b)
            inside = min(outer - distance, distance - inner)
            for u, v, radius in DISCS:
                inside = max(inside, radius - hypot(x - u, y - v))
            cover = 1.0 if left < x < right and top < y < bottom else min(1.0, max(0.0, inside + 0.5))
            clean[y, x] = int(BACKGROUND + (OBJECT - BACKGROUND) * cover + 0.5)
    return with_noise(clean, noise, cancelled=cancelled)


def compare(circles, expected) -> Match:
    """Empareja primero los pares más próximos. Cada circunferencia se usa una vez."""
    pairs = []
    for i, circle in enumerate(circles):
        for j, (a, b, radius) in enumerate(expected):
            center, size = hypot(circle.a - a, circle.b - b), abs(circle.radius - radius)
            if center <= MAX_ERROR and size <= MAX_ERROR:
                pairs.append((center + size, i, j, center, size))
    found, used, solved = [], set(), set()
    for _, i, j, center, size in sorted(pairs):
        if i not in used and j not in solved:
            found.append((i, j, center, size))
            used.add(i)
            solved.add(j)
    n = len(found)
    return Match(tuple(found), tuple(i for i in range(len(circles)) if i not in used),
                 tuple(j for j in range(len(expected)) if j not in solved),
                 sum(f[2] for f in found) / n if n else None,
                 sum(f[3] for f in found) / n if n else None)


def prepare(image, channel, source, noise, sigma, high, ratio, first, last, guided,
            *, cancelled=None) -> Field:
    """Obtiene los bordes de 14B y acumula sus votos por centro y radio."""
    known = source == "figures"
    if known:
        image, channel, source = scene(noise, cancelled=cancelled), "gray", "image"
    edges = edge_lab.prepare(image, channel, source, 0, "gaussian", sigma, cancelled=cancelled)
    mask = edge_lab.trace(edges, high, ratio, cancelled=cancelled).mask
    points = edge_pixels(mask, edges.gradient.dx, edges.gradient.dy)
    spread = SPREAD if guided else None
    accumulator = vote_centers(points, mask.shape, first, last, spread, cancelled=cancelled)
    total = 0
    for plane in accumulator.votes:
        for row in plane:
            total += sum(row.tolist())
    return Field(edges.plane, mask, points, accumulator, total, spread,
                 known_circles() if known else None)


def detect(field, minimum, arc, separation, *, cancelled=None) -> Detection:
    """Reutiliza el acumulador al cambiar el apoyo, el arco o la separación."""
    circles = []
    for peak in find_centers(field.accumulator, minimum, separation, cancelled=cancelled):
        if cancelled is not None and cancelled():
            raise CancelledError
        members = supporters(field.points, peak.a, peak.b, peak.radius, REACH, field.spread)
        circle = fit_circle(members)
        if circle is not None and circle.arc >= arc:
            circles.append((peak, circle))
    match = None if field.expected is None else compare([c for _, c in circles], field.expected)
    return Detection(tuple(circles), match)


def slice_view(accumulator, radius):
    """Raíz de los votos de un radio, escalada por su máximo para ver los valores bajos."""
    votes = accumulator.votes[radius - accumulator.first]
    peak = int(votes.max())
    view = np.zeros(votes.shape, dtype=np.uint8)
    if peak:
        for b in range(votes.shape[0]):
            view[b] = [int(255 * sqrt(value / peak) + 0.5) if value else 0
                       for value in votes[b].tolist()]
    return view
