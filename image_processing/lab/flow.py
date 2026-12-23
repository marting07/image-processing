"""Evaluación del movimiento local sobre los centros de una rejilla."""

from concurrent.futures import CancelledError
from dataclasses import dataclass
from math import hypot

from image_processing.lab.pairs import region
from image_processing.lab.registration import Pair
from image_processing.operations.color import to_grayscale
from image_processing.operations.geometry import warp
from image_processing.operations.matrix import Matrix, multiply, project
from image_processing.operations.optical_flow import Vector, lucas_kanade


@dataclass(frozen=True)
class Options:
    size: int = 11
    step: int = 16
    levels: int = 3
    iterations: int = 12


@dataclass(frozen=True)
class Motion:
    x: int
    y: int
    u: float
    v: float
    status: str


@dataclass(frozen=True)
class Field:
    vectors: tuple[Vector, ...]
    expected: tuple[Motion, ...] | None
    valid: int
    evaluated: int
    mean_error: float | None
    mean_speed: float | None


def simulate(reference, motion: Matrix, count: int, *, cancelled=None):
    """Repite el movimiento remuestreando siempre la referencia para no acumular suavizado."""
    if type(count) is not int or count < 2:
        raise ValueError("La secuencia necesita al menos dos fotogramas.")
    base = to_grayscale(region(reference), cancelled=cancelled)
    frames, total = [base], motion
    for _ in range(count - 1):
        frames.append(warp(base, total, cancelled=cancelled))
        total = multiply(motion, total)
    return tuple(frames)


def consecutive(frames, motion: Matrix | None = None) -> tuple[Pair, ...]:
    """Si M lleva cada fotograma al siguiente, M es la verdad de todos los pares."""
    return tuple(Pair(a, b, motion) for a, b in zip(frames, frames[1:]))


def analyze(pair: Pair, options: Options, *, cancelled=None) -> Field:
    """Lucas–Kanade recibe solo los planos. El mapa conocido se reserva para medir."""
    vectors = lucas_kanade(pair.reference, pair.moving, size=options.size, step=options.step,
                           levels=options.levels, iterations=options.iterations, cancelled=cancelled)
    h, w = pair.reference.shape
    valid = evaluated = 0
    total = error = 0.0
    expected = []
    for point in vectors:
        if cancelled is not None and cancelled():
            raise CancelledError
        if point.status == "ok":
            valid += 1
            total += hypot(point.u, point.v)
        if pair.truth is not None:
            x, y = point.x, point.y
            a, b = project(pair.truth, x, y)
            inside = 0 <= a <= w - 1 and 0 <= b <= h - 1
            expected.append(Motion(x, y, a - x, b - y, "ok" if inside else "border"))
            if inside and point.status == "ok":
                error += hypot(x + point.u - a, y + point.v - b)
                evaluated += 1
    return Field(vectors, tuple(expected) if pair.truth is not None else None, valid,
                 evaluated, error / evaluated if evaluated else None, total / valid if valid else None)
