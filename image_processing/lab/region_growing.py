"""Práctica 13B. Regiones desde semillas sobre el plano elegido en 13A."""

from concurrent.futures import CancelledError
from typing import NamedTuple

import numpy as np

from image_processing.lab.segmentation import PALETTE, label_views
from image_processing.operations.median import compare_filters
from image_processing.operations.overlap import Overlap, overlap
from image_processing.operations.region_growing import Growth, grow_regions


MAX_SEEDS = len(PALETTE)
# Una por figura conocida. El anillo se marca en su parte superior.
SHAPE_SEEDS = ((64, 64), (182, 64), (64, 158), (164, 164), (196, 196))


class GrowthStudy(NamedTuple):
    """working es el plano tras la mediana. Los niveles se comparan sobre él."""

    working: np.ndarray
    growth: Growth
    mask: np.ndarray
    region_view: np.ndarray
    step_view: np.ndarray
    detail_view: np.ndarray
    last_step: int
    score: Overlap | None


def study(plane, expected, working, size, seeds, criterion, tolerance, connectivity,
          *, cancelled=None) -> GrowthStudy:
    """working None solicita la mediana. Si ya se calculó, se reutiliza."""
    if len(seeds) > MAX_SEEDS:
        raise ValueError(f"Se admiten hasta {MAX_SEEDS} semillas.")
    if working is None:
        working = plane if size == 1 else compare_filters(plane, size, cancelled=cancelled).median
    growth = grow_regions(working, seeds, criterion, tolerance, connectivity, cancelled=cancelled)
    mask, region_view, detail_view = label_views(plane, growth.labels, expected, cancelled=cancelled)

    steps = memoryview(growth.steps)
    height, width = plane.shape
    last = 0
    for y in range(height):
        for x in range(width):
            last = max(last, steps[y, x])
    step_view = np.zeros(plane.shape, dtype=np.uint8)
    for y in range(height):
        if cancelled is not None and cancelled():
            raise CancelledError
        for x in range(width):
            if steps[y, x] >= 0:
                # La semilla queda blanca. El último paso conserva el nivel 55.
                step_view[y, x] = 255 - (200 * steps[y, x] // last if last else 0)
    score = None if expected is None else overlap(mask, expected, cancelled=cancelled)
    return GrowthStudy(working, growth, mask, region_view, step_view, detail_view, last, score)
