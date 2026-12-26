"""Práctica 18A. Clases por histograma medidas con una escena de regiones conocidas."""

from concurrent.futures import CancelledError
from typing import NamedTuple

import numpy as np

from image_processing.lab.segmentation import PALETTE, SEED, SIDE, with_noise
from image_processing.operations.color import extract_channel, to_grayscale
from image_processing.operations.geometry import round_sample
from image_processing.operations.histogram import histogram
from image_processing.operations.histogram_classes import (
    MAX_CLASSES, Class, Mixture, Valleys, best_mixture, bic, mixture_table, partition,
    threshold_table, valleys,
)


# Fondo, disco con anillo, rectángulo y cuadrados.
TONES = (60, 110, 150, 200)
RIGHT, WRONG = (52, 66, 84), (255, 119, 140)


class Field(NamedTuple):
    """truth guarda la clase de cada píxel de la escena y real, sus parámetros."""

    plane: np.ndarray
    counts: tuple[int, ...]
    truth: np.ndarray | None
    real: tuple[Class, ...] | None


class Estimate(NamedTuple):
    """scores contiene el IoU de cada clase conocida. table lleva cada nivel a su clase.

    Un método que mira a los vecinos no tiene table.
    """

    classes: tuple[Class, ...]
    table: tuple[int, ...] | None
    class_view: np.ndarray
    detail_view: np.ndarray
    scores: tuple[float, ...] | None
    wrong: int | None


class Detection(NamedTuple):
    """criteria contiene el BIC de cada número de clases que admite el histograma."""

    estimates: dict[str, Estimate]
    valleys: Valleys
    fit: Mixture
    separability: float
    doubt: tuple[float, ...]
    doubt_view: np.ndarray
    criteria: tuple[float, ...]


def scan_rows(height, cancelled):
    for y in range(height):
        if cancelled is not None and cancelled():
            raise CancelledError
        yield y


def _kind(x, y):
    """Las figuras de la 13A repartidas en tres clases."""
    if (x - 64)**2 + (y - 64)**2 <= 34**2 or 18**2 <= (x - 64)**2 + (y - 184)**2 <= 36**2:
        return 1
    if 140 <= x < 226 and 40 <= y < 88:
        return 2
    return 3 if (148 <= x < 180 and 148 <= y < 180 or 180 <= x < 212 and 180 <= y < 212) else 0


def regions(noise, spread, *, cancelled=None):
    """Escena de cuatro clases. El ruido del fondo es spread veces el de las figuras."""
    clean = np.empty((SIDE, SIDE), dtype=np.uint8)
    truth = np.empty((SIDE, SIDE), dtype=np.uint8)
    for y in scan_rows(SIDE, cancelled):
        for x in range(SIDE):
            truth[y, x] = kind = _kind(x, y)
            clean[y, x] = TONES[kind]
    figures = with_noise(clean, noise, cancelled=cancelled)
    ground = with_noise(clean, noise * spread, seed=SEED + 1, cancelled=cancelled)
    plane = np.empty((SIDE, SIDE), dtype=np.uint8)
    sizes = [0] * len(TONES)
    for y in scan_rows(SIDE, cancelled):
        for x in range(SIDE):
            kind = int(truth[y, x])
            sizes[kind] += 1
            plane[y, x] = figures[y, x] if kind else ground[y, x]
    # El redondeo a enteros añade una varianza de 1/12.
    real = tuple(Class(size / SIDE**2, tone, ((noise * (spread if k == 0 else 1))**2 + 1 / 12)**.5)
                 for k, (size, tone) in enumerate(zip(sizes, TONES)))
    return plane, truth, real


def prepare(image, channel, scene, noise, spread, *, cancelled=None) -> Field:
    truth = real = None
    if scene == "figures":
        plane, truth, real = regions(noise, spread, cancelled=cancelled)
    elif scene != "image":
        raise ValueError("Escena desconocida.")
    elif channel == "gray":
        plane = to_grayscale(image, cancelled=cancelled)
    else:
        plane = extract_channel(image, ("r", "g", "b").index(channel))
    return Field(plane, histogram(plane, cancelled=cancelled)[0], truth, real)


