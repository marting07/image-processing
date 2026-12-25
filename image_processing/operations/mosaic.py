"""Lienzo común de varias fotos, ganancia, mezcla y corrección local simétrica."""

from collections.abc import Callable, Sequence
from concurrent.futures import CancelledError
from math import ceil, floor
from typing import NamedTuple

import numpy as np

from image_processing.core.image import validate_image

from .color import gray_value
from .geometry import round_sample
from .matrix import IDENTITY, Matrix, inverse, multiply, project


MAX_PIXELS = 1_500_000
# Peso mínimo en el borde de una foto. Evita dividir entre cero.
FAINT = 1e-3


class Layout(NamedTuple):
    """matrices lleva cada foto al lienzo y shape es (alto, ancho) del lienzo."""

    matrices: tuple[Matrix, ...]
    shape: tuple[int, int]


class Layer(NamedTuple):
    """Una foto leída en el lienzo. weights vale cero donde la foto no llega."""

    colors: list
    gray: list[float]
    weights: list[float]


class Patch(NamedTuple):
    """Campo local de una pareja en el rectángulo del lienzo que empieza en (left, top)."""

    left: int
    top: int
    shape: tuple[int, int]
    flow: tuple[float, ...]


def chain(steps: Sequence[Matrix], center: int) -> tuple[Matrix, ...]:
    """steps[k] lleva la foto k a la k + 1. Devuelve el paso de cada foto a la central."""
    if not 0 <= center <= len(steps):
        raise ValueError("La foto central no existe.")
    output = [IDENTITY] * (len(steps) + 1)
    for k in range(center - 1, -1, -1):
        output[k] = multiply(output[k + 1], steps[k])
    for k in range(center, len(steps)):
        output[k + 1] = multiply(output[k], inverse(steps[k]))
    return tuple(output)


def layout(steps: Sequence[Matrix], center: int, size: tuple[int, int]) -> Layout:
    """Ajusta el lienzo a las esquinas proyectadas. size es (alto, ancho) de cada foto."""
    height, width = size
    matrices = chain(steps, center)
    xs, ys = [], []
    for h in matrices:
        signs = []
        for x, y in ((0, 0), (width - 1, 0), (0, height - 1), (width - 1, height - 1)):
            p = project(h, x, y)
            signs.append(h[2][0] * x + h[2][1] * y + h[2][2] > 0)
            if p is None or signs[0] != signs[-1]:
                raise ValueError("Una foto cruza el horizonte de la central. Usa menos fotos.")
            xs.append(p[0])
            ys.append(p[1])
    left, top = floor(min(xs)), floor(min(ys))
    shape = ceil(max(ys)) - top + 1, ceil(max(xs)) - left + 1
    if shape[0] * shape[1] > MAX_PIXELS:
        raise ValueError("La panorámica es demasiado grande. Usa menos fotos o un lado menor.")
    shift = (1.0, 0.0, -left), (0.0, 1.0, -top), IDENTITY[2]
    return Layout(tuple(multiply(shift, h) for h in matrices), shape)


def tent(u: float, v: float, width: int, height: int) -> float:
    """Peso 1 en el centro de la foto que baja linealmente hasta casi cero en sus bordes."""
    across = 1 - abs(2 * u / (width - 1) - 1)
    down = 1 - abs(2 * v / (height - 1) - 1)
    return max(FAINT, across) * max(FAINT, down)


def split(first: float, second: float) -> float:
    """Fracción a de la primera foto. La primera se lee en q − (1 − a)w y la segunda en q + aw."""
    return first / (first + second)


def render(photo: np.ndarray, matrix: Matrix, shape: tuple[int, int], gain: float = 1.0,
           shifts=None, *, cancelled: Callable[[], bool] | None = None) -> Layer:
    """Lee la foto en cada píxel q del lienzo, o en q + shifts si hay corrección local.

    shifts contiene primero los desplazamientos en x y después los de y.
    """
    validate_image(photo)
    back = inverse(matrix)
    (a, b, c), (d, e, f), (g, h, i) = back
    rows, color = photo.tolist(), photo.ndim == 3
    height, width = photo.shape[:2]
    total = shape[0] * shape[1]
    # El signo de la división en el centro de la foto distingue el lado visible del plano.
    middle = project(matrix, (width - 1) / 2, (height - 1) / 2)
    side = 1 if g * middle[0] + h * middle[1] + i > 0 else -1
    colors, gray, weights = [None] * total, [0.0] * total, [0.0] * total
    for y in range(shape[0]):
        if cancelled is not None and cancelled():
            raise CancelledError
        for x in range(shape[1]):
            k = y * shape[1] + x
            p, q = (x, y) if shifts is None else (x + shifts[k], y + shifts[total + k])
            w = g * p + h * q + i
            if w * side <= 1e-9:
                continue
            u, v = (a * p + b * q + c) / w, (d * p + e * q + f) / w
            if not (0 <= u <= width - 1 and 0 <= v <= height - 1):
                continue
            left, top = min(int(u), width - 2), min(int(v), height - 2)
            s, t = u - left, v - top
            upper, lower = rows[top], rows[top + 1]
            parts = (gain * (1 - s) * (1 - t), gain * s * (1 - t), gain * (1 - s) * t, gain * s * t)
            corners = upper[left], upper[left + 1], lower[left], lower[left + 1]
            if color:
                value = tuple(parts[0] * m + parts[1] * n + parts[2] * o + parts[3] * r
                              for m, n, o, r in zip(*corners))
                gray[k] = sum(value) / 3
            else:
                value = (parts[0] * corners[0] + parts[1] * corners[1]
                         + parts[2] * corners[2] + parts[3] * corners[3],)
                gray[k] = value[0]
            colors[k] = value
            weights[k] = tent(u, v, width, height)
    return Layer(colors, gray, weights)


