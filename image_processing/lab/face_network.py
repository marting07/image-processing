"""Práctica 21D. Una red pequeña aprende a comparar rostros."""

from itertools import groupby
from math import sqrt
from operator import attrgetter
from random import Random
from typing import NamedTuple

import numpy as np

from image_processing.lab.face_identification import person_spreads
from image_processing.lab.face_photos import arrange
from image_processing.lab.face_verification import (
    PATCH, Estimate, album, describe, double, mark, measure, patch_picture, sheet,
)
from image_processing.lab.faces import Photo
from image_processing.lab.segmentation import scan_rows
from image_processing.operations.perceptron import Network
from image_processing.operations.principal_components import principal_components, project
from image_processing.operations.siamese import gradient_gap, gradients, initial, moved, trace
from image_processing.operations.verification import (
    error_rates, pair_distances, verification_limit,
)


METHODS = ("network", "faces", "whole")
# La red recibe el recorte a la mitad de tamaño.
SIDE = PATCH // 2
OUTPUTS, HIDDENS, MARGINS = (8, 16, 32), (0, 32), (.7, 1.0)
# Caras propias con las que se compara la red.
SIZE = 40
# Los dibujos tienen los puntos exactos y necesitan un error como el de una marca a mano.
SHOTS, LIGHT, NOISE, ERROR = 3, .4, 5, .5
EPOCHS, RATE, MOMENTUM = 60, .3, .9
# Personas de cada lote.
BATCH = 16
# Parejas distintas aceptadas al medir cada época.
CHECK = .01


class Settings(NamedTuple):
    outputs: int
    hidden: int
    margin: float


class Epoch(NamedTuple):
    """Pérdida media de los lotes y fracción de la misma persona rechazada en cada parte."""

    loss: float
    training: float
    validation: float


class Trained(NamedTuple):
    """network es la de la época best, contada desde 1. gap compara los gradientes en una red estrecha."""

    settings: Settings
    network: Network
    epochs: tuple[Epoch, ...]
    best: int
    gap: float


class Field(NamedTuple):
    """patches, entries y spaces contienen lo de enseñanza, validación y prueba, por ese orden.

    patches son los recortes, entries lo que recibe la red y spaces las coordenadas ponderadas
    en las caras propias. corner es la esquina común de lo que se muestra de cada foto.
    """

    teachers: tuple[Photo, ...]
    validation: tuple[Photo, ...]
    test: tuple[Photo, ...]
    plane: np.ndarray
    corner: tuple[int, int]
    points: tuple[tuple[tuple[float, float], ...], ...]
    patches: tuple[tuple, ...]
    entries: tuple[tuple, ...]
    spaces: tuple[tuple, ...]
    tiles: np.ndarray


class Detection(NamedTuple):
    trained: Trained
    estimates: dict[str, Estimate]
    points: tuple[tuple[tuple[float, float], ...], ...]


def draw(count, *, cancelled=None):
    """Dibujos de count personas, agrupados por persona."""
    photos = album(411, count, SHOTS, LIGHT, NOISE, cancelled=cancelled)
    return tuple(photos[i:i + SHOTS] for i in range(0, len(photos), SHOTS))


def entry(patch):
    """Promedia el recorte de 2 en 2, lo normaliza y añade el 1 del sesgo."""
    small = [sum(patch[(2 * y + j) * PATCH + 2 * x + i] for j in (0, 1) for i in (0, 1)) / 4
             for y in range(SIDE) for x in range(SIDE)]
    # El recorte ya tiene media 0 y promediar no la cambia.
    size = sqrt(sum(v * v for v in small))
    return (*(v / size for v in small), 1.0)


