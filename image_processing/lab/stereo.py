"""Correspondencias rectificadas y medición independiente con un par simulado."""

from concurrent.futures import CancelledError
from dataclasses import dataclass

import numpy as np

from image_processing.lab.pairs import region
from image_processing.operations.color import to_grayscale
from image_processing.operations.disparity import Matches, match
from image_processing.operations.stereo_pair import simulate


@dataclass(frozen=True)
class Pair:
    left: np.ndarray
    right: np.ndarray
    truth: np.ndarray | None


@dataclass(frozen=True)
class Search:
    size: int = 7
    maximum: int = 16
    metric: str = "sad"


@dataclass(frozen=True)
class Analysis:
    matches: Matches
    view: np.ndarray
    expected: np.ndarray | None
    limit: int
    counts: tuple[int, ...]
    evaluated: int
    visible: int
    mae: float | None


def prepare(image, right, scene, shift, *, cancelled=None):
    left = to_grayscale(region(image), cancelled=cancelled)
    if right is not None:
        other = to_grayscale(region(right), cancelled=cancelled)
        if image.shape[:2] != right.shape[:2]:
            raise ValueError("Las dos imágenes deben tener el mismo ancho y alto.")
        return Pair(left, other, None)
    simulated = simulate(left, scene, shift, cancelled=cancelled)
    return Pair(left, simulated.right, simulated.truth)


def _level(value, limit):
    # El nivel 0 identifica los huecos. Una disparidad válida de 0 usa el nivel 1.
    return 0 if value < 0 else 1 + (254 * min(value, limit) + limit // 2) // limit


def analyze(pair, search, *, cancelled=None):
    result = match(pair.left, pair.right, size=search.size, maximum=search.maximum,
                   metric=search.metric, cancelled=cancelled)
    truth = pair.truth
    limit = search.maximum
    view = np.empty(pair.left.shape, dtype=np.uint8)
    expected = None
    if truth is not None:
        expected = np.empty_like(view)
    counts = [0] * 4
    evaluated = visible = error = 0
    h, w = pair.left.shape
    for y in range(h):
        if cancelled is not None and cancelled():
            raise CancelledError
        for x in range(w):
            d = int(result.disparity[y, x])
            counts[int(result.status[y, x])] += 1
            view[y, x] = _level(d, limit)
            if truth is not None:
                known = int(truth[y, x])
                expected[y, x] = _level(known, limit)
                if known >= 0:
                    visible += 1
                    if d >= 0:
                        evaluated += 1
                        error += abs(d - known)
    return Analysis(result, view, expected, limit, tuple(counts), evaluated, visible,
                    error / evaluated if evaluated else None)
