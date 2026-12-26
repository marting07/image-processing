"""Práctica 18C. Unión de regiones comparada con el histograma y el corte mínimo."""

from typing import NamedTuple

import numpy as np

from image_processing.lab import graph_cut
from image_processing.lab import histogram_classes as classes
from image_processing.operations.geometry import round_sample
from image_processing.operations.histogram_classes import partition, threshold_table
from image_processing.operations.region_merging import Merging, merge_edges, merge_energy


METHODS = ("energy", "edges", "cut", "alone")
# Peso de la frontera en la referencia de 18B.
WEIGHT = 2
BORDER = (255, 176, 87)


class Result(NamedTuple):
    """regions numera las zonas conexas y labels da la clase de cada píxel."""

    estimate: classes.Estimate
    labels: tuple[int, ...]
    regions: tuple[int, ...]
    sizes: tuple[int, ...]
    means: tuple[float, ...]
    small: int
    region_view: np.ndarray


class Field(NamedTuple):
    """references guarda los resultados de 18A y 18B. known cuenta las regiones de la escena."""

    base: classes.Field
    size: int
    references: dict[str, Result]
    known: int | None

    @property
    def plane(self):
        return self.base.plane


class Detection(NamedTuple):
    estimates: dict[str, Result]


def _region_view(field, regions, means, cancelled):
    """Cada región con su media y una línea donde cambia la región a la derecha o abajo."""
    height, width = field.plane.shape
    view = np.empty((height, width, 3), dtype=np.uint8)
    tones = [round_sample(mean) for mean in means]
    for y in classes.scan_rows(height, cancelled):
        for x in range(width):
            p = y * width + x
            region = regions[p]
            edge = (x + 1 < width and regions[p + 1] != region
                    or y + 1 < height and regions[p + width] != region)
            view[y, x] = BORDER if edge else tones[region]
    return view


def _connected(labels, width, cancelled) -> Merging:
    """Zonas conexas de una misma clase. Con escala 0 solo se unen los valores iguales."""
    return merge_edges(labels, width, 0, cancelled=cancelled)


def _reference(field, result, cancelled) -> Result:
    zones = _connected(result.labels, field.plane.shape[1], cancelled)
    totals = [0] * len(zones.sizes)
    for region, value in zip(zones.labels, (v for row in field.plane.tolist() for v in row)):
        totals[region] += value
    means = tuple(total / n for total, n in zip(totals, zones.sizes))
    return Result(result.estimate, result.labels, zones.labels, zones.sizes, means, 0,
                  _region_view(field, zones.labels, means, cancelled))


def prepare(image, channel, scene, noise, spread, size, *, cancelled=None) -> Field:
    base = classes.prepare(image, channel, scene, noise, spread, cancelled=cancelled)
    found = graph_cut.detect(base, size, "mixture", WEIGHT, 0, 4, cancelled=cancelled).estimates
    known = None
    if base.truth is not None:
        truth = [v for row in base.truth.tolist() for v in row]
        known = len(_connected(truth, base.plane.shape[1], cancelled).sizes)
    return Field(base, size, {name: _reference(base, found[name], cancelled)
                              for name in ("cut", "alone")}, known)


def classify(merging: Merging, size: int):
    """Agrupa las regiones por su media con el Otsu multiclase, pesadas por su tamaño.

    Devuelve las clases y la de cada región. Hay menos de size si faltan medias distintas.
    """
    levels = [round_sample(mean) for mean in merging.means]
    counts = [0] * 256
    for level, n in zip(levels, merging.sizes):
        counts[level] += n
    found = partition(counts, min(size, sum(count > 0 for count in counts)))
    table = threshold_table(found.thresholds)
    return found.classes, tuple(table[level] for level in levels)


def detect(field: Field, strength, scale, minimum, *, cancelled=None) -> Detection:
    """strength es λ de la energía. scale y minimum son k y el tamaño mínimo por aristas."""
    base = field.base
    width = base.plane.shape[1]
    values = [v for row in base.plane.tolist() for v in row]
    found = {"energy": merge_energy(values, width, strength, cancelled=cancelled),
             "edges": merge_edges(values, width, scale, minimum, cancelled=cancelled)}
    estimates = {}
    for name, merging in found.items():
        groups, kinds = classify(merging, field.size)
        labels = tuple(kinds[region] for region in merging.labels)
        estimates[name] = Result(
            classes.measure(base, groups, labels, cancelled=cancelled), labels, merging.labels,
            merging.sizes, merging.means, merging.small,
            _region_view(base, merging.labels, merging.means, cancelled))
    return Detection(estimates | field.references)
