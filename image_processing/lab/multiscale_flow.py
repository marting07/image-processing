"""Práctica 16B. Horn multiescala con el error de cada pasada."""

from math import hypot, sqrt
from typing import NamedTuple

import numpy as np

from image_processing.lab.corners import figures
from image_processing.lab.horn_flow import paint, simulate, visible_pixels
from image_processing.operations.color import to_grayscale
from image_processing.operations.geometry import round_sample
from image_processing.operations.multiscale_flow import Stage, multiscale, warp_back


# Franja que se descarta tras simular. Limita el desplazamiento admitido.
MARGIN = 32


class Field(NamedTuple):
    """truth contiene (u, v) por píxel y visible, los que siguen dentro del cuadro."""

    plane: np.ndarray
    second: np.ndarray
    truth: tuple[tuple[float, float], ...] | None
    visible: tuple[bool, ...] | None


class Detection(NamedTuple):
    """progress mide cada pasada en píxeles del original o, sin campo conocido, en niveles.

    still es la misma medida con el campo nulo. moved contiene I₂(p + w).
    """

    stages: tuple[Stage, ...]
    flow: tuple[tuple[float, float], ...]
    progress: tuple[float | None, ...]
    still: float | None
    moved: tuple[float, ...]
    inside: tuple[bool, ...]
    flow_view: np.ndarray
    other_view: np.ndarray
    error_view: np.ndarray


def prepare(image, scene, frames, noise, motion, *, cancelled=None) -> Field:
    """frames contiene dos planos grises si la escena es un par real."""
    if scene == "frames":
        return Field(*frames, None, None)
    if scene not in ("image", "figures"):
        raise ValueError("Escena desconocida.")
    known = scene == "figures"
    base = (figures(0, cancelled=cancelled)[0] if known else to_grayscale(image, cancelled=cancelled))
    first, second, truth = simulate(base, *motion, noise if known else 0, margin=MARGIN,
                                    cancelled=cancelled)
    return Field(first, second, truth, visible_pixels(truth, first.shape))


def _stage_error(field, stage):
    """Compara los nodos del nivel con los píxeles pares que representan."""
    step, (height, width) = 2**stage.level, stage.shape
    columns, half = field.plane.shape[1], height * width
    total = count = 0
    for i in range(half):
        k = (i // width) * step * columns + (i % width) * step
        if field.visible[k]:
            u, v = field.truth[k]
            total += hypot(step * stage.flow[i] - u, step * stage.flow[i + half] - v)
            count += 1
    return total / count if count else None


def _brightness(first, moved, inside):
    """RMSE entre I₂(p + w) e I₁(p) donde el destino sigue en el cuadro."""
    squares = [(a - b) ** 2 for a, b, seen in zip(first, moved, inside, strict=True) if seen]
    return sqrt(sum(squares) / len(squares)) if squares else None


def detect(field, alpha, levels, warps, passes, tolerance, limit, *, cancelled=None) -> Detection:
    """Reutiliza el par al cambiar cualquier parámetro del método."""
    stages = multiscale(field.plane, field.second, alpha=alpha, levels=levels, warps=warps,
                        passes=passes, tolerance=tolerance, limit=limit, cancelled=cancelled)
    shape = field.plane.shape
    half = shape[0] * shape[1]
    second = field.second.tolist()
    first = [v for row in field.plane.tolist() for v in row]

    def read(flow):
        rows, inside = warp_back(second, flow, cancelled=cancelled)
        return [v for row in rows for v in row], inside

    last = stages[-1].flow
    flow = tuple(zip(last[:half], last[half:], strict=True))
    moved, inside = read(last)
    if field.truth is None:
        peak = max(hypot(u, v) for u, v in flow)
        gaps = [abs(a - b) if seen else 0 for a, b, seen in zip(first, moved, inside, strict=True)]
        view = np.array([round_sample(v) for v in moved], dtype=np.uint8).reshape(shape)
        still = _brightness(first, read([0.0] * (2 * half))[0], [True] * half)
        # El brillo solo se compara en la resolución original.
        progress = tuple(_brightness(first, *read(s.flow)) if s.level == 0 else None for s in stages)
        scale = 4.0
    else:
        peak = max(hypot(u, v) for u, v in field.truth)
        gaps = [hypot(u - a, v - b) for (u, v), (a, b) in zip(flow, field.truth, strict=True)]
        view = paint(field.truth, shape, peak)
        seen = [hypot(*t) for t, inside_frame in zip(field.truth, field.visible, strict=True)
                if inside_frame]
        still = sum(seen) / len(seen) if seen else None
        progress = tuple(_stage_error(field, s) for s in stages)
        scale = 255.0
    error = np.array([min(255, int(scale * g + 0.5)) for g in gaps], dtype=np.uint8)
    return Detection(stages, flow, progress, still, tuple(moved), tuple(inside),
                     paint(flow, shape, peak), view, error.reshape(shape))
