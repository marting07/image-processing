"""Estimación de la cámara desde correspondencias 3D–2D mediante DLT normalizado."""

from collections.abc import Iterable
from dataclasses import dataclass
import math

from image_processing.operations.camera import Camera, camera_matrix, project
from image_processing.operations.matrix import finite_real
from image_processing.operations.nullspace import smallest_right_vector

_TOL = 1e-10
_PLANE_TOL = 1e-6


@dataclass(frozen=True)
class CameraFit:
    """Cámara estimada y diagnóstico del ajuste.

    ``camera`` tiene ‖m₃‖ = 1 y det M > 0 si M es regular, de modo que la
    tercera componente de su proyección es la profundidad. ``behind`` cuenta
    los puntos de ajuste con profundidad negativa.
    """

    camera: Camera
    singular_values: tuple[float, ...]
    rmse: float
    behind: int


def _points(points: Iterable[Iterable[float]], size: int) -> list[tuple[float, ...]]:
    message = f"Cada punto requiere {size} coordenadas reales finitas."
    try:
        result = [tuple(map(finite_real, point)) for point in points]
    except (TypeError, ValueError) as exc:
        raise ValueError(message) from exc
    if any(len(point) != size for point in result):
        raise ValueError(message)
    return result


def _normalize(
    points: list[tuple[float, ...]],
) -> tuple[list[tuple[float, ...]], float, tuple[float, ...]]:
    """Centra los puntos y deja su distancia media al origen en √dimensión."""
    n = len(points)
    center = tuple(math.fsum(a / n for a in axis) for axis in zip(*points))
    centered = [tuple(a - c for a, c in zip(point, center)) for point in points]
    distance = math.fsum(math.hypot(*point) / n for point in centered)
    if not distance or not math.isfinite(distance):
        raise ValueError("La dispersión de los puntos excede la precisión disponible.")
    scale = math.sqrt(len(center)) / distance
    return [tuple(scale * a for a in point) for point in centered], scale, center


def camera_rmse(
    camera: Camera,
    world: Iterable[Iterable[float]],
    pixels: Iterable[Iterable[float]],
) -> float:
    """Raíz del error cuadrático medio por punto, en píxeles."""
    src, dst = _points(world, 3), _points(pixels, 2)
    if not src or len(src) != len(dst):
        raise ValueError("Se requieren listas de igual longitud con al menos un par.")
    norm = 0.0
    for point, (u, v) in zip(src, dst):
        predicted = project(camera, point).pixel
        if predicted is None:
            raise ValueError("Un punto no tiene imagen finita.")
        norm = math.hypot(norm, predicted[0] - u, predicted[1] - v)
    return finite_real(norm / math.sqrt(len(src)))


def estimate_camera(
    world: Iterable[Iterable[float]], pixels: Iterable[Iterable[float]],
) -> CameraFit:
    """Ajusta P con seis o más pares de puntos (X, Y, Z) y (x, y)."""
    src, dst = _points(world, 3), _points(pixels, 2)
    if len(src) < 6 or len(src) != len(dst):
        raise ValueError("Se requieren al menos seis pares y listas de igual longitud.")
    if len(set(src)) < len(src):
        raise ValueError("Hay puntos repetidos en la escena.")
    try:
        left, world_scale, world_center = _normalize(src)
        right, pixel_scale, pixel_center = _normalize(dst)
    except OverflowError as exc:
        raise ValueError("Las coordenadas exceden la precisión disponible.") from exc
    # Con ruido, una escena plana da una solución única pero arbitraria, así
    # que la planitud se comprueba sobre la escena y no sobre el sistema.
    _, spread = smallest_right_vector(left)
    if spread[-1] <= _PLANE_TOL * spread[0]:
        raise ValueError("Los puntos de la escena son coplanares.")

    rows = []
    zero = (0.0,) * 4
    for point, (u, v) in zip(left, right):
        q = (*point, 1.0)
        rows.append((*zero, *(-a for a in q), *(v * a for a in q)))
        rows.append((*q, *zero, *(-u * a for a in q)))
    vector, values = smallest_right_vector(rows)
    if values[-2] - values[-1] <= _TOL * values[0]:
        raise ValueError("Configuración degenerada, sin una cámara única.")

    # P = T⁻¹ P̂ U, con U y T las normalizaciones de escena e imagen.
    normalized = (vector[:4], vector[4:8], vector[8:])
    scene = [
        (*(world_scale * a for a in row[:3]),
         row[3] - world_scale * math.fsum(a * c for a, c in zip(row, world_center)))
        for row in normalized
    ]
    p = [
        [a / pixel_scale + c * w for a, w in zip(row, scene[2])]
        for row, c in zip(scene, pixel_center)
    ]
    p.append(list(scene[2]))
    size = math.hypot(*p[2][:3]) or max(abs(a) for row in p for a in row)
    camera = camera_matrix([a / size for a in row] for row in p)

    depths = [project(camera, point).depth for point in src]
    if any(depth is not None for depth in depths):
        # La profundidad ya compensa el signo de P. Se elige det M > 0.
        point = next(i for i, depth in enumerate(depths) if depth)
        w = project(camera, src[point]).homogeneous[2]
        if (w > 0) != (depths[point] > 0):
            camera = camera_matrix([-a for a in row] for row in camera)
    return CameraFit(
        camera, values, camera_rmse(camera, src, dst),
        sum(depth is not None and depth < 0 for depth in depths))
