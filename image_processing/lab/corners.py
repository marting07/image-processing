"""Práctica 14A. Puntos por tensor de estructura y escena de esquinas conocidas."""

from concurrent.futures import CancelledError
from math import copysign, cos, hypot, radians, sin, sqrt
from typing import NamedTuple

import numpy as np

from image_processing.lab.segmentation import BACKGROUND, OBJECT, SIDE, with_noise
from image_processing.operations.color import extract_channel, to_grayscale
from image_processing.operations.structure_tensor import (
    Point, Tensor, corner_response, local_maxima, structure_tensor,
)


# Cociente λ₂/λ₁ a partir del cual la ventana cambia en dos direcciones.
RATIO = 0.2
# Distancia máxima, en píxeles, entre un punto y la esquina que explica.
REACH = 4.0
FLAT, EDGE, CORNER = (24, 32, 43), (90, 150, 255), (255, 176, 87)
POSITIVE, NEGATIVE = (101, 227, 204), (255, 119, 140)
# Los límites pasan entre píxeles, por eso las esquinas tienen coordenadas .5.
RECTANGLE = ((39.5, 39.5), (103.5, 39.5), (103.5, 87.5), (39.5, 87.5))
ELL = ((151.5, 35.5), (175.5, 35.5), (175.5, 75.5), (215.5, 75.5), (215.5, 99.5), (151.5, 99.5))
DISC = (190.0, 184.0, 34.0)
TURNED = (76.0, 180.0, 32.0, 30.0)


class Field(NamedTuple):
    """expected contiene las esquinas de la escena o es None en una imagen."""

    plane: np.ndarray
    tensor: Tensor
    major_view: np.ndarray
    expected: tuple[tuple[float, float], ...] | None


class Match(NamedTuple):
    """found empareja índices de punto y esquina con su distancia en píxeles."""

    found: tuple[tuple[int, int, float], ...]
    extra: tuple[int, ...]
    missing: tuple[int, ...]
    mean: float | None


class Detection(NamedTuple):
    response: np.ndarray
    response_view: np.ndarray
    class_view: np.ndarray
    counts: tuple[int, int, int]
    points: tuple[Point, ...]
    match: Match | None


def _rows(height, cancelled):
    for y in range(height):
        if cancelled is not None and cancelled():
            raise CancelledError
        yield y


def turned_corners():
    """Vértices del cuadrado girado, en sentido horario desde el eje x girado."""
    x, y, half, degrees = TURNED
    a, b = cos(radians(degrees)), sin(radians(degrees))
    return tuple((x + half * (i * a - j * b), y + half * (i * b + j * a))
                 for i, j in ((1, 1), (-1, 1), (-1, -1), (1, -1)))


def _coverage(x, y):
    """Fracción aproximada del píxel dentro de una figura, según la distancia al borde."""
    if (RECTANGLE[0][0] < x < RECTANGLE[2][0] and RECTANGLE[0][1] < y < RECTANGLE[2][1]
            or ELL[0][0] < x < ELL[1][0] and ELL[0][1] < y < ELL[4][1]
            or ELL[0][0] < x < ELL[3][0] and ELL[3][1] < y < ELL[4][1]):
        return 1.0
    a, b, radius = DISC
    inside = radius - hypot(x - a, y - b)
    a, b, half, degrees = TURNED
    c, s = cos(radians(degrees)), sin(radians(degrees))
    u, v = (x - a) * c + (y - b) * s, (y - b) * c - (x - a) * s
    inside = max(inside, half - max(abs(u), abs(v)))
    return min(1.0, max(0.0, inside + 0.5))


def figures(noise, *, cancelled=None):
    """Rectángulo, figura en L, cuadrado girado y disco, con sus catorce esquinas."""
    clean = np.empty((SIDE, SIDE), dtype=np.uint8)
    for y in _rows(SIDE, cancelled):
        for x in range(SIDE):
            clean[y, x] = int(BACKGROUND + (OBJECT - BACKGROUND) * _coverage(x, y) + 0.5)
    return with_noise(clean, noise, cancelled=cancelled), RECTANGLE + ELL + turned_corners()


