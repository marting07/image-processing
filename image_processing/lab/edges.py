"""Práctica 14B. Bordes con histéresis sobre contornos conocidos."""

from concurrent.futures import CancelledError
from math import ceil, cos, floor, hypot, pi, sin
from typing import NamedTuple

import numpy as np

from image_processing.lab.corners import DISC, ELL, RECTANGLE, figures, turned_corners
from image_processing.operations.color import extract_channel, to_grayscale
from image_processing.operations.edges import Edges, Gradient, edge_gradient, hysteresis
from image_processing.operations.pyramid import sample


# Distancia máxima, en píxeles, entre un borde y el contorno que explica.
REACH = 1.5
# Sin máximo, bajo el umbral, débil suelto, débil unido y fuerte.
STATES = ((24, 32, 43), (58, 72, 90), (255, 119, 140), (255, 176, 87), (101, 227, 204))
EMPTY = STATES[0]
COMMON, EXTRA, MISSING = (228, 235, 245), (255, 160, 60), (90, 150, 255)


class Field(NamedTuple):
    plane: np.ndarray
    gradient: Gradient
    magnitude_view: np.ndarray
    known: bool


class Score(NamedTuple):
    """La cobertura mide el contorno y la precisión, los píxeles detectados."""

    correct: int
    extra: int
    precision: float | None
    coverage: float
    mean: float | None


class Detection(NamedTuple):
    edges: Edges
    above: int
    state_view: np.ndarray
    detail_view: np.ndarray
    score: Score | None


def _rows(height, cancelled):
    for y in range(height):
        if cancelled is not None and cancelled():
            raise CancelledError
        yield y


def _segments():
    for corners in (RECTANGLE, ELL, turned_corners()):
        for i, start in enumerate(corners):
            yield start, corners[(i + 1) % len(corners)]


def contour_distance(x, y):
    """Distancia al contorno continuo más cercano de la escena."""
    a, b, radius = DISC
    best = abs(hypot(x - a, y - b) - radius)
    for (ax, ay), (bx, by) in _segments():
        ux, uy = bx - ax, by - ay
        t = ((x - ax) * ux + (y - ay) * uy) / (ux * ux + uy * uy)
        t = min(1.0, max(0.0, t))
        best = min(best, hypot(x - ax - t * ux, y - ay - t * uy))
    return best


def contour_samples():
    """Recorre los contornos con pasos de un píxel como máximo."""
    samples = []
    for (ax, ay), (bx, by) in _segments():
        count = ceil(hypot(bx - ax, by - ay))
        samples.extend((ax + (bx - ax) * i / count, ay + (by - ay) * i / count)
                       for i in range(count))
    a, b, radius = DISC
    count = ceil(2 * pi * radius)
    samples.extend((a + radius * cos(2 * pi * i / count), b + radius * sin(2 * pi * i / count))
                   for i in range(count))
    return tuple(samples)


def _covered(mask, x, y):
    height, width = mask.shape
    for j in range(max(0, ceil(y - REACH)), min(height, floor(y + REACH) + 1)):
        for i in range(max(0, ceil(x - REACH)), min(width, floor(x + REACH) + 1)):
            if mask[j, i] and hypot(i - x, j - y) <= REACH:
                return True
    return False


def compare(mask, *, cancelled=None):
    """Devuelve la medida y la vista de aciertos, sobrantes y tramos sin cubrir."""
    height, width = mask.shape
    view = np.empty((height, width, 3), dtype=np.uint8)
    view[:] = EMPTY
    samples = contour_samples()
    covered = 0
    for x, y in samples:
        if _covered(mask, x, y):
            covered += 1
        else:
            view[floor(y + 0.5), floor(x + 0.5)] = MISSING
    correct = extra = 0
    total = 0.0
    for y in _rows(height, cancelled):
        for x in range(width):
            if not mask[y, x]:
                continue
            distance = contour_distance(x, y)
            if distance <= REACH:
                correct += 1
                total += distance
                view[y, x] = COMMON
            else:
                extra += 1
                view[y, x] = EXTRA
    found = correct + extra
    return Score(correct, extra, correct / found if found else None, covered / len(samples),
                 total / correct if correct else None), view


def prepare(image, channel, scene, noise, operator, sigma, *, cancelled=None) -> Field:
    """Calcula el gradiente de la entrada o de la escena conocida."""
    if scene == "figures":
        plane = figures(noise, cancelled=cancelled)[0]
    elif scene != "image":
        raise ValueError("Escena desconocida.")
    elif channel == "gray":
        plane = to_grayscale(image, cancelled=cancelled)
    else:
        plane = extract_channel(image, ("r", "g", "b").index(channel))
    gradient = edge_gradient(plane, operator, sigma, cancelled=cancelled)
    peak = float(gradient.magnitude.max())
    view = np.zeros(plane.shape, dtype=np.uint8)
    if peak > 1e-10:
        for y in _rows(plane.shape[0], cancelled):
            for x in range(plane.shape[1]):
                view[y, x] = int(255 * float(gradient.magnitude[y, x]) / peak + 0.5)
    return Field(plane, gradient, view, scene == "figures")


def trace(field, high, ratio, *, cancelled=None) -> Edges:
    """Aplica la histéresis. ratio es bajo/alto."""
    if type(ratio) not in (int, float) or not 0 < ratio <= 1:
        raise ValueError("La razón entre umbrales debe estar entre 0 y 1.")
    return hysteresis(field.gradient.thin, high * ratio, high, cancelled=cancelled)


def detect(field, high, ratio, *, cancelled=None) -> Detection:
    """Reutiliza el gradiente al cambiar los umbrales."""
    edges = trace(field, high, ratio, cancelled=cancelled)
    height, width = edges.states.shape
    states = np.empty((height, width, 3), dtype=np.uint8)
    above = 0
    for y in _rows(height, cancelled):
        for x in range(width):
            states[y, x] = STATES[edges.states[y, x]]
            above += bool(field.gradient.magnitude[y, x] >= high)
    if field.known:
        score, detail = compare(edges.mask, cancelled=cancelled)
    else:
        score = None
        detail = np.empty((height, width, 3), dtype=np.uint8)
        for y in _rows(height, cancelled):
            for x in range(width):
                # La entrada atenuada sitúa cada borde sobre el objeto.
                detail[y, x] = STATES[4] if edges.mask[y, x] else int(field.plane[y, x]) // 2
    return Detection(edges, above, states, detail, score)


def normal_profile(field, x, y, reach=4, step=0.25):
    """Magnitud a lo largo de la dirección del gradiente, dentro de la imagen."""
    gx, gy = float(field.gradient.dx[y, x]), float(field.gradient.dy[y, x])
    length = hypot(gx, gy)
    if length <= 1e-6:
        return ()
    height, width = field.plane.shape
    source = memoryview(field.gradient.magnitude)
    points = []
    for i in range(-round(reach / step), round(reach / step) + 1):
        t = i * step
        a, b = x + t * gx / length, y + t * gy / length
        if 0 <= a < width - 1 and 0 <= b < height - 1:
            points.append((t, sample(source, a, b)))
    return tuple(points)
