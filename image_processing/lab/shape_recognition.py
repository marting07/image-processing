"""Práctica 19A. Figuras descritas con pocas medidas y asignadas a la clase más cercana."""

from math import cos, pi, sin
from random import Random
from typing import NamedTuple

import numpy as np

from image_processing.lab.segmentation import (
    BACKGROUND, EMPTY, OBJECT, PALETTE, SEED, scan_rows, source_plane, with_noise,
)
from image_processing.operations.components import Region, connected_components, keep_large
from image_processing.operations.histogram import histogram
from image_processing.operations.nearest_class import (
    ClassModel, confusion, distances, nearest, train,
)
from image_processing.operations.otsu import otsu
from image_processing.operations.point import negative, threshold
from image_processing.operations.shape_features import Shape, measure


KINDS = ("Círculo", "Elipse", "Cuadrado", "Rectángulo", "Triángulo", "Estrella")
# Figuras que nunca se entrenan. Las usa la práctica 19B.
STRANGE = ("Anillo", "Cruz", "Semicírculo", "Letra L", "Hexágono", "Rombo")
# Cada conjunto indica las posiciones de Shape que usa.
SETS = {"invariant": (3, 4, 5), "box": (0, 1, 2), "all": (0, 1, 2, 3, 4, 5)}
PARTS = ("train", "validation", "test")
SHEETS = (*PARTS, "strange")
CELL, RADIUS = 48, 14
# Cada figura base produce tres versiones con otro giro, tamaño y centro.
BASES, VERSIONS = 4, 3
SMALLEST = 40


class Figure(NamedTuple):
    """kind es la clase verdadera, o None en una imagen propia. Sin región no hay medidas."""

    kind: int | None
    base: int
    region: Region | None
    shape: Shape | None


class Sheet(NamedTuple):
    plane: np.ndarray
    labels: np.ndarray
    figures: tuple[Figure, ...]


class Field(NamedTuple):
    """shown es la hoja de prueba o la imagen propia."""

    sheets: dict[str, Sheet]
    shown: Sheet

    @property
    def plane(self):
        return self.shown.plane


class Estimate(NamedTuple):
    """distances y found siguen el orden de las figuras mostradas."""

    model: ClassModel
    distances: tuple[tuple[float, ...] | None, ...]
    found: tuple[int | None, ...]
    validation: float
    test: float
    table: tuple[tuple[int, ...], ...]
    view: np.ndarray


class Detection(NamedTuple):
    """chosen es el conjunto con más aciertos en validación."""

    estimates: dict[str, Estimate]
    chosen: str


def _outline(kind, random):
    """Vértices en un círculo de radio 1, o los semiejes de una elipse."""
    def ring(angles, radii):
        return tuple((r * cos(a), r * sin(a)) for a, r in zip(angles, radii))

    if kind == 0:
        return (1.0, 1.0), None
    if kind == 1:
        return (1.0, random.uniform(.45, .7)), None
    if kind in (2, 3):
        half = pi / 4 if kind == 2 else random.uniform(.3, .55)
        return None, ring((half, pi - half, pi + half, -half), (1, 1, 1, 1))
    if kind == 4:
        return None, ring([pi * (2 * k / 3 + random.uniform(-.07, .07)) for k in range(3)],
                          (1, 1, 1))
    if kind > 5:
        return None, _strange(kind - 6, random, ring)
    inner = random.uniform(.4, .5)
    return None, ring([pi * k / 5 for k in range(10)], (1, inner) * 5)


def _strange(kind, random, ring):
    """Vértices de cada figura de STRANGE."""
    size = random.uniform(.35, .6)
    if kind == 0:
        # Contorno exterior e interior unidos por un corte que se recorre dos veces.
        turns = [pi * k / 16 for k in range(33)]
        return ring(turns, (1,) * 33) + ring(turns[::-1], (size,) * 33)
    if kind == 1:
        a, b = cos(size / 2), sin(size / 2)
        return ((a, b), (b, b), (b, a), (-b, a), (-b, b), (-a, b),
                (-a, -b), (-b, -b), (-b, -a), (b, -a), (b, -b), (a, -b))
    if kind == 2:
        return ring([pi * k / 16 for k in range(17)], (1,) * 17)
    if kind == 3:
        a, b = .7, 1.4 * size - .7
        return (-a, -a), (a, -a), (a, b), (b, b), (b, a), (-a, a)
    if kind == 4:
        return ring([pi * k / 3 for k in range(6)], (1,) * 6)
    return (1, 0), (0, size), (-1, 0), (0, -size)


def _contains(axes, vertices, x, y):
    if vertices is None:
        return (x / axes[0]) ** 2 + (y / axes[1]) ** 2 <= 1
    inside = False
    ax, ay = vertices[-1]
    for bx, by in vertices:
        # Cada lado cruzado por el rayo hacia la derecha cambia dentro por fuera.
        if (ay > y) != (by > y) and x < ax + (y - ay) * (bx - ax) / (by - ay):
            inside = not inside
        ax, ay = bx, by
    return inside


def _draw(plane, left, top, outline, angle, radius, cx, cy):
    c, s = cos(angle) / radius, sin(angle) / radius
    for y in range(CELL):
        for x in range(CELL):
            dx, dy = x - cx, y - cy
            if _contains(*outline, c * dx + s * dy, c * dy - s * dx):
                plane[top + y, left + x] = OBJECT


def segment(plane, dark=False, *, cancelled=None):
    """Umbral de Otsu y regiones de 8 vecinos. Devuelve None si hay un solo nivel."""
    found = otsu(histogram(plane, cancelled=cancelled)[0])
    if found is None:
        return None
    mask = threshold(plane, found.level, cancelled=cancelled)
    if dark:
        mask = negative(mask, cancelled=cancelled)
    return keep_large(connected_components(mask, 8, cancelled=cancelled), SMALLEST,
                      cancelled=cancelled)