def prepare(people, error, *, cancelled=None) -> Field:
    """Separa a las personas que enseñan, las que fijan el umbral y las que miden.

    La mitad de las personas mide. De la otra mitad, una de cada tres fija el umbral.
    """
    if len(people) < 12:
        raise ValueError("Se necesitan al menos doce personas.")
    whole = arrange(people)
    rest = [tuple(g) for _, g in groupby(whole.validation, key=attrgetter("person"))]
    teachers = tuple(p for i, photos in enumerate(rest) if i % 3 for p in photos)
    validation = tuple(p for photos in rest[::3] for p in photos)
    source, points, patches = Random(214), [], []
    for photos in (teachers, validation, whole.test):
        points.append(mark(photos, error, source))
        patches.append(tuple(describe(photos[i], points[-1][i], "mouth", "plane", 2)
                             for i in scan_rows(len(photos), cancelled)))
    components = principal_components(patches[0], cancelled=cancelled)
    components = components._replace(axes=components.axes[:SIZE])
    spaces = [tuple(project(components, group[i]) for i in scan_rows(len(group), cancelled))
              for group in patches]
    spreads = person_spreads(spaces[0], [p.person for p in teachers])
    weighted = tuple(tuple(tuple(v / s for v, s in zip(p, spreads)) for p in group)
                     for group in spaces)
    return Field(teachers, validation, whole.test, whole.plane, whole.corner, points[2],
                 tuple(patches), tuple(tuple(map(entry, group)) for group in patches), weighted,
                 sheet([double(patch_picture(p, "plane")) for p in patches[2]], 2 * PATCH))


def _refused(points, people):
    """Fracción de la misma persona rechazada si se acepta CHECK de las parejas distintas."""
    pairs = pair_distances(points, people)
    return error_rates(pairs, verification_limit(pairs, CHECK))[1]


def learn(field: Field, settings: Settings, *, cancelled=None) -> Trained:
    """Entrena con una semilla fija y conserva la época con menos rechazos en validación."""
    if (settings.outputs not in OUTPUTS or settings.hidden not in HIDDENS
            or settings.margin not in MARGINS):
        raise ValueError("Configuración de la red desconocida.")
    source = Random(21)
    network, speed = initial(SIDE * SIDE, settings.hidden, settings.outputs, source), None
    samples, checks = field.entries[:2]
    who, known = ([p.person for p in photos] for photos in (field.teachers, field.validation))
    places = [[i for i, p in enumerate(who) if p == person] for person in dict.fromkeys(who)]
    first = [i for g in places[:2] for i in g[:2]]
    # Una red igual pero más estrecha pasa por el mismo código y se comprueba en un segundo.
    narrow = initial(SIDE * SIDE, min(4, settings.hidden), 4, Random(22))
    gap = gradient_gap(narrow, [samples[i] for i in first], [who[i] for i in first],
                       settings.margin)
    kept, output, best = network, [], 0
    for number in scan_rows(EPOCHS, cancelled):
        source.shuffle(places)
        losses = []
        for start in range(0, len(places), BATCH):
            batch = [i for g in places[start:start + BATCH] for i in g]
            loss, slopes = gradients(network, [samples[i] for i in batch],
                                     [who[i] for i in batch], settings.margin)
            network, speed = moved(network, speed, slopes, RATE, MOMENTUM)
            losses.append(loss)
        training, validation = (
            _refused([trace(network, s).point for s in group], people)
            for group, people in ((samples, who), (checks, known)))
        # Con empate se prefiere la época posterior, que ha separado más a las personas.
        if not output or validation <= min(e.validation for e in output):
            kept, best = network, number + 1
        output.append(Epoch(sum(losses) / len(losses), training, validation))
    return Trained(settings, kept, tuple(output), best, gap)


def detect(field: Field, settings: Settings, admitted, trained: Trained | None = None, *,
           cancelled=None) -> Detection:
    """Compara la red con las caras propias y con el recorte completo.

    Reutiliza trained si se obtuvo con la misma configuración.
    """
    if trained is None or trained.settings != settings:
        trained = learn(field, settings, cancelled=cancelled)
    described = {
        "network": [[trace(trained.network, s).point for s in group]
                    for group in field.entries[1:]],
        "faces": field.spaces[1:], "whole": field.patches[1:]}
    names = list(METHODS)
    estimates = {names[i]: measure(field, *described[names[i]], admitted, field.tiles)
                 for i in scan_rows(len(names), cancelled)}
    return Detection(trained, estimates, field.points)


def neuron_pictures(network: Network, count) -> list[np.ndarray]:
    """Pesos de las primeras neuronas que miran el recorte. El gris medio es un peso nulo."""
    output = []
    for row in (network.hidden or network.output)[:count]:
        top = max(map(abs, row[:-1]))
        output.append(np.array([int(128 + 127 * w / top) for w in row[:-1]],
                               dtype=np.uint8).reshape(SIDE, SIDE))
    return output