def pair_classes(joint):
    """Empareja cada clase conocida con una estimada, primero las de mayor IoU.

    joint[i][j] cuenta los píxeles de la clase conocida i asignados a la estimada j.
    Devuelve la pareja de cada clase conocida, o None, y su IoU.
    """
    rows = [sum(row) for row in joint]
    columns = [sum(column) for column in zip(*joint)]
    options = sorted(((joint[i][j] / (rows[i] + columns[j] - joint[i][j]), i, j)
                      for i in range(len(rows)) for j in range(len(columns)) if joint[i][j]),
                     key=lambda o: (-o[0], o[1], o[2]))
    partners, scores = [None] * len(rows), [0.0] * len(rows)
    for score, i, j in options:
        if partners[i] is None and j not in partners:
            partners[i], scores[i] = j, score
    return tuple(partners), tuple(scores)


def measure(field, classes, labels, table=None, *, cancelled=None) -> Estimate:
    """Colorea y mide una clase por píxel. labels recorre el plano por filas."""
    height, width = field.plane.shape
    class_view = np.empty((height, width, 3), dtype=np.uint8)
    detail_view = np.empty((height, width, 3), dtype=np.uint8)
    partners = scores = wrong = None
    if field.truth is not None:
        joint = [[0] * len(classes) for _ in field.real]
        for y in scan_rows(height, cancelled):
            for x in range(width):
                joint[int(field.truth[y, x])][labels[y * width + x]] += 1
        partners, scores = pair_classes(joint)
        wrong = height * width - sum(joint[i][j] for i, j in enumerate(partners) if j is not None)
    tones = [round_sample(c.mean) for c in classes]
    for y in scan_rows(height, cancelled):
        for x in range(width):
            kind = labels[y * width + x]
            class_view[y, x] = PALETTE[kind]
            if partners is None:
                # Sin escena conocida se muestra la imagen con un tono por clase.
                detail_view[y, x] = tones[kind]
            else:
                detail_view[y, x] = RIGHT if partners[int(field.truth[y, x])] == kind else WRONG
    return Estimate(tuple(classes), table, class_view, detail_view, scores, wrong)


def _estimate(field, classes, table, cancelled) -> Estimate:
    labels = [table[v] for row in field.plane.tolist() for v in row]
    return measure(field, classes, labels, tuple(table), cancelled=cancelled)


def relabel(classes, table):
    """Ordena las clases por su media para que el color no dependa del ajuste."""
    order = sorted(range(len(classes)), key=lambda k: classes[k].mean)
    return tuple(classes[k] for k in order), tuple(order.index(k) for k in table)


def detect(field, size, limit, *, cancelled=None) -> Detection:
    """Reparte los niveles en size clases. En la escena añade los parámetros verdaderos."""
    base = partition(field.counts, size)
    modes = valleys(field.counts, size, cancelled=cancelled)
    fit = best_mixture(field.counts, size, limit=limit, cancelled=cancelled)
    table, doubt = mixture_table(fit.classes)
    estimates = {
        "valleys": _estimate(field, modes.classes, threshold_table(modes.thresholds), cancelled),
        "otsu": _estimate(field, base.classes, threshold_table(base.thresholds), cancelled),
        "mixture": _estimate(field, *relabel(fit.classes, table), cancelled),
    }
    if field.real is not None:
        # Ninguna regla que solo mire el nivel acierta más píxeles en promedio.
        estimates["ideal"] = _estimate(field, field.real, mixture_table(field.real)[0], cancelled)
    samples, levels = sum(field.counts), sum(count > 0 for count in field.counts)
    criteria = []
    for k in range(1, min(MAX_CLASSES, levels) + 1):
        other = fit if k == size else best_mixture(field.counts, k, limit=limit,
                                                   cancelled=cancelled)
        criteria.append(bic(other.history[-1], k, samples))
    height, width = field.plane.shape
    doubt_view = np.empty((height, width), dtype=np.uint8)
    shades = [round_sample(255 * min(1.0, 2 * v)) for v in doubt]
    for y in scan_rows(height, cancelled):
        for x in range(width):
            doubt_view[y, x] = shades[int(field.plane[y, x])]
    return Detection(estimates, modes, fit, base.separability, doubt, doubt_view, tuple(criteria))
