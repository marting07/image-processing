"""Práctica 21B. Identificación de rostros sintéticos en una galería."""

from itertools import groupby
from math import sqrt
from operator import itemgetter
from random import Random
from typing import NamedTuple

import numpy as np

from image_processing.lab.face_verification import (
    album, describe, double, mark, patch_picture, sheet,
)
from image_processing.lab.faces import SIDE, Photo
from image_processing.lab.segmentation import scan_rows
from image_processing.operations.principal_components import (
    Components, principal_components, project,
)
from image_processing.operations.verification import Pairs, error_rates, verification_limit
from image_processing.operations.verification import distance as between


# Personas que enseñan las caras propias. No aparecen en la validación ni en la prueba.
TEACHERS, LESSONS = 30, 4
# En validación y en prueba la primera mitad se inscribe y la otra queda fuera de la galería.
HALF = 20
# Las dos primeras fotos son de inscripción y las otras, consultas.
ENROLL, QUERIES = 2, 3
SHOTS = ENROLL + QUERIES
GALLERIES = (5, 10, 20)
SIZES = (5, 10, 20, 40)
METHODS = ("weighted", "faces", "whole")
STEPS = 100
# Tono del marco de cada respuesta.
RIGHT, WRONG, LOST, AWAY = (47, 178, 140), (255, 93, 115), (255, 176, 87), (110, 124, 144)
FRAME = 4


class Scene(NamedTuple):
    """Fotos ya dibujadas con una luz y un ruido."""

    light: float
    noise: float
    teachers: tuple[Photo, ...]
    validation: tuple[Photo, ...]
    test: tuple[Photo, ...]


class Field(NamedTuple):
    """validation y test guardan el recorte de cada foto y sus coordenadas en las caras propias.

    spreads es la desviación de cada coordenada entre fotos de una misma persona.
    """

    scene: Scene
    components: Components
    spreads: tuple[float, ...]
    validation: tuple[tuple, tuple]
    test: tuple[tuple, tuple]


class Answer(NamedTuple):
    """nearest contiene (distancia, persona, foto) de cada inscrito, de menor a mayor."""

    place: int
    nearest: tuple[tuple[float, int, int], ...]


class Estimate(NamedTuple):
    """Cuentas en prueba. first ignora el umbral. rates contiene (umbral, no hallados, colados)."""

    limit: float
    answers: tuple[Answer, ...]
    first: int
    right: int
    confused: int
    intruders: int
    rates: tuple[tuple[float, float, float], ...]
    view: np.ndarray


class Detection(NamedTuple):
    """known y strange cuentan las consultas de inscritos y de personas ausentes."""

    estimates: dict[str, Estimate]
    known: int
    strange: int
    plane: np.ndarray


def person_spreads(points, people):
    """Desviación de cada coordenada respecto a la media de su persona.

    people indica de quién es cada punto. Los de una persona van seguidos.
    """
    places = [[i for i, _ in g] for _, g in groupby(enumerate(people), key=itemgetter(1))]
    output = []
    for values in zip(*points):
        groups = [[values[i] for i in g] for g in places]
        total = sum((v - sum(g) / len(g)) ** 2 for g in groups for v in g)
        # Cada persona gasta un grado de libertad en su media.
        output.append(sqrt(total / (len(values) - len(groups))))
    return tuple(output)


def prepare(light, noise, error, previous: Scene | None = None, *, cancelled=None) -> Field:
    """Reutiliza las fotos de previous si tienen la misma luz y el mismo ruido."""
    if not 0 <= light < 1:
        raise ValueError("La luz lateral debe estar entre 0 y 1, sin llegar a 1.")
    scene = previous
    if scene is None or (scene.light, scene.noise) != (light, noise):
        scene = Scene(light, noise, *(
            album(seed, count, photos, light, noise, cancelled=cancelled)
            for seed, count, photos in ((311, TEACHERS, LESSONS), (312, 2 * HALF, SHOTS),
                                        (313, 2 * HALF, SHOTS))))
    source, groups = Random(314), []
    for photos in scene[2:]:
        points = mark(photos, error, source)
        groups.append(tuple(describe(photos[i], points[i], "mouth", "plane", 2)
                            for i in scan_rows(len(photos), cancelled)))
    components = principal_components(groups[0], cancelled=cancelled)
    spaces = [tuple(project(components, group[i]) for i in scan_rows(len(group), cancelled))
              for group in groups]
    return Field(scene, components, person_spreads(spaces[0], [p.person for p in scene.teachers]), (groups[1], spaces[1]),
                 (groups[2], spaces[2]))


