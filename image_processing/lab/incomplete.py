"""Práctica 15B. Membrana con píxeles perdidos."""

from math import sqrt
from random import Random
from typing import NamedTuple

import numpy as np

from image_processing.lab.corners import figures
from image_processing.operations.color import extract_channel, to_grayscale
from image_processing.operations.geometry import round_sample
from image_processing.operations.membrane import Energy
from image_processing.operations.regularization import (
    System, build_system, conjugate_gradient, energy, fourier_solution, gauss_seidel, residual,
)


SEED = 15
# Periodo de la rejilla de huecos cuadrados.
TILE = 64
LOST = (255, 119, 140)
METHODS = ("seidel", "conjugate", "fourier")


class Field(NamedTuple):
    """clean es la imagen antes del ruido y de la pérdida. mask vale 255 donde hay dato."""

    plane: np.ndarray
    clean: np.ndarray
    mask: np.ndarray
    observed_view: np.ndarray
    system: System
    lost: int


class Estimate(NamedTuple):
    """rmse_lost y rmse_kept separan los píxeles perdidos de los observados."""

    values: tuple[float, ...]
    history: tuple[float, ...] | None
    converged: bool
    residual: tuple[float, ...]
    energy: Energy
    rmse_lost: float | None
    rmse_kept: float
    image: np.ndarray
    error_view: np.ndarray


class Detection(NamedTuple):
    """mean_error es el RMSE en los perdidos al rellenarlos con la media de los datos."""

    estimates: dict[str, Estimate]
    mean: float
    mean_error: float | None


def loss_mask(shape, kind, fraction):
    """Pérdida independiente por píxel o huecos cuadrados que ocupan esa fracción de cada celda."""
    if not 0 <= fraction < 1:
        raise ValueError("La fracción perdida debe estar entre 0 y 1, sin llegar a 1.")
    height, width = shape
    mask = np.empty(shape, dtype=np.uint8)
    if kind == "random":
        draw = Random(SEED).random
        for y in range(height):
            mask[y] = [0 if draw() < fraction else 255 for _ in range(width)]
    elif kind == "blocks":
        side = int(TILE * sqrt(fraction) + 0.5)
        first = (TILE - side) // 2
        inside = [first <= k % TILE < first + side for k in range(max(height, width))]
        for y in range(height):
            mask[y] = [0 if inside[y] and inside[x] else 255 for x in range(width)]
    else:
        raise ValueError("Tipo de pérdida desconocido.")
    return mask


def prepare(image, channel, scene, noise, kind, fraction, weight, *, cancelled=None) -> Field:
    """Quita píxeles a la imagen, que sirve después para medir el error."""
    if scene == "figures":
        plane = figures(noise, cancelled=cancelled)[0]
        clean = plane if noise == 0 else figures(0, cancelled=cancelled)[0]
    elif scene != "image":
        raise ValueError("Escena desconocida.")
    else:
        plane = (to_grayscale(image, cancelled=cancelled) if channel == "gray"
                 else extract_channel(image, ("r", "g", "b").index(channel)))
        clean = plane
    mask = loss_mask(plane.shape, kind, fraction)
    system = build_system(plane, weight, False, mask)
    height, width = plane.shape
    view = np.empty((height, width, 3), dtype=np.uint8)
    for y in range(height):
        view[y] = [(v, v, v) if m else LOST
                   for v, m in zip(plane[y].tolist(), mask[y].tolist(), strict=True)]
    return Field(plane, clean, mask, view, system, len(system.present) - sum(system.present))


def _errors(field, values):
    """RMSE en los píxeles perdidos y en los observados."""
    totals, counts = [0.0, 0.0], [0, 0]
    target = (float(v) for row in field.clean.tolist() for v in row)
    for f, t, m in zip(values, target, field.system.present, strict=True):
        totals[m] += (f - t) ** 2
        counts[m] += 1
    return tuple(sqrt(total / n) if n else None for total, n in zip(totals, counts, strict=True))


def _estimate(field, values, history, converged):
    height, width = field.plane.shape
    image, view = (np.empty((height, width), dtype=np.uint8) for _ in range(2))
    for y in range(height):
        row = values[y * width:(y + 1) * width]
        image[y] = [min(255, max(0, round_sample(f))) for f in row]
        view[y] = [min(255, round_sample(4 * abs(f - t)))
                   for f, t in zip(row, field.clean[y].tolist(), strict=True)]
    lost, kept = _errors(field, values)
    return Estimate(tuple(values), history, converged, tuple(residual(field.system, values)),
                    energy(field.system, values), lost, kept, image, view)


def detect(field, start, tolerance, limit, *, cancelled=None) -> Detection:
    """Compara los iterativos con Fourier, que trata los perdidos como ceros."""
    system = field.system
    mean = sum(system.data) / sum(system.present)
    if start not in ("zero", "mean"):
        raise ValueError("Inicio desconocido.")
    initial = [0.0 if start == "zero" else mean] * len(system.data)
    estimates = {}
    for name, method in (("seidel", gauss_seidel), ("conjugate", conjugate_gradient)):
        run = method(system, initial, tolerance, limit, cancelled=cancelled)
        estimates[name] = _estimate(field, *run)
    height, width = field.plane.shape
    filled = np.empty((height, width), dtype=np.uint8)
    for y in range(height):
        filled[y] = [v if m else 0
                     for v, m in zip(field.plane[y].tolist(), field.mask[y].tolist(), strict=True)]
    values = fourier_solution(filled, system.weight, False, cancelled=cancelled)
    estimates["fourier"] = _estimate(field, values, None, False)
    return Detection(estimates, mean, _errors(field, [mean] * len(system.data))[0])
