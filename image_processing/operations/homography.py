"""Homografía de origen a destino por transformación lineal directa (DLT)."""

from collections.abc import Iterable
from dataclasses import dataclass
import math

from image_processing.operations.matrix import (
    Matrix, finite_real, inverse, matrix, multiply, project,
)
from image_processing.operations.nullspace import smallest_right_vector

Point = tuple[float, float]
_TOL = 1e-10


@dataclass(frozen=True)
class Fit:
    matrix: Matrix
    singular_values: tuple[float, ...]
    rmse: float


def _points(points: Iterable[Point]) -> list[Point]:
    try:
        return [(finite_real(x), finite_real(y)) for x, y in points]
    except (ValueError, TypeError) as exc:
        raise ValueError("Cada punto requiere dos coordenadas reales finitas.") from exc


def reprojection_rmse(h: Matrix, source: Iterable[Point], target: Iterable[Point]) -> float:
    """Raíz del error cuadrático medio por punto, en unidades de destino."""
    h = matrix(h)
    src, dst = _points(source), _points(target)
    if not src or len(src) != len(dst):
        raise ValueError("Se requieren listas de igual longitud con al menos un par.")
    norm = 0.0
    for (x, y), (u, v) in zip(src, dst):
        predicted = project(h, x, y)
        if predicted is None:
            raise ValueError("Un punto se proyecta en el horizonte.")
        norm = math.hypot(norm, predicted[0] - u, predicted[1] - v)
    return finite_real(norm / math.sqrt(len(src)))


def _normalize(points: list[Point]) -> tuple[list[Point], Matrix]:
    if len(set(points)) != len(points):
        raise ValueError("Hay puntos repetidos en las correspondencias.")
    n = len(points)
    cx = math.fsum(x / n for x, _ in points)
    cy = math.fsum(y / n for _, y in points)
    centered = [(x - cx, y - cy) for x, y in points]
    distance = math.fsum(math.hypot(x, y) / n for x, y in centered)
    if not distance or not math.isfinite(distance):
        raise ValueError("La dispersión de los puntos excede la precisión disponible.")
    s = math.sqrt(2) / distance
    transform = matrix(((s, 0, -s * cx), (0, s, -s * cy), (0, 0, 1)))
    return [(s * x, s * y) for x, y in centered], transform


def _largest(h: Matrix) -> float:
    return max(abs(value) for row in h for value in row)


def estimate_homography(source: Iterable[Point], target: Iterable[Point]) -> Fit:
    """Ajusta cuatro o más pares (x, y) y devuelve el espectro del DLT normalizado."""
    src, dst = _points(source), _points(target)
    if len(src) < 4 or len(src) != len(dst):
        raise ValueError("Se requieren al menos cuatro pares y listas de igual longitud.")
    try:
        left, origin = _normalize(src)
        right, destination = _normalize(dst)
    except OverflowError as exc:
        raise ValueError("Las coordenadas exceden la precisión disponible.") from exc

    rows = []
    for (x, y), (u, v) in zip(left, right):
        rows.append((0, 0, 0, -x, -y, -1, v * x, v * y, v))
        rows.append((x, y, 1, 0, 0, 0, -u * x, -u * y, -u))
    vector, values = smallest_right_vector(rows)
    if values[-2] - values[-1] <= _TOL * values[0]:
        raise ValueError("Puntos degenerados o sin una solución proyectiva única.")
    normalized = matrix((vector[:3], vector[3:6], vector[6:]))
    if _largest(normalized) * _largest(inverse(normalized)) >= 1 / _TOL:
        raise ValueError("La homografía normalizada es numéricamente inestable.")

    h = multiply(inverse(destination), multiply(normalized, origin))
    # También son válidas homografías con h₃₃ = 0.
    scale = h[2][2] if abs(h[2][2]) > 1e-12 * _largest(h) else _largest(h)
    if not scale:
        raise ValueError("La homografía perdió precisión al desnormalizar.")
    h = matrix((value / scale for value in row) for row in h)
    inverse(h)
    return Fit(h, values, reprojection_rmse(h, src, dst))
