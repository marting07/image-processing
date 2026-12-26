"""Práctica 19B. Rechazo de figuras que no pertenecen a ninguna clase entrenada."""

from math import inf
from typing import NamedTuple

import numpy as np

from image_processing.lab import shape_recognition as shapes
from image_processing.lab.segmentation import PALETTE
from image_processing.operations.nearest_class import (
    acceptance_limit, distances, nearest, neighbors, train,
)


# Posiciones de Shape que usa cada conjunto.
SETS = {"box": (3, 4, 5, 6), "invariant": (3, 4, 5)}
METHODS = ("neighbors", "centers")
NAMES = (*shapes.KINDS, *shapes.STRANGE)
REJECTED = len(shapes.KINDS)
GRAY = (120, 134, 154)
STEPS = 100


class Field(NamedTuple):
    """shown reúne la prueba y las desconocidas, o es la imagen propia."""

    sheets: dict[str, shapes.Sheet]
    shown: shapes.Sheet

    @property
    def plane(self):
        return self.shown.plane


class Estimate(NamedTuple):
    """found usa REJECTED para las figuras rechazadas y None para las que no tienen región.

    correct cuenta las conocidas con su clase, lost las conocidas rechazadas y refused las
    desconocidas rechazadas. rates contiene el umbral, la fracción de conocidas rechazadas y
    la de desconocidas aceptadas. table tiene una fila por nombre y rechazos al final.
    """

    limit: float
    kinds: tuple[int | None, ...]
    distances: tuple[float, ...]
    found: tuple[int | None, ...]
    correct: int
    lost: int
    refused: int
    rates: tuple[tuple[float, float, float], ...]
    table: tuple[tuple[int, ...], ...]
    view: np.ndarray


class Detection(NamedTuple):
    estimates: dict[str, Estimate]


def _stack(first, second):
    """Coloca una hoja debajo de otra y corrige etiquetas y posiciones."""
    height, extra = first.plane.shape[0], int(first.labels.max())
    labels = second.labels.copy()
    for y, row in enumerate(second.labels.tolist()):
        for x, label in enumerate(row):
            if label:
                labels[y, x] = label + extra
    moved = tuple(f if f.region is None else f._replace(region=f.region._replace(
        label=f.region.label + extra, top=f.region.top + height,
        bottom=f.region.bottom + height, y=f.region.y + height)) for f in second.figures)
    return shapes.Sheet(np.vstack((first.plane, second.plane)), np.vstack((first.labels, labels)),
                        first.figures + moved)


def prepare(image, channel, scene, noise, turn, growth, *, cancelled=None) -> Field:
    base = shapes.prepare(image, channel, scene, noise, turn, growth, cancelled=cancelled)
    strange = shapes.make_sheet("strange", noise, turn, growth, cancelled=cancelled)
    shown = base.shown if scene == "image" else _stack(base.shown, strange)
    return Field(base.sheets | {"strange": strange}, shown)


def detect(field: Field, measures, count, lost, *, cancelled=None) -> Detection:
    """count es el número de vecinos y lost, la fracción de conocidas que se admite perder.

    El umbral sale de la validación, que solo tiene figuras conocidas.
    """
    places = SETS[measures]
    samples = [f for f in field.sheets["train"].figures if f.shape is not None]
    kinds = [f.kind for f in samples]
    if len(set(kinds)) < len(shapes.KINDS):
        raise ValueError("Con tanto ruido alguna clase se quedó sin figuras. Reduce el ruido.")
    vectors = [[f.shape[i] for i in places] for f in samples]
    model = train(vectors, kinds, len(shapes.KINDS))
    points = [model.scaled(v) for v in vectors]

    def by_center(vector):
        values = distances(model, vector)
        kind = nearest(values)
        return kind, values[kind]

    def by_neighbors(vector):
        return neighbors(points, kinds, model.scaled(vector), count)

    estimates = {}
    for name, assign in zip(METHODS, (by_neighbors, by_center)):
        def judge(figures):
            return [(None, inf) if f.shape is None else assign([f.shape[i] for i in places])
                    for f in figures]

        valid = [d for _, d in judge(field.sheets["validation"].figures) if d < inf]
        if not valid:
            raise ValueError("Con tanto ruido la validación se quedó sin figuras. Reduce el ruido.")
        limit = acceptance_limit(valid, lost)
        groups = [field.sheets[part].figures for part in ("test", "strange")]
        results = [judge(group) for group in groups]
        table = [[0] * (REJECTED + 1) for _ in NAMES]
        for group, answers in zip(groups, results):
            for figure, (kind, distance) in zip(group, answers):
                table[figure.kind][kind if distance <= limit else REJECTED] += 1
        # Desde aquí, la distancia de cada figura de prueba ordena los dos errores.
        known, strange = ([d for _, d in answers] for answers in results)
        rates = []
        for step in range(STEPS + 1):
            level = 3 * limit * step / STEPS
            rates.append((level, sum(d > level for d in known) / len(known),
                          sum(d <= level for d in strange) / len(strange)))
        shown = judge(field.shown.figures)
        found = tuple(None if kind is None else kind if d <= limit else REJECTED
                      for kind, d in shown)
        colors = {f.region.label: (*PALETTE[:REJECTED], GRAY)[kind]
                  for f, kind in zip(field.shown.figures, found) if kind is not None}
        estimates[name] = Estimate(
            limit, tuple(kind for kind, _ in shown), tuple(d for _, d in shown), found,
            sum(table[k][k] for k in range(REJECTED)),
            sum(row[REJECTED] for row in table[:REJECTED]),
            sum(row[REJECTED] for row in table[REJECTED:]),
            tuple(rates), tuple(tuple(row) for row in table),
            shapes.paint(field.shown, colors, cancelled))
    return Detection(estimates)
