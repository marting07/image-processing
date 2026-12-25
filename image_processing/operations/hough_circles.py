"""Transformada de Hough para circunferencias (x − a)² + (y − b)² = r²."""

from collections.abc import Callable
from concurrent.futures import CancelledError
from math import atan2, ceil, degrees, floor, hypot, pi, sqrt
from typing import NamedTuple

import numpy as np

from .hough_lines import turn


MAX_RADIUS, MAX_RADII = 200, 64
# Sectores de 10° en los que se mide el arco cubierto.
SECTORS = 36


class CenterVotes(NamedTuple):
    """votes[k, b, a] cuenta los bordes a distancia first + k del centro (a, b)."""

    votes: np.ndarray
    first: int


class Peak(NamedTuple):
    """support divide los votos entre la longitud 2πr de la circunferencia."""

    a: int
    b: int
    radius: int
    votes: int
    support: float


class Circle(NamedTuple):
    """Circunferencia ajustada a pixels bordes. arc es la fracción de sectores con bordes."""

    a: float
    b: float
    radius: float
    pixels: int
    arc: float


def ring(radius: int):
    """Desplazamientos enteros cuya distancia redondeada es radius, con su ángulo sin sentido.

    Cada desplazamiento pertenece a un solo radio, así que un borde vota una vez
    por cada centro.
    """
    found = []
    for dy in range(-radius - 1, radius + 2):
        for dx in range(-radius - 1, radius + 2):
            # (r − ½)² ≤ d² < (r + ½)² con enteros.
            if (2 * radius - 1) ** 2 <= 4 * (dx * dx + dy * dy) < (2 * radius + 1) ** 2:
                found.append((dx, dy, degrees(atan2(dy, dx)) % 180))
    return tuple(found)


def vote_centers(points, shape: tuple[int, int], first: int, last: int,
                 spread: float | None = None, *,
                 cancelled: Callable[[], bool] | None = None) -> CenterVotes:
    """Cada borde (x, y, dirección) vota por los centros de la imagen a cada radio.

    spread limita los centros a los dos lados de la dirección del gradiente,
    redondeada al grado. Con None se recorre la circunferencia completa.
    """
    if type(first) is not int or type(last) is not int:
        raise TypeError("Los radios deben ser enteros.")
    if not 2 <= first <= last <= MAX_RADIUS or last - first >= MAX_RADII:
        raise ValueError(f"Los radios deben estar entre 2 y {MAX_RADIUS}, con {MAX_RADII} como máximo.")
    if spread is not None and not 0 < spread <= 90:
        raise ValueError("El margen angular debe estar entre 0° y 90°.")
    height, width = shape
    # Un borde vota como máximo una vez por celda y hay menos de 65 536 a un mismo radio.
    votes = np.zeros((last - first + 1, height, width), dtype=np.uint16)
    target = memoryview(votes)
    rings = [(k, ring(first + k)) for k in range(last - first + 1)]
    chosen = {}
    for i, (x, y, normal) in enumerate(points):
        if i % 64 == 0 and cancelled is not None and cancelled():
            raise CancelledError
        key = None if spread is None else floor(normal + 0.5) % 180
        offsets = chosen.get(key)
        if offsets is None:
            offsets = chosen[key] = tuple(
                (k, dx, dy) for k, cells in rings for dx, dy, angle in cells
                if key is None or turn(angle, key) <= spread)
        for k, dx, dy in offsets:
            a, b = x + dx, y + dy
            if 0 <= a < width and 0 <= b < height:
                target[k, b, a] += 1
    return CenterVotes(votes, first)


def find_centers(accumulator: CenterVotes, minimum: float, separation: float, limit: int = 100, *,
                 cancelled: Callable[[], bool] | None = None) -> tuple[Peak, ...]:
    """Celdas con apoyo suficiente, de mayor a menor, sin circunferencias parecidas.

    Dos se consideran la misma si la distancia entre centros más la diferencia
    de radios no supera separation. En un empate queda el menor radio y después
    la primera fila y columna.
    """
    if not 0 < minimum <= 1:
        raise ValueError("El apoyo mínimo debe estar entre 0 y 1.")
    if separation < 0:
        raise ValueError("La separación no puede ser negativa.")
    candidates = []
    for k in range(accumulator.votes.shape[0]):
        radius = accumulator.first + k
        needed = max(1, ceil(minimum * 2 * pi * radius))
        for b in range(accumulator.votes.shape[1]):
            if b % 64 == 0 and cancelled is not None and cancelled():
                raise CancelledError
            row = accumulator.votes[k, b].tolist()
            if max(row) < needed:
                continue
            for a, value in enumerate(row):
                if value >= needed:
                    candidates.append((-value / (2 * pi * radius), radius, b, a, value))
    candidates.sort()
    found = []
    for i, (support, radius, b, a, value) in enumerate(candidates):
        if i % 256 == 0 and cancelled is not None and cancelled():
            raise CancelledError
        if all(hypot(a - p.a, b - p.b) + abs(radius - p.radius) > separation for p in found):
            found.append(Peak(a, b, radius, value, -support))
            if len(found) == limit:
                break
    return tuple(found)


def supporters(points, a: float, b: float, radius: float, reach: float,
               spread: float | None = None):
    """Bordes a reach o menos de la circunferencia y con el gradiente hacia su centro."""
    found = []
    for x, y, normal in points:
        if abs(hypot(x - a, y - b) - radius) <= reach and (
                spread is None or turn(degrees(atan2(y - b, x - a)) % 180, normal) <= spread):
            found.append((x, y))
    return tuple(found)


def fit_circle(points) -> Circle | None:
    """Mínimos cuadrados algebraicos. None si los puntos están alineados.

    Con u y v medidos desde el centroide, el centro cumple
    [Suu Suv; Suv Svv] (uc, vc) = ½ (Suuu + Suvv, Svvv + Suuv).
    """
    n = len(points)
    if n < 3:
        return None
    mx = my = 0.0
    for x, y in points:
        mx += x
        my += y
    mx, my = mx / n, my / n
    uu = uv = vv = p = q = 0.0
    for x, y in points:
        u, v = x - mx, y - my
        square = u * u + v * v
        uu += u * u
        uv += u * v
        vv += v * v
        p += u * square
        q += v * square
    determinant = uu * vv - uv * uv
    if determinant <= 1e-9 * (uu + vv) ** 2:
        return None
    uc = (p * vv - q * uv) / (2 * determinant)
    vc = (q * uu - p * uv) / (2 * determinant)
    a, b = mx + uc, my + vc
    sectors = {floor(degrees(atan2(y - b, x - a)) % 360 * SECTORS / 360) % SECTORS
               for x, y in points}
    return Circle(a, b, sqrt(uc * uc + vc * vc + (uu + vv) / n), n, len(sectors) / SECTORS)