def make_sheet(part, noise, turn, growth, *, cancelled=None) -> Sheet:
    """Una fila por clase y una columna por versión. Cada parte tiene sus propias figuras."""
    seed = 100 * SEED + SHEETS.index(part)
    first = len(KINDS) if part == "strange" else 0
    random = Random(seed)
    columns = BASES * VERSIONS
    clean = np.full((CELL * len(KINDS), CELL * columns), BACKGROUND, dtype=np.uint8)
    for kind in scan_rows(len(KINDS), cancelled):
        for column in range(columns):
            if column % VERSIONS == 0:
                outline = _outline(first + kind, random)
            angle = turn * pi / 180 * random.uniform(-1, 1)
            radius = RADIUS * (1 + growth) ** random.uniform(-1, 1)
            center = [(CELL - 1) / 2 + random.uniform(-1, 1) for _ in range(2)]
            _draw(clean, column * CELL, kind * CELL, outline, angle, radius, *center)
    plane = with_noise(clean, noise, seed=seed, cancelled=cancelled)
    parts = segment(plane, cancelled=cancelled)
    # La región mayor con centro en la celda representa a su figura.
    cells = {}
    for region in parts.regions:
        cell = int(region.y) // CELL, int(region.x) // CELL
        if cell not in cells or region.area > cells[cell].area:
            cells[cell] = region
    figures = []
    for kind in scan_rows(len(KINDS), cancelled):
        for column in range(columns):
            region = cells.get((kind, column))
            shape = None if region is None else measure(parts.labels, region, cancelled=cancelled)
            figures.append(Figure(first + kind, column // VERSIONS, region, shape))
    return Sheet(plane, parts.labels, tuple(figures))


def read_figures(plane, *, cancelled=None) -> Sheet:
    """Regiones completas de una imagen propia. El fondo es el lado del umbral con más borde."""
    parts = segment(plane, cancelled=cancelled)
    if parts is None:
        raise ValueError("La entrada tiene un solo nivel de gris y no contiene figuras.")
    height, width = plane.shape
    edge = [parts.labels[y, x] > 0 for y in (0, height - 1) for x in range(width)]
    edge += [parts.labels[y, x] > 0 for y in range(height) for x in (0, width - 1)]
    if 2 * sum(edge) > len(edge):
        parts = segment(plane, True, cancelled=cancelled)
    whole = [r for r in parts.regions
             if r.left > 0 and r.top > 0 and r.right < width - 1 and r.bottom < height - 1]
    if not whole:
        raise ValueError("No hay figuras completas que se separen del fondo con un umbral.")
    return Sheet(plane, parts.labels, tuple(
        Figure(None, 0, r, measure(parts.labels, r, cancelled=cancelled)) for r in whole))


def prepare(image, channel, scene, noise, turn, growth, *, cancelled=None) -> Field:
    """turn es el giro máximo en grados y growth, el cambio de tamaño máximo como fracción."""
    if scene not in ("image", "figures"):
        raise ValueError("Escena desconocida.")
    if not 0 <= turn <= 180 or not 0 <= growth <= .5:
        raise ValueError("El giro o el cambio de tamaño están fuera de su intervalo.")
    own = (read_figures(source_plane(image, channel, cancelled), cancelled=cancelled)
           if scene == "image" else None)
    sheets = {part: make_sheet(part, noise, turn, growth, cancelled=cancelled) for part in PARTS}
    return Field(sheets, own or sheets["test"])


def _classify(model, places, figures):
    """Distancias y clase de cada figura. Sin región no hay clase."""
    values = [None if f.shape is None else distances(model, [f.shape[i] for i in places])
              for f in figures]
    return tuple(values), tuple(None if v is None else nearest(v) for v in values)


def _hits(figures, found):
    return sum(f.kind == k for f, k in zip(figures, found)) / len(figures)


def paint(sheet, colors, cancelled):
    """Da a cada etiqueta su color. Las demás quedan como fondo."""
    view = np.empty((*sheet.plane.shape, 3), dtype=np.uint8)
    for y in scan_rows(sheet.plane.shape[0], cancelled):
        for x, label in enumerate(sheet.labels[y].tolist()):
            view[y, x] = colors.get(label, EMPTY)
    return view


def detect(field: Field, bases, within=True, *, cancelled=None) -> Detection:
    """Entrena con las primeras figuras base de cada clase y elige en validación."""
    if not 1 <= bases <= BASES:
        raise ValueError(f"Se admiten de 1 a {BASES} figuras base.")
    samples = [f for f in field.sheets["train"].figures if f.base < bases and f.shape is not None]
    kinds = [f.kind for f in samples]
    if len(set(kinds)) < len(KINDS):
        raise ValueError("Con tanto ruido alguna clase se quedó sin figuras. Reduce el ruido.")
    estimates = {}
    for name, places in SETS.items():
        model = train([[f.shape[i] for i in places] for f in samples], kinds, len(KINDS), within)
        scores = {}
        for part in ("validation", "test"):
            figures = field.sheets[part].figures
            guesses = _classify(model, places, figures)[1]
            scores[part] = _hits(figures, guesses)
        # Después de la última vuelta, figures y guesses son los de prueba.
        table = confusion([f.kind for f in figures], guesses, len(KINDS))
        values, found = _classify(model, places, field.shown.figures)
        colors = {f.region.label: PALETTE[kind] for f, kind in zip(field.shown.figures, found)
                  if kind is not None}
        estimates[name] = Estimate(model, values, found, scores["validation"], scores["test"], table,
                                   paint(field.shown, colors, cancelled))
    return Detection(estimates, max(SETS, key=lambda name: estimates[name].validation))
