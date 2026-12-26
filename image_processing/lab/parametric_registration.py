"""Práctica 17A. Tres modelos de registro medidos en puntos de control reservados."""

from math import hypot, sqrt
from typing import NamedTuple

import numpy as np

from image_processing.lab.corners import figures
from image_processing.lab.point_links import SHARE, Links, describe_corners, link
from image_processing.lab.segmentation import SEED, with_noise
from image_processing.lab.texture import texture
from image_processing.operations.color import to_grayscale
from image_processing.operations.geometry import round_sample, warp
from image_processing.operations.matrix import IDENTITY, Matrix, affine, inverse, multiply, project
from image_processing.operations.parametric_registration import MODELS, Fit, register
from image_processing.operations.point_models import fit_affine, fit_translation


# Lado máximo del recorte y franja que se descarta tras simular el movimiento.
SIDE, MARGIN = 256, 32
# Fracciones del ancho y del alto donde se colocan los puntos de control.
SPOTS = (0.1, 0.3, 0.5, 0.7, 0.9)


class Motion(NamedTuple):
    """Desplazamiento en píxeles, giro en grados, escala y perspectiva en fracciones.

    Una perspectiva horizontal de 0,1 cambia el divisor un 10 % del centro a un lado.
    """

    tx: float
    ty: float
    angle: float
    scale: float
    horizontal: float
    vertical: float


class Field(NamedTuple):
    """truth lleva la referencia a la móvil. controls son puntos que el método no recibe.

    filled indica que el exterior negro entró en la móvil simulada.
    """

    plane: np.ndarray
    second: np.ndarray
    truth: Matrix | None
    controls: tuple[tuple[int, int], ...]
    filled: bool


class Estimate(NamedTuple):
    """shared es la fracción de la referencia que cae dentro de la móvil."""

    fit: Fit
    rmse: float
    mean: float | None
    worst: float | None
    aligned: np.ndarray
    difference: np.ndarray
    shared: float


class Detection(NamedTuple):
    """links y points describen el inicio con parejas. Son None si no se pidió o no bastan."""

    estimates: dict[str, Estimate]
    initial: Estimate
    links: Links | None
    points: Estimate | None


def _shift(x, y) -> Matrix:
    return (1.0, 0.0, x), (0.0, 1.0, y), IDENTITY[2]


def homography(width, height, motion: Motion) -> Matrix:
    """Perspectiva respecto al centro, seguida de escala, giro y traslación."""
    tx, ty, angle, scale, horizontal, vertical = motion
    cx, cy = (width - 1) / 2, (height - 1) / 2
    tilt = IDENTITY[0], IDENTITY[1], (horizontal / cx, vertical / cy, 1.0)
    centered = multiply(_shift(cx, cy), multiply(tilt, _shift(-cx, -cy)))
    return multiply(affine(width, height, tx=tx, ty=ty, sx=scale, sy=scale, angle=angle), centered)


def prepare(image, scene, frames, noise, motion, *, cancelled=None) -> Field:
    """frames contiene dos planos grises si la escena es un par real."""
    if scene == "frames":
        return Field(*frames, None, (), False)
    if scene not in ("image", "figures", "texture"):
        raise ValueError("Escena desconocida.")
    known = scene != "image"
    if scene == "figures":
        base = figures(0, cancelled=cancelled)[0]
    else:
        base = (texture(cancelled=cancelled) if known
                else to_grayscale(image, cancelled=cancelled))
    height, width = base.shape
    margin = min(MARGIN, min(height, width) // 8)
    inner = np.s_[margin:height - margin, margin:width - margin]
    rows, columns = height - 2 * margin, width - 2 * margin
    truth = homography(columns, rows, Motion(*motion))
    whole = multiply(_shift(margin, margin), multiply(truth, _shift(-margin, -margin)))
    planes = [np.ascontiguousarray(plane[inner])
              for plane in (base, warp(base, whole, cancelled=cancelled))]
    if known:
        # Cada imagen tiene su propio ruido.
        planes = [with_noise(plane, noise, seed=SEED + k, cancelled=cancelled)
                  for k, plane in enumerate(planes)]
    back = inverse(whole)
    corners = [project(back, x, y) for y in (margin, height - margin - 1)
               for x in (margin, width - margin - 1)]
    filled = any(p is None or not (0 <= p[0] <= width - 1 and 0 <= p[1] <= height - 1)
                 for p in corners)
    controls = []
    for y in (round(s * (rows - 1)) for s in SPOTS):
        for x in (round(s * (columns - 1)) for s in SPOTS):
            p = project(truth, x, y)
            # Un punto que sale del cuadro no tiene correspondencia.
            if p is not None and 0 <= p[0] <= columns - 1 and 0 <= p[1] <= rows - 1:
                controls.append((x, y))
    return Field(*planes, truth, tuple(controls), filled)


def distance(first, second, x, y):
    """Separación entre los destinos de (x, y) con dos transformaciones."""
    p, q = project(first, x, y), project(second, x, y)
    return float("inf") if p is None or q is None else hypot(p[0] - q[0], p[1] - q[1])


def _measure(field, fit, cancelled):
    """Lleva la móvil a la referencia. El exterior queda en negro y no cuenta."""
    # warp aplica el mapa inverso, así que H⁻¹ lee la móvil en Hx.
    aligned = warp(field.second, inverse(fit.matrix), cancelled=cancelled)
    height, width = field.plane.shape
    difference = np.zeros((height, width), dtype=np.uint8)
    target, source, output = map(memoryview, (field.plane, aligned, difference))
    total = count = 0
    for y in range(height):
        for x in range(width):
            p = project(fit.matrix, x, y)
            if p is None or not (0 <= p[0] <= width - 1 and 0 <= p[1] <= height - 1):
                continue
            gap = abs(target[y, x] - source[y, x])
            output[y, x] = min(255, round_sample(4 * gap))
            total += gap * gap
            count += 1
    gaps = ([distance(fit.matrix, field.truth, x, y) for x, y in field.controls]
            if field.truth is not None else [])
    return Estimate(fit, sqrt(total / count) if count else 0.0,
                    sum(gaps) / len(gaps) if gaps else None, max(gaps) if gaps else None,
                    aligned, difference, count / (width * height))


def _starts(links):
    """Matriz inicial de cada modelo, ajustada solo a las parejas que concuerdan."""
    source, target = ([points[i] for i in links.fit.inliers]
                      for points in (links.source, links.target))
    return {"translation": fit_translation(source, target), "affine": fit_affine(source, target),
            "projective": links.fit.matrix}


def detect(field, levels, limit, start="identity", *, cancelled=None) -> Detection:
    """Ajusta los tres modelos al mismo par. Ninguno recibe los puntos de control.

    Con start "points" cada modelo parte de parejas de esquinas. Si no bastan, de la identidad.
    """
    if start not in ("identity", "points"):
        raise ValueError("Inicio desconocido.")
    links = points = None
    starts, share = dict.fromkeys(MODELS, IDENTITY), 0.5
    if start == "points":
        links = link(*(describe_corners(plane, cancelled=cancelled)
                       for plane in (field.plane, field.second)), cancelled=cancelled)
        if links.fit is not None:
            starts, share = _starts(links), SHARE
            points = _measure(field, Fit(links.fit.matrix, (), True), cancelled)
    estimates = {
        name: _measure(field, register(field.plane, field.second, name, levels=levels, limit=limit,
                                       start=starts[name], share=share, cancelled=cancelled),
                       cancelled)
        for name in MODELS
    }
    return Detection(estimates, _measure(field, Fit(IDENTITY, (), True), cancelled), links, points)
