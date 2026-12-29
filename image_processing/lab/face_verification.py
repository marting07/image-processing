"""Práctica 21A. Verificación de parejas de rostros sintéticos."""

from collections import Counter
from random import Random
from typing import NamedTuple

import numpy as np

from image_processing.lab.faces import SIDE, Photo, invent, photograph, pose
from image_processing.lab.segmentation import scan_rows
from image_processing.operations.face_patch import aligned_patch, remove_plane
from image_processing.operations.horn_flow import smooth
from image_processing.operations.point_matching import normalize
from image_processing.operations.point_models import fit_similarity
from image_processing.operations.verification import (
    distance, error_rates, pair_distances, verification_limit,
)


PEOPLE, PHOTOS = 20, 4
# Tres personas por fila.
COLUMNS = 12
# Recorte alineado y posición en él de los ojos y de la boca.
PATCH = 32
MARKS = ((10.0, 11.0), (21.0, 11.0), (15.5, 23.0))
# Puntos medios de las fotos, que se usan al no alinear.
FIXED = ((23.7, 26.5), (39.3, 26.5), (31.5, 43.5))
METHODS = {"fixed": 0, "eyes": 2, "mouth": 3}
TONES = ("raw", "mean", "plane")
STEPS = 100


class Field(NamedTuple):
    """Las personas de validación y de prueba son distintas. plane muestra las de prueba."""

    validation: tuple[Photo, ...]
    test: tuple[Photo, ...]
    plane: np.ndarray


class Estimate(NamedTuple):
    """accepted y refused son fracciones de prueba. rates añade el umbral a cada pareja de ellas."""

    limit: float
    accepted: float
    refused: float
    vectors: tuple[tuple[float, ...], ...]
    rates: tuple[tuple[float, float, float], ...]
    view: np.ndarray


class Detection(NamedTuple):
    """points son los puntos marcados en las fotos de prueba, con su error."""

    estimates: dict[str, Estimate]
    points: tuple[tuple[tuple[float, float], ...], ...]


class Comparison(NamedTuple):
    """places contiene (distancia, foto), de menor a mayor."""

    same: tuple[tuple[float, int], ...]
    different: tuple[tuple[float, int], ...]


def album(seed, count, photos, light, noise, *, cancelled=None):
    """photos fotos seguidas de cada una de las count personas."""
    source = Random(seed)
    people = [invent(source) for _ in range(count)]
    return tuple(photograph(who, number, pose(source, light), noise, source, cancelled=cancelled)
                 for number, who in enumerate(people) for _ in range(photos))


def sheet(tiles, side):
    """Mosaico de COLUMNS fotos por fila."""
    rows = (len(tiles) + COLUMNS - 1) // COLUMNS
    view = np.zeros((rows * side, COLUMNS * side, *tiles[0].shape[2:]), dtype=np.uint8)
    for place, tile in enumerate(tiles):
        top, left = place // COLUMNS * side, place % COLUMNS * side
        view[top:top + side, left:left + side] = tile
    return view


def prepare(light, noise, *, cancelled=None) -> Field:
    """light va de 0 a 1 y noise es la desviación en niveles."""
    if not 0 <= light < 1:
        raise ValueError("La luz lateral debe estar entre 0 y 1, sin llegar a 1.")
    validation, test = (album(seed, PEOPLE, PHOTOS, light, noise, cancelled=cancelled)
                        for seed in (211, 212))
    return Field(validation, test, sheet([p.plane for p in test], SIDE))


def mark(photos, error, source):
    """Puntos de cada foto con un error normal en cada coordenada."""
    return tuple(tuple((x + source.gauss(0, error), y + source.gauss(0, error))
                       for x, y in photo.points) for photo in photos)


def _moved(points, shift, source):
    x, y = source.gauss(0, shift), source.gauss(0, shift)
    return tuple((u + x, v + y) for u, v in points)