def blend(layers: Sequence[Layer], shape: tuple[int, int]) -> np.ndarray:
    """Promedio de las fotos ponderado por su peso. El exterior queda en negro."""
    height, width = shape
    channels = next(len(c) for layer in layers for c in layer.colors if c is not None)
    output = np.zeros((height, width) if channels == 1 else (height, width, 3), dtype=np.uint8)
    for y in range(height):
        for x in range(width):
            k = y * width + x
            seen = [(layer.weights[k], layer.colors[k]) for layer in layers if layer.weights[k]]
            if not seen:
                continue
            total = sum(w for w, _ in seen)
            value = [min(255, round_sample(sum(w * c[n] for w, c in seen) / total))
                     for n in range(channels)]
            output[y, x] = value[0] if channels == 1 else value
    return output


def shared(first: Layer, second: Layer, shape: tuple[int, int]) -> tuple[int, int, int, int] | None:
    """Rectángulo (izquierda, arriba, derecha, abajo) de la zona común, con límites incluidos."""
    width = shape[1]
    common = [k for k, (a, b) in enumerate(zip(first.weights, second.weights, strict=True)) if a and b]
    if not common:
        return None
    columns = [k % width for k in common]
    return min(columns), common[0] // width, max(columns), common[-1] // width


def overlap_planes(first: Layer, second: Layer, shape: tuple[int, int], box):
    """Recorta el rectángulo común. Fuera de la zona común ambos planos llevan el mismo valor.

    Así su diferencia es cero y el registro no recibe ningún empuje allí.
    """
    left, top, right, bottom = box
    planes = [np.zeros((bottom - top + 1, right - left + 1), dtype=np.uint8) for _ in range(2)]
    for y in range(top, bottom + 1):
        for x in range(left, right + 1):
            k = y * shape[1] + x
            a, b = first.weights[k] > 0, second.weights[k] > 0
            values = (first.gray[k] if a else second.gray[k], second.gray[k] if b else first.gray[k])
            for plane, value in zip(planes, values):
                plane[y - top, x - left] = min(255, round_sample(value))
    return planes


def add_shifts(first: Layer, second: Layer, patch: Patch, shape: tuple[int, int], before, after):
    """Reparte el campo entre las dos fotos según sus pesos. Modifica before y after."""
    rows, columns = patch.shape
    half, total = rows * columns, shape[0] * shape[1]
    for y in range(rows):
        for x in range(columns):
            i, k = y * columns + x, (y + patch.top) * shape[1] + x + patch.left
            p, q = first.weights[k], second.weights[k]
            if not (p and q):
                continue
            a = split(p, q)
            for near, far in ((i, k), (half + i, total + k)):
                before[far] -= (1 - a) * patch.flow[near]
                after[far] += a * patch.flow[near]


def gray_plane(photo: np.ndarray, gain: float = 1.0) -> np.ndarray:
    """Plano gris uint8 con la ganancia aplicada y saturación en 255."""
    validate_image(photo)
    rows = photo.tolist()
    if photo.ndim == 3:
        rows = [[gray_value(*pixel) for pixel in row] for row in rows]
    return np.array([[min(255, round_sample(gain * v)) for v in row] for row in rows],
                    dtype=np.uint8)


def overlap_gain(first: np.ndarray, second: np.ndarray, matrix: Matrix) -> float:
    """Factor que iguala la media de second con la de first en la zona común."""
    rows, moving = first.tolist(), second.tolist()
    height, width = second.shape
    one = two = 0
    for y, row in enumerate(rows):
        for x, value in enumerate(row):
            p = project(matrix, x, y)
            if p is not None and 0 <= p[0] <= width - 1 and 0 <= p[1] <= height - 1:
                one += value
                two += moving[round_sample(p[1])][round_sample(p[0])]
    if not one or not two:
        raise ValueError("Dos fotos consecutivas no comparten una zona con luz.")
    return one / two
