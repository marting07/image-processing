"""Rostros sintéticos. Una persona es un conjunto de proporciones y tonos."""

from math import cos, pi, sin
from random import Random
from typing import NamedTuple

import numpy as np

from image_processing.lab.segmentation import scan_rows


SIDE = 64
# Píxeles por unidad. La cabeza mide unas dos unidades de alto.
SCALE = 23.0


class Person(NamedTuple):
    """Longitudes en unidades y tonos de 0 a 255. Los ojos están a la altura 0."""

    width: float
    chin: float
    square: float
    skin: float
    hair: float
    line: float
    eyes: float
    eye: float
    brow: float
    thick: float
    tilt: float
    nose: float
    wing: float
    height: float
    mouth: float
    lips: float
    beard: float


# Intervalo de cada campo de Person.
RANGES = Person((.70, .92), (1.02, 1.30), (2.0, 3.2), (150, 215), (25, 120), (.42, .78),
                (.29, .39), (.10, .16), (.20, .30), (.035, .085), (-.16, .16), (.34, .52),
                (.09, .19), (.68, .82), (.20, .36), (.045, .10), (0, .45))


class Pose(NamedTuple):
    """Lo que cambia entre dos fotografías de la misma persona."""

    turn: float
    size: float
    x: float
    y: float
    smile: float
    open: float
    gain: float
    shade: float


class Photo(NamedTuple):
    """points contiene los centros (x, y) del ojo izquierdo, el derecho y la boca."""

    person: int
    plane: np.ndarray
    points: tuple[tuple[float, float], ...]


def invent(source: Random) -> Person:
    return Person(*(source.uniform(*limits) for limits in RANGES))


def pose(source: Random, light: float) -> Pose:
    """light es la mayor diferencia de iluminación entre el centro y un lado, de 0 a 1."""
    return Pose(source.uniform(-14, 14) * pi / 180, source.uniform(.86, 1.12),
                source.uniform(-4, 4), source.uniform(-4, 4), source.uniform(-.09, .16),
                source.uniform(0, .07), source.uniform(.75, 1.15), source.uniform(-light, light))


def _cover(distance):
    """Cobertura de un píxel según su distancia al borde, en píxeles. Negativa es dentro."""
    return min(1.0, max(0.0, .5 - distance))


def _oval(x, y, a, b, power=2.0):
    """Distancia aproximada al borde de |x/a|ᵖ + |y/b|ᵖ = 1, en píxeles."""
    radius = (abs(x / a) ** power + abs(y / b) ** power) ** (1 / power)
    return (radius - 1) * min(a, b) * SCALE


def level(who: Person, view: Pose, x: float, y: float) -> float:
    """Tono del rostro de frente en (x, y), con y hacia abajo y sin iluminación."""
    value = 200.0

    def paint(tone, share):
        nonlocal value
        if share > 0:
            value += share * (tone - value)

    side = abs(x)
    paint(who.hair, _cover(_oval(x, y + .12, who.width + .10, 1.02)) if y < .55 else 0)
    # Debajo de los ojos el rostro llega hasta el mentón y encima, hasta el pelo.
    inside = _cover(_oval(x, y, who.width, who.chin if y > 0 else .92, who.square))
    if y < 0:
        inside *= 1 - _cover((y + who.line + .10 * x * x) * SCALE)
    paint(who.skin, inside)
    paint(who.hair, who.beard * inside * _cover((.62 - y) * SCALE))
    if -.45 < y < .25:
        dx = side - who.eyes
        paint(242, _cover(_oval(dx, y, who.eye * 1.25, who.eye * .62)))
        paint(35, _cover(_oval(dx, y, who.eye * .55, who.eye * .55)))
        paint(who.hair * .8, _cover(_oval(dx, y + .24 + who.tilt * dx, who.brow, who.thick)))
    if 0 < y < .7:
        paint(who.skin * .80, _cover(_oval(x - .03, y - who.nose / 2, .035, who.nose / 2)))
        paint(who.skin * .55, _cover(_oval(side - who.wing * .55, y - who.nose, who.wing * .5, .035)))
    # La sonrisa eleva los extremos de la boca y la ensancha.
    wide = who.mouth * (1 + view.smile)
    curve = y - who.height + view.smile * ((x / wide) ** 2 - .5)
    if abs(curve) < .3 and side < .6:
        paint(who.skin * .5, _cover(_oval(x, curve, wide, who.lips + view.open)))
        if view.open > .02:
            paint(30, _cover(_oval(x, curve, wide * .75, view.open)))
    return value


def photograph(who: Person, number: int, view: Pose, noise: float, source: Random, *,
               cancelled=None) -> Photo:
    """Gira, escala y traslada el rostro, lo ilumina y añade ruido normal."""
    c, s, size = cos(view.turn), sin(view.turn), SCALE * view.size
    # Los ojos quedan algo por encima del centro.
    middle = (SIDE / 2 - .5 + view.x, SIDE / 2 - 5 + view.y)
    plane = np.zeros((SIDE, SIDE), dtype=np.uint8)
    for row in scan_rows(SIDE, cancelled):
        for column in range(SIDE):
            dx, dy = (column - middle[0]) / size, (row - middle[1]) / size
            light = view.gain * (1 + view.shade * (2 * column / (SIDE - 1) - 1))
            value = light * level(who, view, c * dx + s * dy, c * dy - s * dx)
            if noise:
                value += source.gauss(0, noise)
            plane[row, column] = int(min(255.0, max(0.0, value)) + .5)
    marks = ((-who.eyes, 0), (who.eyes, 0), (0, who.height))
    return Photo(number, plane, tuple((middle[0] + size * (c * x - s * y),
                                       middle[1] + size * (s * x + c * y)) for x, y in marks))
