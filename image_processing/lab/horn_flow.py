"""Práctica 16A. Campo denso de Horn y Schunck sobre un movimiento conocido o un par real."""

from math import atan2, hypot, pi
from typing import NamedTuple

import numpy as np

from image_processing.lab.corners import figures
from image_processing.lab.segmentation import SEED, with_noise
from image_processing.operations.color import to_grayscale
from image_processing.operations.geometry import warp
from image_processing.operations.horn_flow import (
    Derivatives, build_system, conjugate, derivatives, energy, horn,
)
from image_processing.operations.matrix import affine, project
from image_processing.operations.membrane import Energy


# Lado máximo del recorte y franja que se descarta tras simular el movimiento.
SIDE, MARGIN = 256, 16
# Gradiente mínimo, en niveles por píxel, para considerar que hay textura.
TEXTURE = 4.0
METHODS = {"horn": horn, "conjugate": conjugate}


class Field(NamedTuple):
    """truth contiene (u, v) por píxel y visible, los que siguen dentro del cuadro."""

    plane: np.ndarray
    second: np.ndarray
    derivatives: Derivatives
    textured: tuple[bool, ...]
    truth: tuple[tuple[float, float], ...] | None
    visible: tuple[bool, ...] | None


class Errors(NamedTuple):
    """Media de la distancia, en píxeles, entre el vector estimado y el conocido."""

    total: float | None
    textured: float | None
    still: float | None


class Detection(NamedTuple):
    flow: tuple[tuple[float, float], ...]
    history: tuple[float, ...]
    converged: bool
    energy: Energy
    errors: Errors | None
    peak: float
    flow_view: np.ndarray
    other_view: np.ndarray
    error_view: np.ndarray


def color(u, v, peak):
    """El tono indica la dirección y el brillo, la rapidez respecto a peak."""
    sector = (atan2(v, u) / (pi / 3)) % 6
    level = 255 * min(1.0, hypot(u, v) / peak) if peak else 0.0
    # Rojo a la derecha, verde claro abajo, cian a la izquierda y violeta arriba.
    return tuple(int(level * min(1.0, max(0.0, abs((sector - shift) % 6 - 3) - 1)) + 0.5)
                 for shift in (0, 2, 4))


def paint(flow, shape, peak):
    height, width = shape
    colors = [color(u, v, peak) for u, v in flow]
    return np.array(colors, dtype=np.uint8).reshape(height, width, 3)


def simulate(base, tx, ty, angle, noise, *, margin=MARGIN, cancelled=None):
    """Mueve el plano y recorta la franja donde entra el exterior. Devuelve también el campo."""
    height, width = base.shape
    motion = affine(width, height, tx=tx, ty=ty, angle=angle)
    margin = min(margin, min(height, width) // 8)
    inner = np.s_[margin:height - margin, margin:width - margin]
    first, second = (np.ascontiguousarray(plane[inner])
                     for plane in (base, warp(base, motion, cancelled=cancelled)))
    first = with_noise(first, noise, cancelled=cancelled)
    # Cada fotograma tiene su propio ruido.
    second = with_noise(second, noise, seed=SEED + 1, cancelled=cancelled)
    truth = []
    for y in range(margin, height - margin):
        for x in range(margin, width - margin):
            a, b = project(motion, x, y)
            truth.append((a - x, b - y))
    return first, second, tuple(truth)


def visible_pixels(truth, shape):
    """Marca los píxeles cuyo destino conocido sigue dentro del cuadro."""
    height, width = shape
    return tuple(0 <= i % width + u <= width - 1 and 0 <= i // width + v <= height - 1
                 for i, (u, v) in enumerate(truth))


def prepare(image, scene, frames, noise, motion, passes, *, cancelled=None) -> Field:
    """frames contiene dos planos grises si la escena es un par real."""
    truth = visible = None
    if scene == "frames":
        first, second = frames
    elif scene in ("image", "figures"):
        base = (figures(0, cancelled=cancelled)[0] if scene == "figures"
                else to_grayscale(image, cancelled=cancelled))
        first, second, truth = simulate(base, *motion, noise if scene == "figures" else 0,
                                        cancelled=cancelled)
        visible = visible_pixels(truth, first.shape)
    else:
        raise ValueError("Escena desconocida.")
    d = derivatives(first, second, passes, cancelled=cancelled)
    textured = tuple(hypot(a, b) >= TEXTURE for a, b in zip(d.x, d.y, strict=True))
    return Field(first, second, d, textured, truth, visible)


def _mean(values):
    return sum(values) / len(values) if values else None


def detect(field, method, alpha, tolerance, limit, *, cancelled=None) -> Detection:
    """Reutiliza las derivadas al cambiar el método, α o la parada."""
    if method not in METHODS:
        raise ValueError("Método desconocido.")
    system = build_system(field.derivatives, alpha)
    run = METHODS[method](system, [0.0] * len(system.data), tolerance, limit, cancelled=cancelled)
    shape = field.plane.shape
    half = len(run.values) // 2
    flow = tuple(zip(run.values[:half], run.values[half:], strict=True))
    cost = energy(system, run.values)
    if field.truth is None:
        peak = max(hypot(u, v) for u, v in flow)
        # Lo que cambió entre fotogramas y el campo no explica, según la linealización.
        d = field.derivatives
        residual = [abs(a * u + b * v + t) for a, b, t, (u, v) in
                    zip(d.x, d.y, d.t, flow, strict=True)]
        errors, other, scale = None, field.second, 4.0
    else:
        peak = max(hypot(u, v) for u, v in field.truth)
        residual = [hypot(u - a, v - b) for (u, v), (a, b) in zip(flow, field.truth, strict=True)]
        inside = [i for i, seen in enumerate(field.visible) if seen]
        errors = Errors(_mean([residual[i] for i in inside]),
                        _mean([residual[i] for i in inside if field.textured[i]]),
                        _mean([hypot(*field.truth[i]) for i in inside]))
        other, scale = paint(field.truth, shape, peak), 255.0
    view = np.array([min(255, int(scale * r + 0.5)) for r in residual], dtype=np.uint8)
    return Detection(flow, run.history, run.converged, cost, errors, peak,
                     paint(flow, shape, peak), other, view.reshape(shape))
