"""Experimento de Wiener con observación fija y referencia solo para medir."""

from math import inf, log10
from typing import NamedTuple

import numpy as np

from image_processing.operations.degradation import degrade
from image_processing.operations.fourier import _check, transform2d
from image_processing.operations.geometry import round_sample
from image_processing.operations.spectrum import reconstruction
from image_processing.operations.wiener import laplacian_response, restore_spectrum


class Evaluation(NamedTuple):
    image: np.ndarray
    error: np.ndarray
    maximum: float
    rmse: float
    psnr: float


class Experiment(NamedTuple):
    original: np.ndarray
    observed: np.ndarray
    transfer: np.ndarray
    spectrum: np.ndarray
    baseline: Evaluation
    method: str


class Result(NamedTuple):
    restored: np.ndarray
    evaluation: Evaluation
    gain: np.ndarray
    blocked: int
    gain_max: float
    frequency_maps: tuple[np.ndarray, ...]
    penalty: np.ndarray | None


def _evaluate(original, values, cancelled):
    image, maximum, rmse = reconstruction(values, original, cancelled=cancelled)
    error = np.empty(original.shape, dtype=np.uint8)
    for y, row in enumerate(original):
        _check(cancelled)
        for x, value in enumerate(row):
            delta = abs(complex(values[y, x]) - int(value))
            error[y, x] = min(255, round_sample(4 * delta))
    return Evaluation(image, error, maximum, rmse, 20 * log10(255/rmse) if rmse else inf)


def prepare(plane, method, kind, size, sigma, seed=76, *, cancelled=None):
    """Simula y = h * x + ruido. La DFT recibe niveles sin recortar."""
    data = degrade(plane, kind, size, sigma, seed, cancelled=cancelled)
    observed = np.array(data.observed, dtype=np.complex128)
    spectrum = transform2d(observed, method, cancelled=cancelled)
    baseline = _evaluate(plane, observed, cancelled)
    return Experiment(plane.copy(), data.observed, data.transfer, spectrum, baseline, method)


def _maps(transfer, penalty, gain, cancelled):
    """Mapas centrados de |H|, |L| y |G|. Los valores originales mantienen el signo."""
    maximum = 0.0
    for row in gain:
        _check(cancelled)
        for z in row:
            maximum = max(maximum, abs(complex(z)))
    h, w = gain.shape
    blur, operator, inverse = (np.empty(gain.shape, dtype=np.uint8) for _ in range(3))
    for y in range(h):
        _check(cancelled)
        v = (y + h//2) % h
        for x in range(w):
            u = (x + w//2) % w
            blur[v, u] = min(255, round_sample(255 * abs(float(transfer[y, x]))))
            operator[v, u] = 255 if penalty is None else round_sample(255 * penalty[y, x]/8)
            level = abs(complex(gain[y, x])) / maximum if maximum else 0
            inverse[v, u] = round_sample(255 * level)
    return (blur, operator, inverse), maximum


def restore(experiment, strength, regularizer, *, cancelled=None):
    """Solo Y, H y la penalización intervienen en la estimación."""
    if regularizer not in ("constant", "laplacian"):
        raise ValueError("Regularización desconocida.")
    penalty = None
    if regularizer == "laplacian":
        penalty = laplacian_response(experiment.transfer.shape, cancelled=cancelled)
    result = restore_spectrum(experiment.spectrum, experiment.transfer, strength,
                              penalty=penalty, cancelled=cancelled)
    restored = transform2d(result.spectrum, experiment.method, inverse=True, cancelled=cancelled)
    evaluation = _evaluate(experiment.original, restored, cancelled)
    maps, peak = _maps(experiment.transfer, penalty, result.gain, cancelled)
    return Result(restored, evaluation, result.gain, result.blocked, peak, maps, penalty)