def compare(points, expected, reach=REACH) -> Match:
    """Empareja primero los pares más cercanos. Cada punto y esquina se usa una vez."""
    pairs = sorted((hypot(p.x - x, p.y - y), i, j)
                   for i, p in enumerate(points) for j, (x, y) in enumerate(expected))
    found, used, solved = [], set(), set()
    for distance, i, j in pairs:
        if distance <= reach and i not in used and j not in solved:
            found.append((i, j, distance))
            used.add(i)
            solved.add(j)
    total = 0.0
    for _, _, distance in found:
        total += distance
    return Match(tuple(found), tuple(i for i in range(len(points)) if i not in used),
                 tuple(j for j in range(len(expected)) if j not in solved),
                 total / len(found) if found else None)


def prepare(image, channel, scene, noise, derivative, window, *, cancelled=None) -> Field:
    """Calcula el tensor de la entrada o de la escena conocida."""
    expected = None
    if scene == "figures":
        plane, expected = figures(noise, cancelled=cancelled)
    elif scene != "image":
        raise ValueError("Escena desconocida.")
    elif channel == "gray":
        plane = to_grayscale(image, cancelled=cancelled)
    else:
        plane = extract_channel(image, ("r", "g", "b").index(channel))
    tensor = structure_tensor(plane, derivative, window, cancelled=cancelled)
    peak = float(tensor.major.max())
    view = np.zeros(plane.shape, dtype=np.uint8)
    if peak > 1e-10:
        for y in _rows(plane.shape[0], cancelled):
            for x in range(plane.shape[1]):
                view[y, x] = int(255 * sqrt(float(tensor.major[y, x]) / peak) + 0.5)
    return Field(plane, tensor, view, expected)


def classify(major, minor, contrast):
    """0 plano, 1 borde y 2 esquina. contrast se expresa en niveles por píxel."""
    if major < contrast * contrast:
        return 0
    return 2 if minor >= RATIO * major else 1


def detect(field, method, k, fraction, radius, contrast, *, cancelled=None) -> Detection:
    """Reutiliza el tensor al cambiar la respuesta, el umbral o la separación."""
    if type(contrast) not in (int, float) or not contrast > 0:
        raise ValueError("El contraste mínimo debe ser positivo.")
    tensor = field.tensor
    response = corner_response(tensor, method, k, cancelled=cancelled)
    height, width = response.shape
    peak = max(abs(float(response.max())), abs(float(response.min())))
    response_view = np.zeros((height, width, 3), dtype=np.uint8)
    class_view = np.empty((height, width, 3), dtype=np.uint8)
    counts = [0, 0, 0]
    for y in _rows(height, cancelled):
        for x in range(width):
            kind = classify(float(tensor.major[y, x]), float(tensor.minor[y, x]), contrast)
            counts[kind] += 1
            class_view[y, x] = (FLAT, EDGE, CORNER)[kind]
            if peak > 1e-10:
                value = float(response[y, x])
                # La raíz hace visibles las respuestas débiles y conserva el signo.
                level = copysign(sqrt(abs(value) / peak), value)
                tone = POSITIVE if level > 0 else NEGATIVE
                response_view[y, x] = tuple(int(abs(level) * c + 0.5) for c in tone)
    # Un máximo relativo existe también en una zona casi lisa. El contraste la descarta.
    points = tuple(p for p in local_maxima(response, fraction, radius, tensor.margin,
                                           cancelled=cancelled)
                   if classify(float(tensor.major[p.y, p.x]), float(tensor.minor[p.y, p.x]),
                               contrast))
    match = None if field.expected is None else compare(points, field.expected)
    return Detection(response, response_view, class_view, tuple(counts), points, match)
