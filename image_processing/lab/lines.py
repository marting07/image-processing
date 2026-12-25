"""Práctica 14C. Rectas por votación sobre los lados conocidos de la escena."""

from concurrent.futures import CancelledError
from math import atan2, cos, degrees, hypot, radians, sin, sqrt
from typing import NamedTuple

import numpy as np

from image_processing.lab import edges as edge_lab
from image_processing.lab.corners import ELL, RECTANGLE, turned_corners
from image_processing.operations.hough_lines import (
    Accumulator, Line, Segment, edge_pixels, find_lines, line_segments, peel_lines, turn,
    vote_lines,
)


# Margen de la normal alrededor del gradiente cuando este guía la votación.
SPREAD = 10.0
# Separación angular mínima entre dos rectas próximas.
THETA_WINDOW = 10.0
# Distancia, en píxeles, a la que un borde pertenece a una recta.
REACH = 1.5
# Giro, distancia y solape con los que un segmento explica un lado conocido.
MAX_TURN, MAX_OFFSET, MIN_OVERLAP = 3.0, 2.0, 0.5


class Field(NamedTuple):
    plane: np.ndarray
    mask: np.ndarray
    points: tuple[tuple[int, int, float], ...]
    accumulator: Accumulator
    accumulator_view: np.ndarray
    total: int
    spread: float | None
    sides: tuple[tuple[float, float, float, float], ...] | None


class Match(NamedTuple):
    """found empareja (segmento, lado, giro en grados, distancia en píxeles)."""

    found: tuple[tuple[int, int, float, float], ...]
    extra: tuple[int, ...]
    missing: tuple[int, ...]
    turn: float | None
    offset: float | None


class Detection(NamedTuple):
    """segments contiene pares (índice de recta, segmento)."""

    lines: tuple[Line, ...]
    segments: tuple[tuple[int, Segment], ...]
    match: Match | None


def known_sides():
    """Los catorce lados rectos de la escena de 14A."""
    return tuple((*start, *corners[(i + 1) % len(corners)])
                 for corners in (RECTANGLE, ELL, turned_corners())
                 for i, start in enumerate(corners))


def _agreement(segment, side):
    """Giro y distancia del lado al segmento, o None si no se corresponden."""
    x1, y1, x2, y2 = side
    length = hypot(x2 - x1, y2 - y1)
    ux, uy = (x2 - x1) / length, (y2 - y1) / length
    angle = turn(degrees(atan2(ux, -uy)), segment.theta)
    c, s = cos(radians(segment.theta)), sin(radians(segment.theta))
    offset = (abs(x1 * c + y1 * s - segment.rho) + abs(x2 * c + y2 * s - segment.rho)) / 2
    ends = sorted((x - x1) * ux + (y - y1) * uy
                  for x, y in ((segment.x1, segment.y1), (segment.x2, segment.y2)))
    overlap = (min(length, ends[1]) - max(0.0, ends[0])) / length
    if angle > MAX_TURN or offset > MAX_OFFSET or overlap < MIN_OVERLAP:
        return None
    return angle, offset


def compare(segments, sides) -> Match:
    """Empareja primero los pares más próximos. Cada segmento y lado se usa una vez."""
    pairs = []
    for i, segment in enumerate(segments):
        for j, side in enumerate(sides):
            result = _agreement(segment, side)
            if result is not None:
                pairs.append((result[1], result[0], i, j))
    found, used, solved = [], set(), set()
    for offset, angle, i, j in sorted(pairs):
        if i not in used and j not in solved:
            found.append((i, j, angle, offset))
            used.add(i)
            solved.add(j)
    n = len(found)
    return Match(tuple(found), tuple(i for i in range(len(segments)) if i not in used),
                 tuple(j for j in range(len(sides)) if j not in solved),
                 sum(f[2] for f in found) / n if n else None,
                 sum(f[3] for f in found) / n if n else None)


def prepare(image, channel, scene, noise, sigma, high, ratio, theta_step, rho_step, guided,
            *, cancelled=None) -> Field:
    """Obtiene los bordes de 14B y acumula sus votos."""
    source = edge_lab.prepare(image, channel, scene, noise, "gaussian", sigma, cancelled=cancelled)
    mask = edge_lab.trace(source, high, ratio, cancelled=cancelled).mask
    points = edge_pixels(mask, source.gradient.dx, source.gradient.dy)
    spread = SPREAD if guided else None
    accumulator = vote_lines(points, mask.shape, theta_step, rho_step, spread, cancelled=cancelled)
    votes = accumulator.votes
    peak = int(votes.max())
    view = np.zeros(votes.shape, dtype=np.uint8)
    total = 0
    for r in range(votes.shape[0]):
        if cancelled is not None and cancelled():
            raise CancelledError
        for t in range(votes.shape[1]):
            value = int(votes[r, t])
            total += value
            if value:
                view[r, t] = int(255 * sqrt(value / peak) + 0.5)
    return Field(source.plane, mask, points, accumulator, view, total, spread,
                 known_sides() if source.known else None)


def detect(field, method, minimum, separation, gap, length, *, cancelled=None) -> Detection:
    """Reutiliza el acumulador al cambiar los votos, los duplicados o los segmentos."""
    if method == "window":
        lines = find_lines(field.accumulator, minimum, separation, THETA_WINDOW, cancelled=cancelled)
        groups = []
        for line in lines:
            if cancelled is not None and cancelled():
                raise CancelledError
            found = line_segments(field.points, line, REACH, gap, length, field.spread)
            groups.append((line, tuple(segment for segment, _ in found)))
    elif method == "peel":
        groups = peel_lines(field.accumulator, field.points, minimum, REACH, gap, length,
                            field.spread, cancelled=cancelled)
    else:
        raise ValueError("Criterio de duplicados desconocido.")
    lines = tuple(line for line, _ in groups)
    segments = tuple((i, segment) for i, (_, found) in enumerate(groups) for segment in found)
    match = None if field.sides is None else compare([segment for _, segment in segments], field.sides)
    return Detection(lines, segments, match)
