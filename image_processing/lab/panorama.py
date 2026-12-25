"""Práctica 17C. Panorámica con registro proyectivo y corrección no paramétrica."""

from concurrent.futures import CancelledError
from math import atan, cos, hypot, pi, radians, sin, sqrt
from random import Random
from typing import NamedTuple

import numpy as np

from image_processing.lab.segmentation import SEED
from image_processing.operations.demons import demons, determinants
from image_processing.operations.geometry import round_sample
from image_processing.operations.matrix import IDENTITY, Matrix, inverse, multiply, project
from image_processing.operations.mosaic import (
    Layer, Layout, Patch, add_shifts, blend, gray_plane, layout, overlap_gain, overlap_planes,
    render, shared,
)
from image_processing.operations.parametric_registration import register
from image_processing.operations.point_matching import describe, match
from image_processing.operations.ransac import ransac
from image_processing.operations.structure_tensor import local_maxima, structure_tensor


METHODS = ("points", "projective", "deformable")
WIDTH, HEIGHT = 512, 256
# Menos parejas que estas no se distinguen de una coincidencia.
FEWEST, MAX_POINTS = 12, 300
RADIUS, FRACTION = 4, 0.005
# Fracción mínima compartida por dos fotos consecutivas.
SHARE = 0.1
LEVELS, ITERATIONS = 2, 20
SPOTS = tuple((i + 1) / 12 for i in range(11))


class View(NamedTuple):
    """Cámara simulada. matrix lleva la foto a la escena antes de la deformación."""

    matrix: Matrix
    amplitude: float
    phase: float

    def ripple(self, x, y):
        """Deformación suave de la foto, con un periodo de 128 píxeles."""
        return (self.amplitude * sin(2 * pi * y / 128 + self.phase),
                self.amplitude * sin(2 * pi * x / 128 + self.phase))

    def scene(self, x, y):
        u, v = self.ripple(x, y)
        return project(self.matrix, x + u, y + v)

    def photo(self, x, y):
        """Invierte scene por punto fijo. La deformación es una contracción."""
        p = project(inverse(self.matrix), x, y)
        a, b = p
        for _ in range(60):
            u, v = self.ripple(a, b)
            a, b = p[0] - u, p[1] - v
        return a, b


class Pair(NamedTuple):
    """Emparejamiento de la foto k con la k + 1. matrix lleva la primera a la segunda."""

    first: tuple[tuple[int, int], ...]
    second: tuple[tuple[int, int], ...]
    inliers: tuple[int, ...]
    trials: int
    matrix: Matrix
    gain: float
    truth: tuple[tuple[float, float, float, float], ...] | None


class Field(NamedTuple):
    """gains iguala el brillo de cada foto con el de la central."""

    photos: tuple[np.ndarray, ...]
    pairs: tuple[Pair, ...]
    center: int
    canvas: Layout
    gains: tuple[float, ...]


class Estimate(NamedTuple):
    """difference muestra ×4 la diferencia de brillo entre fotos consecutivas en su zona común."""

    panorama: np.ndarray
    difference: np.ndarray
    layout: Layout
    rmse: float
    mean: float | None
    worst: float | None
    folded: int


class Detection(NamedTuple):
    estimates: dict[str, Estimate]


def mural(*, cancelled=None) -> np.ndarray:
    """Rectángulos y discos de color con semilla fija sobre un degradado con grano."""
    random = Random(SEED)
    image = np.empty((HEIGHT, WIDTH, 3), dtype=np.uint8)
    shapes = [(random.randrange(WIDTH), random.randrange(HEIGHT), random.randint(6, 26),
               random.randint(6, 26), random.random() < 0.3,
               tuple(random.randint(30, 225) for _ in range(3))) for _ in range(170)]
    for y in range(HEIGHT):
        if cancelled is not None and cancelled():
            raise CancelledError
        for x in range(WIDTH):
            color = 90 + 80 * x / WIDTH, 120 + 60 * y / HEIGHT, 170 - 60 * x / WIDTH
            for cx, cy, w, h, disc, tone in shapes:
                if (hypot(x - cx, y - cy) <= w if disc else abs(x - cx) <= w and abs(y - cy) <= h):
                    color = tone
            grain = random.uniform(-10, 10)
            image[y, x] = [round_sample(c + grain) for c in color]
    return image


