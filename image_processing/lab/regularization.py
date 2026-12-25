"""Práctica 15A. Una misma ecuación resuelta por tres métodos."""

from math import sqrt
from typing import NamedTuple

import numpy as np

from image_processing.lab.corners import figures
from image_processing.operations.color import extract_channel, to_grayscale
from image_processing.operations.geometry import round_sample
from image_processing.operations.membrane import Energy
from image_processing.operations.regularization import (
    System, build_system, conjugate_gradient, energy, fourier_solution, gauss_seidel, residual,
)


# Lado máximo del recorte. Los métodos recorren la imagen en cada iteración.
SIDE = 256
METHODS = ("seidel", "conjugate", "fourier")


class Field(NamedTuple):
    """reference es la solución directa y clean, la escena sin ruido o None."""

    plane: np.ndarray
    clean: np.ndarray | None
    system: System
    reference: tuple[float, ...]
    initial: Energy


class Estimate(NamedTuple):
    """gap y peak miden la distancia RMS y máxima a la solución directa."""

    values: tuple[float, ...]
    history: tuple[float, ...]
    converged: bool
    residual: tuple[float, ...]
    energy: Energy
    gap: float
    peak: float
    rmse: float | None
    image: np.ndarray
    gap_view: np.ndarray
    change_view: np.ndarray


class Detection(NamedTuple):
    estimates: dict[str, Estimate]
    noisy: float | None


def region(shape):
    """Mayor potencia de dos que cabe en cada lado, hasta SIDE. La exige la FFT."""
    return tuple(1 << (min(side, SIDE).bit_length() - 1) for side in shape)


def _rms(first, second):
    total = 0.0
    for a, b in zip(first, second, strict=True):
        total += (a - b) ** 2
    return sqrt(total / len(first))


def _flat(plane):
    return [float(v) for row in plane.tolist() for v in row]


def prepare(image, channel, scene, noise, weight, periodic, *, cancelled=None) -> Field:
    """Plantea el sistema y obtiene su solución directa con Fourier."""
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
    system = build_system(plane, weight, periodic)
    reference = fourier_solution(plane, weight, periodic, cancelled=cancelled)
    return Field(plane, clean, system, reference, energy(system, system.data))


def _estimate(field, values, history, converged):
    system, (height, width) = field.system, field.plane.shape
    # Con Fourier la medida relativa se obtiene aquí. Los iterativos ya la entregan.
    error = residual(system, values)
    if not history:
        scale = _rms(system.data, [0.0] * len(values)) or 1.0
        history = (_rms(error, [0.0] * len(error)) / scale,)
    gaps = [abs(a - b) for a, b in zip(values, field.reference, strict=True)]
    peak = max(gaps)
    target = system.data if field.clean is None else _flat(field.clean)
    image, gap_view, change_view = (np.empty((height, width), dtype=np.uint8) for _ in range(3))
    for y in range(height):
        row = range(y * width, (y + 1) * width)
        image[y] = [min(255, max(0, round_sample(values[i]))) for i in row]
        gap_view[y] = [int(255 * gaps[i] / peak + 0.5) if peak else 0 for i in row]
        change_view[y] = [min(255, round_sample(4 * abs(values[i] - target[i]))) for i in row]
    return Estimate(tuple(values), tuple(history), converged, tuple(error), energy(system, values),
                    _rms(values, field.reference), peak,
                    None if field.clean is None else _rms(values, target),
                    image, gap_view, change_view)


def detect(field, start, tolerance, limit, *, cancelled=None) -> Detection:
    """Repite solo los métodos iterativos al cambiar el inicio o la parada."""
    if start == "zero":
        initial = [0.0] * len(field.system.data)
    elif start == "data":
        initial = field.system.data
    else:
        raise ValueError("Inicio desconocido.")
    estimates = {}
    for name, method in (("seidel", gauss_seidel), ("conjugate", conjugate_gradient)):
        run = method(field.system, initial, tolerance, limit, cancelled=cancelled)
        estimates[name] = _estimate(field, *run)
    estimates["fourier"] = _estimate(field, field.reference, (), True)
    noisy = None if field.clean is None else _rms(field.system.data, _flat(field.clean))
    return Detection(estimates, noisy)
