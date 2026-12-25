"""Transformada de Hough para rectas ρ = x cos θ + y sin θ, con θ en [0°, 180°)."""

from collections.abc import Callable
from concurrent.futures import CancelledError
from math import atan2, ceil, cos, degrees, floor, hypot, radians, sin
from typing import NamedTuple

import numpy as np

from image_processing.core.image import validate_image

from .structure_tensor import direction


class Accumulator(NamedTuple):
    """votes[r, t] corresponde a ρ = (r − center) · rho_step y θ = t · theta_step."""

    votes: np.ndarray
    center: int
    rho_step: float
    theta_step: float


class Line(NamedTuple):
    rho: float
    theta: float
    votes: int


class Segment(NamedTuple):
    """Recta ajustada a sus bordes y extremos sobre ella. pixels cuenta esos bordes."""

    rho: float
    theta: float
    x1: float
    y1: float
    x2: float
    y2: float
    pixels: int

    @property
    def length(self):
        return hypot(self.x2 - self.x1, self.y2 - self.y1)


def turn(first: float, second: float) -> float:
    """Menor ángulo entre dos direcciones sin sentido, de 0° a 90°."""
    difference = abs(first - second) % 180
    return min(difference, 180 - difference)


def edge_pixels(mask: np.ndarray, dx: np.ndarray, dy: np.ndarray):
    """Coordenadas de los bordes y dirección de su gradiente en grados."""
    validate_image(mask)
    if mask.ndim != 2:
        raise ValueError("Se requiere una máscara de bordes de un canal.")
    height, width = mask.shape
    return tuple((x, y, degrees(atan2(float(dy[y, x]), float(dx[y, x]))) % 180)
                 for y in range(height) for x in range(width) if mask[y, x])


def vote_lines(points, shape: tuple[int, int], theta_step: float = 1.0, rho_step: float = 1.0,
               spread: float | None = None, *,
               cancelled: Callable[[], bool] | None = None) -> Accumulator:
    """Cada borde (x, y, dirección) suma un voto en cada ángulo admitido.

    spread limita los ángulos a los próximos a la normal medida por el gradiente.
    Con None se recorren todos.
    """
    for value in (theta_step, rho_step):
        if type(value) not in (int, float):
            raise TypeError("Los pasos del acumulador deben ser reales.")
    count = round(180 / theta_step) if theta_step > 0 else 0
    if not 0.5 <= theta_step <= 45 or abs(count * theta_step - 180) > 1e-9:
        raise ValueError("El paso angular debe dividir 180° y estar entre 0,5° y 45°.")
    if not 0.5 <= rho_step <= 10:
        raise ValueError("El paso de distancia debe estar entre 0,5 y 10 píxeles.")
    if spread is not None and not 0 < spread <= 90:
        raise ValueError("El margen angular debe estar entre 0° y 90°.")
    height, width = shape
    center = ceil(hypot(width - 1, height - 1) / rho_step)
    votes = np.zeros((2 * center + 1, count), dtype=np.int32)
    accumulator = Accumulator(votes, center, rho_step, theta_step)
    _add_votes(accumulator, points, spread, 1, cancelled)
    return accumulator


def _add_votes(accumulator, points, spread, amount, cancelled=None):
    """Suma o retira los votos de los bordes con el mismo recorrido."""
    target, center = memoryview(accumulator.votes), accumulator.center
    theta_step, rho_step = accumulator.theta_step, accumulator.rho_step
    table = []
    for t in range(accumulator.votes.shape[1]):
        angle = radians(t * theta_step)
        table.append((t, cos(angle) / rho_step, sin(angle) / rho_step))
    for i, (x, y, normal) in enumerate(points):
        if i % 256 == 0 and cancelled is not None and cancelled():
            raise CancelledError
        for t, c, s in table:
            if spread is None or turn(t * theta_step, normal) <= spread:
                target[floor(x * c + y * s + 0.5) + center, t] += amount


def find_lines(accumulator: Accumulator, minimum: int, rho_window: float, theta_window: float,
               limit: int = 100, *, cancelled: Callable[[], bool] | None = None) -> tuple[Line, ...]:
    """Máximos locales con al menos minimum votos, de más a menos votada.

    El ángulo es cíclico. Al pasar de 180° a 0° la distancia cambia de signo.
    En un empate queda la primera celda por ángulo y distancia.
    """
    if type(minimum) is not int or minimum < 1:
        raise ValueError("El mínimo de votos debe ser un entero positivo.")
    if not (rho_window >= 0 and 0 <= theta_window < 90):
        raise ValueError("Las ventanas de separación no son válidas.")
    votes, center = memoryview(accumulator.votes), accumulator.center
    rows, columns = votes.shape
    dr = floor(rho_window / accumulator.rho_step)
    dt = floor(theta_window / accumulator.theta_step)

    def is_maximum(r, t, value):
        for j in range(t - dt, t + dt + 1):
            column, middle = (j, r) if 0 <= j < columns else (j % columns, 2 * center - r)
            for i in range(max(0, middle - dr), min(rows, middle + dr + 1)):
                other = votes[i, column]
                if other > value or (other == value and (column, i) < (t, r)):
                    return False
        return True

    lines = []
    for t in range(columns):
        if cancelled is not None and cancelled():
            raise CancelledError
        for r in range(rows):
            value = votes[r, t]
            if value >= minimum and is_maximum(r, t, value):
                lines.append(Line((r - center) * accumulator.rho_step,
                                  t * accumulator.theta_step, value))
    lines.sort(key=lambda line: (-line.votes, line.theta, line.rho))
    return tuple(lines[:limit])


