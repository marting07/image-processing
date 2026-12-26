"""Práctica 20A. Dígitos manuscritos reconocidos por centros y por vecinos."""

from typing import NamedTuple

import numpy as np

from image_processing.lab.segmentation import EMPTY, PALETTE, scan_rows, source_plane
from image_processing.lab.shape_recognition import paint, read_figures
from image_processing.operations.components import Region
from image_processing.operations.digit_grid import GRID, digit_grid, shift_grid
from image_processing.operations.nearest_class import SampleSearch, confusion, vote


KINDS = 10
METHODS = ("neighbors", "centers")
# Las filas de entrenamiento que siguen a las primeras 3000 forman la validación.
TRAIN = 3000
SIZES = (100, 300, 1000, 3000)
COUNTS = (1, 3, 5, 7, 9)
# La vista muestra solo los primeros dígitos de prueba, que se miden todos.
COLUMNS, SHOWN = 32, 512
WRONG = (120, 34, 50)


class Digit(NamedTuple):
    """kind es el dígito verdadero, o None en una imagen propia. region solo existe en esta."""

    kind: int | None
    values: tuple[int, ...]
    region: Region | None


class Field(NamedTuple):
    """digits son los primeros de prueba, ya desplazados, o los de la imagen propia."""

    train: tuple
    validation: tuple
    test: tuple[Digit, ...]
    digits: tuple[Digit, ...]
    plane: np.ndarray
    labels: np.ndarray | None


class Estimate(NamedTuple):
    """references guarda por dígito las muestras o centros cercanos, como (d², posición)."""

    found: tuple[int, ...]
    references: tuple[tuple[tuple[float, int], ...], ...]
    validation: float
    test: float
    table: tuple[tuple[int, ...], ...]
    view: np.ndarray


class Detection(NamedTuple):
    """counts contiene el acierto en validación de cada número de vecinos y count, el elegido."""

    estimates: dict[str, Estimate]
    centers: tuple[tuple[float, ...], ...]
    counts: tuple[tuple[int, float], ...]
    count: int


def tile(digits, colors=None, *, cancelled=None):
    """Mosaico de dígitos. colors da el tono del trazo y del fondo de cada uno."""
    rows = (len(digits) + COLUMNS - 1) // COLUMNS
    shape = (rows * GRID, COLUMNS * GRID)
    view = (np.zeros(shape, dtype=np.uint8) if colors is None
            else np.full((*shape, 3), EMPTY, dtype=np.uint8))
    for place in scan_rows(len(digits), cancelled):
        top, left = place // COLUMNS * GRID, place % COLUMNS * GRID
        for i, value in enumerate(digits[place].values):
            if colors is None:
                level = (value * 255 + 8) // 16
            else:
                ink, base = colors[place]
                level = tuple((value * a + (16 - value) * b + 8) // 16 for a, b in zip(ink, base))
            view[top + i // GRID, left + i % GRID] = level
    return view


def prepare(training, testing, image, channel, scene, shift, *, cancelled=None) -> Field:
    """shift desplaza solo la prueba, en columnas de la cuadrícula."""
    if scene not in ("image", "figures"):
        raise ValueError("Escena desconocida.")
    if not -2 <= shift <= 2:
        raise ValueError("El desplazamiento debe estar entre −2 y 2.")
    test = tuple(Digit(kind, shift_grid(values, shift), None) for values, kind in testing)
    train, validation = training[:TRAIN], training[TRAIN:]
    if scene == "figures":
        shown = test[:SHOWN]
        return Field(train, validation, test, shown, tile(shown, cancelled=cancelled), None)
    sheet = read_figures(source_plane(image, channel, cancelled), cancelled=cancelled)
    regions = sorted((f.region for f in sheet.figures), key=lambda r: r.x)
    digits = tuple(Digit(None, digit_grid(sheet.labels, r), r) for r in regions)
    return Field(train, validation, test, digits, sheet.plane, sheet.labels)


def result_view(field: Field, found, *, cancelled=None):
    """Dígitos con el color de su clase. En la prueba, los equivocados llevan fondo rojo."""
    if field.labels is not None:
        return paint(field, {d.region.label: PALETTE[k]
                             for d, k in zip(field.digits, found)}, cancelled)
    colors = [(PALETTE[k], EMPTY if d.kind == k else WRONG) for d, k in zip(field.digits, found)]
    return tile(field.digits, colors, cancelled=cancelled)


def digit_confusion(truth, found):
    """La última columna de confusion cuenta dígitos sin clase y aquí siempre queda vacía."""
    return tuple(row[:-1] for row in confusion(truth, found, KINDS))


def _center_distances(centers, values):
    return [sum((a - b) ** 2 for a, b in zip(values, center)) for center in centers]


def share(expected, found):
    return sum(a == b for a, b in zip(expected, found)) / len(expected)


def detect(field: Field, size, *, cancelled=None) -> Detection:
    """Entrena con las primeras size muestras y elige el número de vecinos en validación."""
    if size not in SIZES:
        raise ValueError("Tamaño de entrenamiento desconocido.")
    samples = field.train[:size]
    kinds = [kind for _, kind in samples]
    centers = []
    for k in range(KINDS):
        group = [values for values, kind in samples if kind == k]
        centers.append(tuple(sum(column) / len(group) for column in zip(*group)))
    search = SampleSearch([values for values, _ in samples])

    def around(vectors):
        return [search.closest(vectors[i], max(COUNTS))
                for i in scan_rows(len(vectors), cancelled)]

    def name(near, count):
        # Los votos usan distancias, no sus cuadrados.
        return vote([(d ** .5, kinds[place]) for d, place in near[:count]])

    def middle(vectors):
        output = []
        for i in scan_rows(len(vectors), cancelled):
            values = _center_distances(centers, vectors[i])
            order = sorted(range(KINDS), key=values.__getitem__)
            output.append(tuple((values[k], k) for k in order))
        return output

    known = [kind for _, kind in field.validation]
    checks = [values for values, _ in field.validation]
    near = around(checks)
    counts = tuple((c, share(known, [name(n, c) for n in near])) for c in COUNTS)
    # Con el mismo acierto se prefieren menos vecinos.
    count = max(counts, key=lambda item: item[1])[0]
    valid = {"neighbors": max(right for _, right in counts),
             "centers": share(known, [m[0][1] for m in middle(checks)])}

    truth = [d.kind for d in field.test]
    estimates = {}
    for method in METHODS:
        finder = around if method == "neighbors" else middle

        def answer(references):
            return tuple(name(r, count) if method == "neighbors" else r[0][1] for r in references)

        references = finder([d.values for d in field.test])
        found = answer(references)
        table, test = digit_confusion(truth, found), share(truth, found)
        if field.labels is not None:
            references = finder([d.values for d in field.digits])
            found = answer(references)
        view = result_view(field, found, cancelled=cancelled)
        estimates[method] = Estimate(found, tuple(references), valid[method], test, table, view)
    return Detection(estimates, tuple(centers), counts, count)