def _vectors(field, group, method, size):
    patches, spaces = group
    if method == "whole":
        return patches
    if method == "faces":
        return tuple(p[:size] for p in spaces)
    return tuple(tuple(v / s for v, s in zip(p[:size], field.spreads)) for p in spaces)


def search(vectors, enrolled, shots, *, cancelled=None) -> tuple[Answer, ...]:
    """Compara cada consulta con toda la galería. Primero van las de los inscritos."""
    gallery = [(who, who * SHOTS + shot) for who in range(enrolled) for shot in range(shots)]
    people = (*range(enrolled), *range(HALF, 2 * HALF))
    places = [who * SHOTS + shot for who in people for shot in range(ENROLL, SHOTS)]
    output = []
    for i in scan_rows(len(places), cancelled):
        best = {}
        for who, place in gallery:
            found = between(vectors[places[i]], vectors[place]), who, place
            # Cada persona cuenta con su foto más parecida.
            best[who] = min(best.get(who, found), found)
        output.append(Answer(places[i], tuple(sorted(best.values()))))
    return tuple(output)


def outcome(answer: Answer, limit) -> tuple[int, ...]:
    """Color de la respuesta según sea correcta, equivocada, perdida o bien rechazada."""
    who = answer.place // SHOTS
    distance, found, _ = answer.nearest[0]
    if distance < limit:
        return RIGHT if found == who else WRONG
    return LOST if who < HALF else AWAY


def _split(answers):
    """Distancias de los hallazgos correctos y de los intrusos, ordenadas."""
    good = sorted(a.nearest[0][0] for a in answers if a.nearest[0][1] == a.place // SHOTS)
    strange = sorted(a.nearest[0][0] for a in answers if a.place // SHOTS >= HALF)
    return Pairs(tuple(good), tuple(strange))


def _framed(picture, color):
    tile = np.repeat(double(picture)[:, :, None], 3, axis=2)
    for band in (tile[:FRAME], tile[-FRAME:], tile[:, :FRAME], tile[:, -FRAME:]):
        band[:] = color
    return tile


def detect(field: Field, enrolled, shots, size, admitted, *, cancelled=None) -> Detection:
    """admitted es la fracción de consultas ausentes que se acepta en validación."""
    if enrolled not in GALLERIES or shots not in range(1, ENROLL + 1) or size not in SIZES:
        raise ValueError("Galería desconocida.")
    known, strange, estimates = enrolled * QUERIES, HALF * QUERIES, {}
    for method in METHODS:
        valid, answers = (search(_vectors(field, group, method, size), enrolled, shots,
                                 cancelled=cancelled) for group in (field.validation, field.test))
        limit = verification_limit(_split(valid), admitted)
        pairs = _split(answers)
        colors = [outcome(a, limit) for a in answers]
        rates = []
        end = max(a.nearest[0][0] for a in answers)
        for k in range(STEPS + 1):
            taken, refused = error_rates(pairs, k * end / STEPS)
            # Una consulta cuya primera persona es otra nunca recibe el nombre correcto.
            rates.append((k * end / STEPS, 1 - (1 - refused) * len(pairs.same) / known, taken))
        tiles = [_framed(patch_picture(field.test[0][a.place], "plane"), color)
                 for a, color in zip(answers, colors)]
        estimates[method] = Estimate(
            limit, answers, len(pairs.same), colors.count(RIGHT),
            sum(c == WRONG for c in colors[:known]), sum(c == WRONG for c in colors[known:]),
            tuple(rates), sheet(tiles, SIDE))
    plane = sheet([field.scene.test[a.place].plane for a in answers], SIDE)
    return Detection(estimates, known, strange, plane)


def portraits(components: Components, count) -> list[np.ndarray]:
    """Rostro medio y primeras caras propias en niveles de gris."""
    output = [patch_picture(components.mean, "plane")]
    for axis in components.axes[:count]:
        top = max(map(abs, axis))
        # El gris medio es una medida que no interviene.
        output.append(np.array([int(128 + 127 * v / top) for v in axis],
                               dtype=np.uint8).reshape(output[0].shape))
    return output
