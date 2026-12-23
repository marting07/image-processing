"""Prácticas 7.9 y 7.10 sobre un plano de la entrada activa."""

from concurrent.futures import CancelledError
from math import sqrt
from typing import NamedTuple

import numpy as np

from image_processing.operations.color import extract_channel, to_grayscale
from image_processing.operations.median import compare_filters, impulse_noise
from image_processing.operations.morphology import morphology
from image_processing.operations.point import threshold


class MedianStudy(NamedTuple):
    plane: np.ndarray
    noisy: np.ndarray
    median: np.ndarray
    mean: np.ndarray
    mean_view: np.ndarray
    salt: int
    pepper: int
    noisy_rmse: float
    median_rmse: float
    mean_rmse: float


class BinaryStudy(NamedTuple):
    plane: np.ndarray
    mask: np.ndarray
    intermediate: np.ndarray | None
    result: np.ndarray
    changes: np.ndarray
    before: int
    after: int
    changed: int


def _plane(image, channel, cancelled):
    if channel == "gray":
        return to_grayscale(image, cancelled=cancelled)
    return extract_channel(image, ("r", "g", "b").index(channel))


def _rows(plane, cancelled):
    for y in range(plane.shape[0]):
        if cancelled is not None and cancelled():
            raise CancelledError
        yield y


def median_study(image, channel, size, probability, seed, *, cancelled=None):
    """Mide el error de la media antes de redondearla para la vista y la cadena."""
    plane = _plane(image, channel, cancelled)
    noise = impulse_noise(plane, probability, seed, cancelled=cancelled)
    output = compare_filters(noise.image, size, cancelled=cancelled)
    view = np.empty(plane.shape, dtype=np.uint8)
    noisy_error = median_error = mean_error = 0.0
    for y in _rows(plane, cancelled):
        for x in range(plane.shape[1]):
            original = int(plane[y, x])
            mean = float(output.mean[y, x])
            noisy_error += (int(noise.image[y, x]) - original)**2
            median_error += (int(output.median[y, x]) - original)**2
            mean_error += (mean - original)**2
            view[y, x] = int(mean + .5)
    return MedianStudy(plane, noise.image, output.median, output.mean, view,
                       noise.salt, noise.pepper, sqrt(noisy_error / plane.size),
                       sqrt(median_error / plane.size), sqrt(mean_error / plane.size))


def binary_study(image, channel, size, level, operation, shape, *, cancelled=None):
    """Compara la salida con la máscara umbralizada de la entrada, píxel a píxel."""
    plane = _plane(image, channel, cancelled)
    mask = threshold(plane, level, cancelled=cancelled)
    output = morphology(mask, operation, shape, size, cancelled=cancelled)
    changes = np.empty(plane.shape, dtype=np.uint8)
    before = after = changed = 0
    for y in _rows(plane, cancelled):
        for x in range(plane.shape[1]):
            a, b = int(mask[y, x]), int(output.image[y, x])
            before += a == 255
            after += b == 255
            changed += a != b
            changes[y, x] = abs(a - b)
    return BinaryStudy(plane, mask, output.intermediate, output.image, changes,
                       before, after, changed)
