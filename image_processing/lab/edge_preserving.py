"""Práctica 15C. Suavidad que cede en los saltos."""

from math import sqrt
from typing import NamedTuple

import numpy as np

from image_processing.lab.corners import figures
from image_processing.operations.color import extract_channel, to_grayscale
from image_processing.operations.edge_preserving import Result, differences, link, reweighted
from image_processing.operations.geometry import round_sample
from image_processing.operations.regularization import System, build_system, conjugate_gradient


# Cambio relativo de un paso con el que se detiene la reponderación.
TOLERANCE = 1e-3


class Errors(NamedTuple):
    """RMSE en toda la escena, en los píxeles junto a un contorno y en los demás."""

    total: float
    edge: float
    flat: float


class Field(NamedTuple):
    """membrane es la solución cuadrática con el mismo peso. border marca los contornos."""

    plane: np.ndarray
    clean: np.ndarray | None
    system: System
    membrane: tuple[float, ...]
    border: tuple[bool, ...] | None
    noisy_errors: Errors | None
    membrane_errors: Errors | None


class Detection(NamedTuple):
    result: Result
    kind: str
    scale: float
    errors: Errors | None
    image: np.ndarray
    link_view: np.ndarray
    change_view: np.ndarray


def _flat(plane):
    return [float(v) for row in plane.tolist() for v in row]


def _border(clean):
    """Píxeles cuyo valor sin ruido difiere del de algún vecino."""
    height, width = clean.shape
    rows = clean.tolist()
    return tuple(any(0 <= j < height and 0 <= i < width and rows[j][i] != rows[y][x]
                     for j, i in ((y - 1, x), (y, x - 1), (y, x + 1), (y + 1, x)))
                 for y in range(height) for x in range(width))


def _errors(values, clean, border):
    totals, counts = [0.0, 0.0], [0, 0]
    for f, t, near in zip(values, _flat(clean), border, strict=True):
        totals[near] += (f - t) ** 2
        counts[near] += 1
    flat, edge = (sqrt(total / n) for total, n in zip(totals, counts, strict=True))
    return Errors(sqrt(sum(totals) / len(border)), edge, flat)


def prepare(image, channel, scene, noise, weight, *, cancelled=None) -> Field:
    """Plantea el sistema y calcula la membrana que sirve de comparación."""
    clean = None
    if scene == "figures":
        plane = figures(noise, cancelled=cancelled)[0]
        clean = plane if noise == 0 else figures(0, cancelled=cancelled)[0]
    elif scene != "image":
        raise ValueError("Escena desconocida.")
    elif channel == "gray":
        plane = to_grayscale(image, cancelled=cancelled)
    else:
        plane = extract_channel(image, ("r", "g", "b").index(channel))
    system = build_system(plane, weight, False)
    membrane = conjugate_gradient(system, system.data, 1e-5, 2000, cancelled=cancelled).values
    if clean is None:
        return Field(plane, None, system, membrane, None, None, None)
    border = _border(clean)
    return Field(plane, clean, system, membrane, border, _errors(system.data, clean, border),
                 _errors(membrane, clean, border))


def detect(field, kind, scale, start, limit, *, cancelled=None) -> Detection:
    """Reutiliza el sistema al cambiar el potencial, la escala, el inicio o los pasos."""
    starts = {"membrane": field.membrane, "data": field.system.data}
    if start not in starts:
        raise ValueError("Inicio desconocido.")
    result = reweighted(field.system, starts[start], kind, scale, TOLERANCE, limit,
                        cancelled=cancelled)
    height, width = field.plane.shape
    target = field.system.data if field.clean is None else _flat(field.clean)
    right, down = differences(field.system, result.values)
    image, links, change = (np.empty((height, width), dtype=np.uint8) for _ in range(3))
    for y in range(height):
        row = range(y * width, (y + 1) * width)
        image[y] = [min(255, max(0, round_sample(result.values[i]))) for i in row]
        links[y] = [round_sample(255 * link(kind, max(abs(right[i]), abs(down[i])), scale))
                    for i in row]
        change[y] = [min(255, round_sample(4 * abs(result.values[i] - target[i]))) for i in row]
    errors = None if field.clean is None else _errors(result.values, field.clean, field.border)
    return Detection(result, kind, scale, errors, image, links, change)
