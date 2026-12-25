"""Práctica 17B. Campos no paramétricos medidos en puntos de control reservados."""

from math import hypot, pi, sin, sqrt
from typing import NamedTuple

import numpy as np

from image_processing.lab.corners import figures
from image_processing.lab.parametric_registration import SPOTS
from image_processing.lab.segmentation import SEED, SIDE, with_noise
from image_processing.operations.color import to_grayscale
from image_processing.operations.demons import demons, determinants
from image_processing.operations.geometry import round_sample
from image_processing.operations.horn_flow import smooth
from image_processing.operations.matrix import project
from image_processing.operations.multiscale_flow import multiscale, warp_back
from image_processing.operations.parametric_registration import register


# Franja que rodea al recorte. Limita la amplitud de la deformación.
MARGIN = 32
MODELS = ("demons", "horn", "affine")


class Field(NamedTuple):
    """truth contiene primero las u y después las v. controls no se entregan al método."""

    plane: np.ndarray
    second: np.ndarray
    truth: tuple[float, ...] | None
    controls: tuple[tuple[int, int], ...]


class Estimate(NamedTuple):
    """folded cuenta los píxeles donde el campo se pliega."""

    flow: tuple[float, ...]
    iterations: int
    rmse: float
    mean: float | None
    worst: float | None
    smallest: float
    folded: int
    determinant: tuple[float, ...]
    difference: np.ndarray
    area_view: np.ndarray


class Detection(NamedTuple):
    estimates: dict[str, Estimate]
    initial: float
    still: float | None


def texture(*, cancelled=None):
    """Ruido de semilla fija suavizado y extendido a todo el rango de grises."""
    base = with_noise(np.full((SIDE, SIDE), 128, dtype=np.uint8), 40, cancelled=cancelled)
    rows = smooth(base.tolist(), 4, cancelled=cancelled)
    low, high = min(map(min, rows)), max(map(max, rows))
    return np.array([[round_sample(255 * (v - low) / (high - low)) for v in row] for row in rows],
                    dtype=np.uint8)


def ripple(shape, amplitude, cycles):
    """Ondas cruzadas. u cambia con y, y v cambia con x."""
    height, width = shape
    across = [amplitude * sin(2 * pi * cycles * y / max(1, height - 1)) for y in range(height)]
    along = [amplitude * sin(2 * pi * cycles * x / max(1, width - 1)) for x in range(width)]
    return tuple(u for u in across for _ in range(width)) + tuple(along) * height