def _near(points, line, reach, spread):
    """Posición a lo largo de la recta e índice de cada borde próximo, en orden."""
    c, s = cos(radians(line.theta)), sin(radians(line.theta))
    return sorted((y * c - x * s, i) for i, (x, y, normal) in enumerate(points)
                  if abs(x * c + y * s - line.rho) <= reach
                  and (spread is None or turn(normal, line.theta) <= spread))


def fit_segment(points) -> Segment:
    """Mínimos cuadrados ortogonales sobre al menos dos bordes distintos.

    La celda votada tiene un ancho finito y en un lado corto admite varios
    ángulos. La recta pasa por el centroide en la dirección de mayor dispersión.
    """
    n = len(points)
    cx = cy = 0.0
    for x, y, _ in points:
        cx += x
        cy += y
    cx, cy = cx / n, cy / n
    xx = xy = yy = 0.0
    for x, y, _ in points:
        xx += (x - cx) * (x - cx)
        xy += (x - cx) * (y - cy)
        yy += (y - cy) * (y - cy)
    along = direction(xx, xy, yy)
    if along is None:
        raise ValueError("Los bordes no definen una dirección.")
    theta = (along + 90) % 180
    c, s = cos(radians(theta)), sin(radians(theta))
    rho = cx * c + cy * s
    first = last = points[0][1] * c - points[0][0] * s
    for x, y, _ in points:
        value = y * c - x * s
        first, last = min(first, value), max(last, value)
    x, y = rho * c, rho * s
    return Segment(rho, theta, x - first * s, y + first * c, x - last * s, y + last * c, n)


def line_segments(points, line: Line, reach: float, gap: float, minimum: float,
                  spread: float | None = None) -> tuple[tuple[Segment, tuple[int, ...]], ...]:
    """Proyecta los bordes próximos sobre la recta y corta donde falta más de gap.

    minimum es la longitud exigida. Debe ser al menos cuatro veces reach para
    que la dirección quede definida. Cada segmento va con los índices de los
    bordes que lo forman. gap debe superar √2, la distancia entre dos vecinos en
    diagonal.
    """
    if not (reach > 0 and gap >= 1.5 and minimum >= 4 * reach):
        raise ValueError("Se requiere un hueco de al menos 1,5 y una longitud de cuatro veces el alcance.")
    along = _near(points, line, reach, spread)
    groups = []
    for value, i in along:
        if groups and value - groups[-1][-1][0] <= gap:
            groups[-1].append((value, i))
        else:
            groups.append([(value, i)])
    segments = []
    for group in groups:
        if group[-1][0] - group[0][0] >= minimum:
            members = tuple(i for _, i in group)
            segments.append((fit_segment([points[i] for i in members]), members))
    return tuple(segments)


def peel_lines(accumulator: Accumulator, points, minimum: int, reach: float, gap: float,
               length: float, spread: float | None = None, limit: int = 100, *,
               cancelled: Callable[[], bool] | None = None):
    """Toma la celda más votada, retira los votos de sus segmentos y repite.

    Devuelve parejas de recta y segmentos. votes cuenta los votos que quedaban al
    elegirla. Una celda sin segmentos se descarta junto con sus bordes próximos.
    """
    if type(minimum) is not int or minimum < 1:
        raise ValueError("El mínimo de votos debe ser un entero positivo.")
    work = accumulator._replace(votes=accumulator.votes.copy())
    votes, pending, found = memoryview(work.votes), list(points), []
    rows, columns = votes.shape
    while pending and len(found) < limit:
        if cancelled is not None and cancelled():
            raise CancelledError
        best, place = 0, None
        for t in range(columns):
            for r in range(rows):
                if votes[r, t] > best:
                    best, place = votes[r, t], (r, t)
        if best < minimum:
            break
        r, t = place
        line = Line((r - work.center) * work.rho_step, t * work.theta_step, best)
        segments = line_segments(pending, line, reach, gap, length, spread)
        if segments:
            used = {i for _, members in segments for i in members}
            found.append((line, tuple(segment for segment, _ in segments)))
        else:
            # Incluye todos los votantes de la celda y garantiza que el bucle avance.
            used = {i for _, i in _near(pending, line, max(reach, work.rho_step), spread)}
        _add_votes(work, [pending[i] for i in used], spread, -1)
        pending = [point for i, point in enumerate(pending) if i not in used]
    return tuple(found)
