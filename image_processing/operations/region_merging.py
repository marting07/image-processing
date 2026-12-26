"""Unión de regiones sobre el grafo de vecinos, por aristas y por energía."""

from collections.abc import Sequence
from concurrent.futures import CancelledError
from typing import NamedTuple

from .label_energy import neighbor_pairs


class Merging(NamedTuple):
    """labels numera las regiones desde 0 en el orden en que aparecen por filas.

    small cuenta las uniones hechas solo por el tamaño mínimo.
    """

    labels: tuple[int, ...]
    sizes: tuple[int, ...]
    means: tuple[float, ...]
    small: int


def _check(cancelled):
    if cancelled is not None and cancelled():
        raise CancelledError


def _root(parents, p):
    """Representante de la región. Acorta el camino recorrido a la mitad."""
    while parents[p] != p:
        parents[p] = p = parents[parents[p]]
    return p


def _validate(values, width, scale):
    if width < 1 or not len(values) or len(values) % width:
        raise ValueError("Se requiere un plano rectangular.")
    if not scale >= 0:
        raise ValueError("La escala no puede ser negativa.")


def _finish(values, parents, small, cancelled) -> Merging:
    names, labels, sizes, totals = {}, [], [], []
    for p, value in enumerate(values):
        if not p % 4096:
            _check(cancelled)
        label = names.setdefault(_root(parents, p), len(names))
        if label == len(sizes):
            sizes.append(0)
            totals.append(0)
        labels.append(label)
        sizes[label] += 1
        totals[label] += value
    return Merging(tuple(labels), tuple(sizes), tuple(t / n for t, n in zip(totals, sizes)), small)


def merge_edges(values: Sequence[float], width: int, scale: float, minimum: int = 1,
                connectivity: int = 4, *, cancelled=None) -> Merging:
    """Une por la arista más débil si no supera la variación interna más scale / tamaño.

    Al final cada región con menos de minimum píxeles se une por su arista más débil.
    """
    _validate(values, width, scale)
    if minimum < 1:
        raise ValueError("El tamaño mínimo debe ser positivo.")
    edges = sorted((abs(values[p] - values[q]), p, q)
                   for p, q, _ in neighbor_pairs(width, len(values) // width, connectivity))
    parents, sizes = list(range(len(values))), [1] * len(values)
    # Mayor arista que admite cada región.
    limits = [float(scale)] * len(values)
    small = 0
    for final in (False, True):
        for step, (weight, p, q) in enumerate(edges):
            if not step % 4096:
                _check(cancelled)
            a, b = _root(parents, p), _root(parents, q)
            if a == b:
                continue
            if final:
                if sizes[a] >= minimum and sizes[b] >= minimum:
                    continue
                small += 1
            elif weight > limits[a] or weight > limits[b]:
                continue
            if sizes[a] < sizes[b]:
                a, b = b, a
            parents[b] = a
            sizes[a] += sizes[b]
            # Las aristas llegan en orden, así que esta es la mayor de la región.
            limits[a] = weight + scale / sizes[a]
    return _finish(values, parents, small, cancelled)


def merge_energy(values: Sequence[float], width: int, scale: float, levels: int = 12, *,
                 cancelled=None) -> Merging:
    """Une cada región con la vecina que menos error añade por unidad de frontera.

    Unir A y B añade |A||B| / (|A| + |B|) (media A − media B)² al error cuadrático. El límite se
    duplica en cada nivel hasta scale. Al terminar ninguna pareja vecina queda por debajo de scale.
    """
    _validate(values, width, scale)
    if levels < 1:
        raise ValueError("Se requiere al menos un nivel.")
    count = len(values)
    parents, sizes, totals = list(range(count)), [1] * count, list(values)
    # borders[a][b] es la longitud de la frontera entre dos regiones vivas.
    borders = [{} for _ in range(count)]
    for p, q, _ in neighbor_pairs(width, count // width):
        borders[p][q] = borders[q][p] = 1
    alive = range(count)
    for level in range(levels):
        limit = scale / 2 ** (levels - 1 - level)
        changed = True
        while changed:
            changed = False
            for step, a in enumerate(alive):
                if not step % 1024:
                    _check(cancelled)
                if parents[a] != a or not borders[a]:
                    continue
                size, mean = sizes[a], totals[a] / sizes[a]
                cost, b = min((size * sizes[c] / (size + sizes[c])
                               * (mean - totals[c] / sizes[c]) ** 2 / length, c)
                              for c, length in borders[a].items())
                if cost > limit:
                    continue
                # Se conserva la región con más vecinas para mover menos fronteras.
                if len(borders[a]) < len(borders[b]):
                    a, b = b, a
                parents[b] = a
                sizes[a] += sizes[b]
                totals[a] += totals[b]
                del borders[a][b], borders[b][a]
                for c, length in borders[b].items():
                    del borders[c][b]
                    borders[a][c] = borders[c][a] = borders[a].get(c, 0) + length
                borders[b].clear()
                changed = True
            alive = [a for a in alive if parents[a] == a]
    return _finish(values, parents, 0, cancelled)