def cameras(size, count, overlap, roll, amplitude) -> tuple[tuple[View, ...], tuple[int, int]]:
    """Giros de una cámara fija que recorren la escena y el tamaño (alto, ancho) de cada foto.

    La escena es lo que vería una cámara central de gran angular. Girar la cámara sin
    desplazarla cambia la foto por la homografía K R K⁻¹.
    """
    height, width = size
    focal, cx, cy = float(width), (width - 1) / 2, (height - 1) / 2
    # Se reduce la foto hasta que todas caben en la escena.
    for percent in range(100, 30, -2):
        columns = int(percent / 100 * width / (1 + (count - 1) * (1 - overlap)))
        # Una proporción de 3:4 evita fotos muy altas en una escena cuadrada.
        rows = min(int(percent / 100 * height), 4 * columns // 3)
        step = columns * (1 - overlap)
        views = []
        for k in range(count):
            turn = atan((k - (count - 1) / 2) * step / focal)
            tilt = radians(roll) * (-1) ** k
            a, b, c, s = cos(turn), sin(turn), cos(tilt), sin(tilt)
            back = ((1.0, 0.0, -(columns - 1) / 2), (0.0, 1.0, -(rows - 1) / 2), (0.0, 0.0, focal))
            spin = multiply(((a, 0.0, b), (0.0, 1.0, 0.0), (-b, 0.0, a)),
                            ((c, -s, 0.0), (s, c, 0.0), IDENTITY[2]))
            front = ((focal, 0.0, cx), (0.0, focal, cy), IDENTITY[2])
            views.append(View(multiply(front, multiply(spin, back)), amplitude, 2.1 * k))
        edges = [view.scene(x, y) for view in views
                 for x, y in ([(x, y) for x in range(0, columns, 4) for y in (0, rows - 1)]
                              + [(x, y) for y in range(0, rows, 4) for x in (0, columns - 1)]
                              + [(columns - 1, rows - 1)])]
        if all(0 <= x <= width - 1 and 0 <= y <= height - 1 for x, y in edges):
            return tuple(views), (rows, columns)
    raise ValueError("Las fotos no caben en la escena. Reduce el giro o la deformación.")


def shoot(scene, view, size, exposure, noise, seed, *, cancelled=None) -> np.ndarray:
    """Fotografía la escena con una exposición y un ruido propios."""
    random, source = Random(seed), scene.tolist()
    if scene.ndim == 2:
        source = [[(v,) for v in row] for row in source]
    height, width = size
    output = np.empty((height, width, *scene.shape[2:]), dtype=np.uint8)
    for y in range(height):
        if cancelled is not None and cancelled():
            raise CancelledError
        for x in range(width):
            u, v = view.scene(x, y)
            left, top = min(int(u), scene.shape[1] - 2), min(int(v), scene.shape[0] - 2)
            s, t = u - left, v - top
            corners = (source[top][left], source[top][left + 1],
                       source[top + 1][left], source[top + 1][left + 1])
            value = [exposure * ((1 - t) * ((1 - s) * a + s * b) + t * ((1 - s) * c + s * d))
                     + (random.gauss(0, noise) if noise else 0) for a, b, c, d in zip(*corners)]
            value = [min(255, max(0, round_sample(v))) for v in value]
            output[y, x] = value[0] if scene.ndim == 2 else value
    return output


def corners(plane, *, cancelled=None):
    """Esquinas de la 14A, de mayor a menor respuesta y separadas al menos cuatro píxeles."""
    tensor = structure_tensor(plane, 1.0, 1.5, cancelled=cancelled)
    return tuple((p.x, p.y) for p in local_maxima(tensor.minor, FRACTION, RADIUS, tensor.margin,
                                                  cancelled=cancelled)[:MAX_POINTS])


def _controls(first, second, size):
    """Puntos conocidos de una pareja, (x, y) en la primera foto y (u, v) en la segunda."""
    height, width = size
    output = []
    for y in (s * (height - 1) for s in SPOTS):
        for x in (s * (width - 1) for s in SPOTS):
            u, v = second.photo(*first.scene(x, y))
            if 0 <= u <= width - 1 and 0 <= v <= height - 1:
                output.append((x, y, u, v))
    return tuple(output)


def prepare(image, scene, photos, count, overlap, roll, exposure, amplitude, noise,
            ratio, tolerance, *, cancelled=None) -> Field:
    """Empareja las fotos consecutivas. photos contiene las del usuario o está vacía."""
    views = None
    if scene in ("image", "figures"):
        whole = mural(cancelled=cancelled) if scene == "figures" else image
        views, size = cameras(whole.shape[:2], count, overlap, roll, amplitude)
        if min(size) < 48:
            raise ValueError("La imagen es pequeña para repartirla en fotos. Usa una mayor.")
        photos = tuple(shoot(whole, view, size, 1 + exposure * (-1) ** k if k else 1.0, noise,
                             SEED + k, cancelled=cancelled) for k, view in enumerate(views))
    elif scene != "frames":
        raise ValueError("Escena desconocida.")
    planes = [gray_plane(photo) for photo in photos]
    described = [describe(plane, corners(plane, cancelled=cancelled), cancelled=cancelled)
                 for plane in planes]
    pairs = []
    for k in range(len(photos) - 1):
        (points, patches), (others, codes) = described[k], described[k + 1]
        found = match(patches, codes, ratio, cancelled=cancelled)
        source, target = (tuple(points[m.first] for m in found),
                          tuple(others[m.second] for m in found))
        reason = (f"No se pudo unir la foto {k + 1} con la {k + 2}. Hacen falta más zona común "
                  "o más textura.")
        if len(found) < FEWEST:
            raise ValueError(reason)
        try:
            fit = ransac(source, target, tolerance, seed=SEED, cancelled=cancelled)
        except ValueError as error:
            raise ValueError(reason) from error
        if len(fit.inliers) < FEWEST:
            raise ValueError(reason)
        truth = _controls(views[k], views[k + 1], planes[0].shape) if views else None
        pairs.append(Pair(source, target, fit.inliers, fit.trials, fit.matrix,
                          overlap_gain(planes[k], planes[k + 1], fit.matrix), truth))
    center = (len(photos) - 1) // 2
    gains = [1.0] * len(photos)
    for k in range(center - 1, -1, -1):
        gains[k] = gains[k + 1] / pairs[k].gain
    for k in range(center, len(pairs)):
        gains[k + 1] = gains[k] * pairs[k].gain
    return Field(photos, tuple(pairs), center,
                 layout([p.matrix for p in pairs], center, planes[0].shape), tuple(gains))


def _layers(field, canvas, shifts, cancelled) -> list[Layer]:
    return [render(photo, h, canvas.shape, gain, shift, cancelled=cancelled)
            for photo, h, gain, shift in zip(field.photos, canvas.matrices, field.gains, shifts,
                                             strict=True)]


def _destination(canvas, k, patch, x, y):
    """Lleva un punto de la foto k a la k + 1 a través del lienzo y del campo local."""
    p = project(canvas.matrices[k], x, y)
    if patch is not None:
        rows, columns = patch.shape
        half = rows * columns
        a = min(columns - 1.0, max(0.0, p[0] - patch.left))
        b = min(rows - 1.0, max(0.0, p[1] - patch.top))
        left, top = min(int(a), columns - 2), min(int(b), rows - 2)
        s, t = a - left, b - top
        moved = []
        for start in (0, half):
            i = start + top * columns + left
            moved.append((1 - t) * ((1 - s) * patch.flow[i] + s * patch.flow[i + 1])
                         + t * ((1 - s) * patch.flow[i + columns] + s * patch.flow[i + columns + 1]))
        p = p[0] + moved[0], p[1] + moved[1]
    return project(inverse(canvas.matrices[k + 1]), *p)


def _measure(field, canvas, layers, patches) -> Estimate:
    height, width = canvas.shape
    difference = np.zeros((height, width), dtype=np.uint8)
    total = count = 0
    for first, second in zip(layers, layers[1:]):
        for k, (a, b) in enumerate(zip(first.weights, second.weights)):
            if a and b:
                gap = abs(first.gray[k] - second.gray[k])
                total += gap * gap
                count += 1
                difference[k // width, k % width] = min(255, round_sample(4 * gap))
    errors = []
    for k, pair in enumerate(field.pairs):
        for x, y, u, v in pair.truth or ():
            p = _destination(canvas, k, patches[k], x, y)
            errors.append(hypot(p[0] - u, p[1] - v))
    folded = sum(d <= 0 for patch in patches if patch is not None
                 for d in determinants(patch.flow, patch.shape))
    return Estimate(blend(layers, canvas.shape), difference, canvas,
                    sqrt(total / count) if count else 0.0,
                    sum(errors) / len(errors) if errors else None,
                    max(errors) if errors else None, folded)


def detect(field, passes, *, cancelled=None) -> Detection:
    """Une las fotos solo con los puntos, con el registro proyectivo y con los demonios."""
    size = field.photos[0].shape[:2]
    nothing = [None] * len(field.photos)
    still = [None] * len(field.pairs)
    base = _layers(field, field.canvas, nothing, cancelled)
    estimates = {"points": _measure(field, field.canvas, base, still)}

    planes = [gray_plane(photo, gain) for photo, gain in zip(field.photos, field.gains)]
    steps = [register(planes[k], planes[k + 1], "projective", levels=LEVELS, limit=ITERATIONS,
                      start=pair.matrix, share=SHARE, cancelled=cancelled).matrix
             for k, pair in enumerate(field.pairs)]
    canvas = layout(steps, field.center, size)
    layers = _layers(field, canvas, nothing, cancelled)
    estimates["projective"] = _measure(field, canvas, layers, still)

    patches = []
    total = canvas.shape[0] * canvas.shape[1]
    shifts = [[0.0] * (2 * total) for _ in field.photos]
    for k in range(len(field.pairs)):
        box = shared(layers[k], layers[k + 1], canvas.shape)
        if box is None:
            raise ValueError("Dos fotos consecutivas dejaron de compartir una zona.")
        first, second = overlap_planes(layers[k], layers[k + 1], canvas.shape, box)
        fit = demons(first, second, levels=LEVELS, limit=ITERATIONS, passes=passes,
                     cancelled=cancelled)
        patch = Patch(box[0], box[1], first.shape, fit.flow)
        patches.append(patch)
        add_shifts(layers[k], layers[k + 1], patch, canvas.shape, shifts[k], shifts[k + 1])
    estimates["deformable"] = _measure(field, canvas, _layers(field, canvas, shifts, cancelled),
                                       patches)
    return Detection(estimates)