def describe(photo: Photo, points, method, tone, passes, fixed=FIXED):
    """Recorte alineado, suavizado y corregido, como vector de 1024 valores.

    fixed son los puntos comunes a todas las fotos que se usan al no alinear.
    """
    count = METHODS[method]
    transform = (fit_similarity(MARKS[:count], points[:count]) if count
                 else fit_similarity(MARKS, fixed))
    values = aligned_patch(photo.plane, transform, PATCH)
    if passes:
        rows = [values[i:i + PATCH] for i in range(0, len(values), PATCH)]
        values = [v for row in smooth(rows, passes) for v in row]
    if tone == "raw":
        # Entre 0 y 1 y dividido entre el lado, la distancia es una diferencia cuadrática media.
        return tuple(v / (255 * PATCH) for v in values)
    if tone == "plane":
        values = remove_plane(values, PATCH)
    found = normalize(values)
    if found is None:
        raise ValueError("Un rostro no tiene contraste.")
    return found


def patch_picture(vector, tone):
    """Recorte de 32 × 32 en niveles de gris."""
    scale = (lambda v: 255 * PATCH * v) if tone == "raw" else (lambda v: 128 + 40 * PATCH * v)
    return np.array([min(255, max(0, int(scale(v) + .5))) for v in vector],
                    dtype=np.uint8).reshape(PATCH, PATCH)


def double(picture):
    """Repite cada píxel para que el recorte ocupe lo mismo que su foto."""
    return np.repeat(np.repeat(picture, 2, axis=0), 2, axis=1)


def measure(field, validation, test, admitted, view) -> Estimate:
    """Fija el umbral con los vectores de validación y cuenta los errores en los de prueba."""
    valid, tested = (pair_distances(vectors, [p.person for p in photos])
                     for vectors, photos in ((validation, field.validation), (test, field.test)))
    limit = verification_limit(valid, admitted)
    accepted, refused = error_rates(tested, limit)
    end = max(tested.same[-1], tested.different[-1])
    rates = tuple((t, *error_rates(tested, t)) for t in (k * end / STEPS for k in range(STEPS + 1)))
    return Estimate(limit, accepted, refused, tuple(test), rates, view)


def detect(field: Field, error, tone, passes, admitted, *, fixed=FIXED, shift=0,
           cancelled=None) -> Detection:
    """error es la desviación en píxeles de cada punto marcado.

    shift es la de un desplazamiento propio de cada foto. Solo cambia el recorte sin alinear,
    porque los puntos se mueven con la foto.
    """
    if tone not in TONES:
        raise ValueError("Corrección de intensidad desconocida.")
    source = Random(213)
    marked = tuple(mark(photos, error, source) for photos in (field.validation, field.test))
    moved = [[_moved(fixed, shift, source) for _ in photos] for photos in (field.validation, field.test)]
    estimates = {}
    for method in METHODS:
        groups = []
        for photos, points, places in zip((field.validation, field.test), marked, moved):
            groups.append([describe(photos[i], points[i], method, tone, passes, places[i])
                           for i in scan_rows(len(photos), cancelled)])
        tiles = [double(patch_picture(v, tone)) for v in groups[1]]
        estimates[method] = measure(field, *groups, admitted, sheet(tiles, 2 * PATCH))
    return Detection(estimates, marked[1])


def compare(field: Field, estimate: Estimate, place) -> Comparison:
    """Distancias de una foto de prueba a las demás."""
    who, same, different = field.test[place].person, [], []
    for i, vector in enumerate(estimate.vectors):
        if i != place:
            (same if field.test[i].person == who else different).append(
                (distance(estimate.vectors[place], vector), i))
    return Comparison(tuple(sorted(same)), tuple(sorted(different)))


def totals(field: Field) -> tuple[int, int]:
    """Parejas de la misma persona y de personas distintas en la prueba."""
    count = len(field.test)
    same = sum(n * (n - 1) // 2 for n in Counter(p.person for p in field.test).values())
    return same, count * (count - 1) // 2 - same
