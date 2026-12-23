"""Escenas sintéticas para recorrer el modelo de cámara y su calibración."""

from dataclasses import dataclass
import math
from random import Random

from image_processing.operations.camera import (
    Calibration, Camera, Sensor, compose, decompose, intrinsics, principal_point, project,
)
from image_processing.operations.camera_fit import CameraFit, camera_rmse, estimate_camera
from image_processing.operations.matrix import IDENTITY, affine

SENSOR = Sensor(640, 480, 6.4, 4.8)

SCENES = (
    ("cube", "Cubo de 27 puntos"),
    ("planes", "Dos planos perpendiculares"),
    ("flat", "Un plano (degenerado)"),
    ("notes", "Apuntes 9.4.5"),
)

# Correspondencias de la página 187 de los apuntes de Calderón.
NOTES_WORLD = (
    (0, 0, 0), (100, 0, 0), (100, 100, 0), (0, 100, 0),
    (0, 0, 100), (100, 0, 100), (100, 100, 100), (0, 100, 100),
)
NOTES_PIXELS = (
    (1577.9715837523775, 688.6057400776651), (1667.8746657863205, 758.2462570249891),
    (1562.6523714350803, 725.2525691697816), (1483.8812040033367, 660.6388854847863),
    (1658.2870049496003, 684.1821822330893), (1762.4087684498734, 758.8465253032915),
    (1645.2811209801278, 723.3689600937458), (1554.5611061379307, 654.4720145727945),
)
_CORNERS = tuple((x, y, z) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1))


@dataclass(frozen=True)
class Model:
    """Cubo de 1 m de lado visto de frente por una cámara en el origen."""

    camera: Camera
    k: tuple
    edges: tuple
    principal: tuple
    vanishing: tuple
    depth: float
    disparity: float


@dataclass(frozen=True)
class Calibrated:
    """Ajuste de una escena. Las listas conservan el orden de los puntos."""

    world: tuple
    observed: tuple
    predicted: tuple
    reserved: tuple
    fit: CameraFit
    factors: Calibration
    reserve_rmse: float | None


def model_view(focal: float, distance: float, angle: float, baseline: float) -> Model:
    """Longitudes en milímetros y giro del cubo alrededor de Y en grados."""
    if distance <= 900:
        raise ValueError("El cubo debe quedar delante de la cámara, a más de 900 mm.")
    k = intrinsics(focal, SENSOR)
    camera = compose(k, IDENTITY, (0, 0, 0))
    turn = affine(1, 1, angle=angle, centered=False)
    cos, sin = turn[0][0], turn[1][0]
    corners = [
        (500 * (cos * x + sin * z), 500 * y, distance + 500 * (cos * z - sin * x))
        for x, y, z in _CORNERS
    ]
    edges = tuple(
        (project(camera, corners[i]).pixel, project(camera, corners[j]).pixel)
        for i in range(8) for j in range(i + 1, 8)
        if sum(a != b for a, b in zip(_CORNERS[i], _CORNERS[j])) == 1
    )
    # Columnas de P a lo largo de los ejes girados del cubo.
    vanishing = tuple(
        project(camera, (*direction, 0)).pixel
        for direction in ((cos, 0, -sin), (0, 1, 0), (sin, 0, cos))
    )
    other = compose(k, IDENTITY, (baseline, 0, 0))
    center = (0, 0, distance)
    disparity = project(camera, center).pixel[0] - project(other, center).pixel[0]
    return Model(camera, k, edges, principal_point(camera), vanishing,
                 project(camera, center).depth, disparity)


def look_at(position, target=(0, 0, 0)):
    """Rotación cuyas filas son los ejes X, Y, Z de una cámara que mira a target."""
    def unit(v):
        size = math.hypot(*v)
        return tuple(a / size for a in v)

    def cross(a, b):
        return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2],
                a[0] * b[1] - a[1] * b[0])

    z = unit(tuple(t - p for t, p in zip(target, position)))
    x = unit(cross((0, 1, 0), z))
    return x, cross(z, x), z


def _world(scene):
    steps = (-200, 0, 200)
    if scene == "cube":
        return tuple((x, y, z) for x in steps for y in steps for z in steps)
    if scene == "planes":
        grid = (-200, -70, 70, 200)
        return (tuple((x, y, 200) for x in grid for y in grid)
                + tuple((200, y, z) for y in grid for z in grid[:3]))
    return tuple((x, y, 0) for x in (-200, -70, 70, 200) for y in (-200, 0, 200))


def point_count(scene: str) -> int:
    return len(NOTES_WORLD) if scene == "notes" else len(_world(scene))


def reserved_indices(count: int, reserved: int) -> tuple[int, ...]:
    """Reparte los puntos reservados a lo largo de la lista."""
    if not 0 <= reserved <= count - 6:
        raise ValueError(f"Reserva entre 0 y {count - 6} puntos. El ajuste necesita seis.")
    return tuple((2 * i + 1) * count // (2 * reserved) for i in range(reserved))


def calibrate(scene: str, noise: float, reserved: int) -> Calibrated:
    """Observa la escena, ajusta P sin los reservados y predice todos los puntos.

    El ruido es gaussiano, con desviación en píxeles y semilla fija.
    """
    if scene not in dict(SCENES):
        raise ValueError("Escena desconocida.")
    if scene == "notes":
        world, clean = NOTES_WORLD, NOTES_PIXELS
    else:
        world = _world(scene)
        position = (-700, -500, -1300)
        camera = compose(intrinsics(7, SENSOR), look_at(position), position)
        clean = tuple(project(camera, point).pixel for point in world)
    random = Random(11)
    observed = tuple((u + random.gauss(0, noise), v + random.gauss(0, noise))
                     for u, v in clean)
    held = set(reserved_indices(len(world), reserved))
    train = [i for i in range(len(world)) if i not in held]
    fit = estimate_camera([world[i] for i in train], [observed[i] for i in train])
    predicted = tuple(project(fit.camera, point).pixel for point in world)
    error = None
    if held:
        error = camera_rmse(fit.camera, [world[i] for i in sorted(held)],
                            [observed[i] for i in sorted(held)])
    return Calibrated(world, observed, predicted,
                      tuple(i in held for i in range(len(world))),
                      fit, decompose(fit.camera), error)