def prepare(image, scene, frames, noise, amplitude, cycles, *, cancelled=None) -> Field:
    """frames contiene dos planos grises si la escena es un par real."""
    if scene == "frames":
        return Field(*frames, None, ())
    if scene == "figures":
        base = figures(0, cancelled=cancelled)[0]
    elif scene == "texture":
        base = texture(cancelled=cancelled)
    elif scene == "image":
        base = to_grayscale(image, cancelled=cancelled)
    else:
        raise ValueError("Escena desconocida.")
    height, width = base.shape
    margin = min(MARGIN, min(height, width) // 8)
    rows, columns = height - 2 * margin, width - 2 * margin
    truth, half = ripple((rows, columns), amplitude, cycles), rows * columns
    second = np.ascontiguousarray(base[margin:height - margin, margin:width - margin])
    # La referencia se lee en p + w(p). Así I₂(p + w) = I₁(p) sin invertir el campo.
    flow = [0.0] * (2 * height * width)
    for y in range(rows):
        start = (y + margin) * width + margin
        for offset, origin in ((0, 0), (height * width, half)):
            flow[offset + start:offset + start + columns] = truth[
                origin + y * columns:origin + (y + 1) * columns]
    moved, _ = warp_back(base.tolist(), flow, cancelled=cancelled)
    first = np.array([[round_sample(v) for v in row[margin:width - margin]]
                      for row in moved[margin:height - margin]], dtype=np.uint8)
    if scene != "image":
        # Cada imagen tiene su propio ruido.
        first = with_noise(first, noise, cancelled=cancelled)
        second = with_noise(second, noise, seed=SEED + 1, cancelled=cancelled)
    controls = []
    for y in (round(s * (rows - 1)) for s in SPOTS):
        for x in (round(s * (columns - 1)) for s in SPOTS):
            i = y * columns + x
            if 0 <= x + truth[i] <= columns - 1 and 0 <= y + truth[half + i] <= rows - 1:
                controls.append((x, y))
    return Field(first, second, truth, tuple(controls))


def area_color(value):
    """Azul donde el área se reduce, naranja donde crece y rojo donde el campo se pliega."""
    if value <= 0:
        return 255, 60, 90
    level = min(1.0, abs(value - 1) / 0.5)
    tone = (255, 176, 87) if value > 1 else (90, 150, 255)
    return tuple(round_sample(24 + (c - 24) * level) for c in tone)


def _control_errors(field, flow):
    width = field.plane.shape[1]
    half = len(flow) // 2
    return [hypot(flow[i] - field.truth[i], flow[half + i] - field.truth[half + i])
            for i in (y * width + x for x, y in field.controls)]


def _brightness(field, flow, cancelled):
    """|I₁(p) − I₂(p + w)| por píxel, cero fuera de la móvil, y su RMSE."""
    moved, inside = warp_back(field.second.tolist(), flow, cancelled=cancelled)
    first = (v for row in field.plane.tolist() for v in row)
    gaps = [abs(a - b) if seen else 0.0 for a, b, seen in
            zip(first, (v for row in moved for v in row), inside, strict=True)]
    count = sum(inside)
    return gaps, sqrt(sum(g * g for g in gaps) / count) if count else 0.0


def _measure(field, flow, iterations, cancelled):
    height, width = shape = field.plane.shape
    gaps, rmse = _brightness(field, flow, cancelled)
    difference = np.array([min(255, round_sample(4 * g)) for g in gaps], dtype=np.uint8)
    areas = determinants(flow, shape)
    errors = _control_errors(field, flow) if field.truth is not None else []
    view = np.array([area_color(a) for a in areas], dtype=np.uint8).reshape(height, width, 3)
    return Estimate(tuple(flow), iterations, rmse, sum(errors) / len(errors) if errors else None,
                    max(errors) if errors else None, min(areas), sum(a <= 0 for a in areas),
                    tuple(areas), difference.reshape(shape), view)


def detect(field, levels, limit, passes, alpha, *, cancelled=None) -> Detection:
    """Ajusta los dos campos y el modelo afín de 17A al mismo par."""
    height, width = shape = field.plane.shape
    fit = demons(field.plane, field.second, levels=levels, limit=limit, passes=passes,
                 cancelled=cancelled)
    stages = multiscale(field.plane, field.second, alpha=alpha, levels=levels, warps=2, passes=2,
                        tolerance=1e-3, limit=400, cancelled=cancelled)
    affine = register(field.plane, field.second, "affine", levels=levels, cancelled=cancelled)
    targets = [project(affine.matrix, x, y) for y in range(height) for x in range(width)]
    linear = ([p[0] - i % width for i, p in enumerate(targets)]
              + [p[1] - i // width for i, p in enumerate(targets)])
    flows = {
        "demons": (fit.flow, sum(s.iteration > 0 for s in fit.history)),
        "horn": (stages[-1].flow, sum(s.iterations for s in stages)),
        "affine": (linear, sum(s.iteration > 0 for s in affine.history)),
    }
    still = [0.0] * (2 * height * width)
    errors = _control_errors(field, still) if field.truth is not None else []
    return Detection(
        {name: _measure(field, *flows[name], cancelled) for name in MODELS},
        _brightness(field, still, cancelled)[1], sum(errors) / len(errors) if errors else None,
    )
