"""Práctica 13A. Umbral, regiones conectadas y comparación con una escena conocida."""

from concurrent.futures import CancelledError
from typing import NamedTuple

import numpy as np

from image_processing.operations.color import extract_channel, to_grayscale
from image_processing.operations.components import Components, connected_components, keep_large
from image_processing.operations.degradation import degrade
from image_processing.operations.histogram import histogram
from image_processing.operations.otsu import OtsuResult, otsu
from image_processing.operations.overlap import Overlap, overlap
from image_processing.operations.point import negative, threshold


SIDE = 256
BACKGROUND, OBJECT = 80, 160
SEED = 13
# Tonos claros sobre fondo oscuro. Se repiten a partir de la undécima región.
PALETTE = (
    (101, 227, 204), (255, 176, 87), (130, 170, 255), (255, 119, 140), (212, 226, 98),
    (201, 143, 255), (92, 200, 255), (255, 214, 224), (150, 214, 130), (224, 180, 140),
)
EMPTY = (24, 32, 43)
COMMON, EXTRA, MISSING = (228, 235, 245), (255, 160, 60), (90, 150, 255)


class Study(NamedTuple):
    """components y mask contienen solo las regiones que alcanzan el área mínima."""

    plane: np.ndarray
    counts: tuple[int, ...]
    otsu: OtsuResult | None
    level: int
    threshold_mask: np.ndarray
    mask: np.ndarray
    components: Components
    found: int
    region_view: np.ndarray
    detail_view: np.ndarray
    expected: np.ndarray | None
    score: Overlap | None


def scan_rows(height, cancelled):
    for y in range(height):
        if cancelled is not None and cancelled():
            raise CancelledError
        yield y


def _inside(x, y):
    """Disco, rectángulo, anillo y dos cuadrados que solo comparten una esquina."""
    return ((x - 64)**2 + (y - 64)**2 <= 34**2
            or 140 <= x < 226 and 40 <= y < 88
            or 18**2 <= (x - 64)**2 + (y - 184)**2 <= 36**2
            or 148 <= x < 180 and 148 <= y < 180
            or 180 <= x < 212 and 180 <= y < 212)


def with_noise(clean, noise, *, seed=SEED, cancelled=None):
    """Suma ruido gaussiano reproducible y vuelve a cuantizar a uint8."""
    if noise == 0:
        return clean
    # Un núcleo de 1 × 1 conserva el plano y deja solo el ruido gaussiano.
    observed = degrade(clean, "mean", 1, noise, seed, cancelled=cancelled).observed
    plane = np.empty(clean.shape, dtype=np.uint8)
    for y in scan_rows(clean.shape[0], cancelled):
        for x in range(clean.shape[1]):
            plane[y, x] = min(255, max(0, int(observed[y, x] + .5)))
    return plane


def shapes(noise, slope, *, cancelled=None):
    """Devuelve el plano uint8 y su máscara. slope es el cambio de luz de lado a lado."""
    if type(slope) is not int:
        raise TypeError("El cambio de iluminación debe ser un entero.")
    if not 0 <= slope <= 150:
        raise ValueError("El cambio de iluminación debe estar entre 0 y 150 niveles.")
    clean = np.empty((SIDE, SIDE), dtype=np.uint8)
    expected = np.empty((SIDE, SIDE), dtype=np.uint8)
    for y in scan_rows(SIDE, cancelled):
        for x in range(SIDE):
            inside = _inside(x, y)
            light = slope * (2 * x - SIDE + 1) / (2 * (SIDE - 1))
            clean[y, x] = int((OBJECT if inside else BACKGROUND) + light + .5)
            expected[y, x] = 255 if inside else 0
    return with_noise(clean, noise, cancelled=cancelled), expected


def source_plane(image, channel, cancelled):
    if channel == "gray":
        return to_grayscale(image, cancelled=cancelled)
    return extract_channel(image, ("r", "g", "b").index(channel))


def label_views(plane, labels, expected, *, cancelled=None):
    """Máscara, color por región y detalle. expected None aísla el objeto en gris."""
    mask = np.empty(plane.shape, dtype=np.uint8)
    region_view = np.empty((*plane.shape, 3), dtype=np.uint8)
    detail_view = np.empty((*plane.shape, 3), dtype=np.uint8)
    for y in scan_rows(plane.shape[0], cancelled):
        for x in range(plane.shape[1]):
            label = int(labels[y, x])
            mask[y, x] = 255 if label else 0
            region_view[y, x] = PALETTE[(label - 1) % len(PALETTE)] if label else EMPTY
            if expected is None:
                detail_view[y, x] = int(plane[y, x]) if label else EMPTY
            elif expected[y, x]:
                detail_view[y, x] = COMMON if label else MISSING
            else:
                detail_view[y, x] = EXTRA if label else EMPTY
    return mask, region_view, detail_view


def study(image, channel, scene, noise, slope, level, dark, connectivity, minimum,
          *, cancelled=None) -> Study:
    """Segmenta la entrada o la escena de figuras. level None solicita Otsu."""
    if scene == "image":
        plane, expected = source_plane(image, channel, cancelled), None
    elif scene == "shapes":
        plane, expected = shapes(noise, slope, cancelled=cancelled)
    else:
        raise ValueError("Escena desconocida.")

    counts = histogram(plane, cancelled=cancelled)[0]
    automatic = otsu(counts)
    if level is None:
        if automatic is None:
            raise ValueError("La entrada tiene un solo nivel de gris. Otsu necesita al menos dos. "
                             "Elige el umbral manual.")
        level = automatic.level
    binary = threshold(plane, level, cancelled=cancelled)
    if dark:
        binary = negative(binary, cancelled=cancelled)
    found = connected_components(binary, connectivity, cancelled=cancelled)
    kept = keep_large(found, minimum, cancelled=cancelled)

    mask, region_view, detail_view = label_views(plane, kept.labels, expected, cancelled=cancelled)
    score = None if expected is None else overlap(mask, expected, cancelled=cancelled)
    return Study(plane, counts, automatic, level, binary, mask, kept, len(found.regions),
                 region_view, detail_view, expected, score)
