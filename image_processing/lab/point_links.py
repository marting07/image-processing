"""Parejas de esquinas entre dos fotos, comunes al registro y a la panorámica."""

from typing import NamedTuple

from image_processing.lab.segmentation import SEED
from image_processing.operations.point_matching import describe, match
from image_processing.operations.ransac import Consensus, ransac
from image_processing.operations.structure_tensor import local_maxima, structure_tensor


# Menos parejas que estas no se distinguen de una coincidencia.
FEWEST, MAX_POINTS = 12, 300
RADIUS, FRACTION = 4, 0.005
# Fracción mínima que deben compartir dos fotos si se parte de sus parejas.
SHARE = 0.1


class Links(NamedTuple):
    """fit es None si las parejas no bastan para fijar una homografía."""

    source: tuple[tuple[int, int], ...]
    target: tuple[tuple[int, int], ...]
    fit: Consensus | None


def corners(plane, *, cancelled=None):
    """Esquinas de la 14A, de mayor a menor respuesta y separadas al menos cuatro píxeles."""
    tensor = structure_tensor(plane, 1.0, 1.5, cancelled=cancelled)
    return tuple((p.x, p.y) for p in local_maxima(tensor.minor, FRACTION, RADIUS, tensor.margin,
                                                  cancelled=cancelled)[:MAX_POINTS])


def describe_corners(plane, *, cancelled=None):
    """Esquinas cuyo parche cabe en el plano y sus descriptores."""
    return describe(plane, corners(plane, cancelled=cancelled), cancelled=cancelled)


def link(first, second, ratio=0.8, tolerance=3.0, *, cancelled=None) -> Links:
    """Empareja dos resultados de describe_corners y separa las parejas que concuerdan."""
    (points, patches), (others, codes) = first, second
    found = match(patches, codes, ratio, cancelled=cancelled)
    source, target = (tuple(points[m.first] for m in found), tuple(others[m.second] for m in found))
    fit = None
    if len(found) >= FEWEST:
        try:
            fit = ransac(source, target, tolerance, seed=SEED, cancelled=cancelled)
        except ValueError:  # Ninguna muestra fija una homografía.
            pass
    return Links(source, target, fit if fit and len(fit.inliers) >= FEWEST else None)
