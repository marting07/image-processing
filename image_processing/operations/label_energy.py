"""Energía de Potts sobre píxeles vecinos, minimizada por ICM y por expansión alfa."""

from collections.abc import Callable, Sequence
from concurrent.futures import CancelledError
from math import exp, sqrt
from typing import NamedTuple

from .max_flow import Graph, build_graph, minimum_cut


class Model(NamedTuple):
    """costs[p][k] es el costo de dar la clase k al píxel p.

    La arista e une el par edges[e] y cuesta weights[e] si sus clases difieren.
    """

    costs: tuple[Sequence[float], ...]
    edges: tuple[tuple[int, int], ...]
    weights: tuple[float, ...]
    graph: Graph


class Energy(NamedTuple):
    data: float
    boundary: float

    @property
    def total(self):
        return self.data + self.boundary


class Labeling(NamedTuple):
    """history guarda la energía del inicio y de cada paso aceptado."""

    labels: tuple[int, ...]
    history: tuple[float, ...]
    converged: bool


def neighbor_pairs(width: int, height: int, connectivity: int = 4):
    """Pares de vecinos sin repetir y su distancia, con 4 u 8 vecinos."""
    if connectivity not in (4, 8):
        raise ValueError("La conectividad debe ser 4 u 8.")
    steps = [(1, 0, 1.0), (0, 1, 1.0)]
    if connectivity == 8:
        steps += [(1, 1, sqrt(2)), (-1, 1, sqrt(2))]
    return tuple((y * width + x, (y + j) * width + x + i, d)
                 for y in range(height) for x in range(width) for i, j, d in steps
                 if 0 <= x + i < width and y + j < height)


def build_model(values: Sequence[int], width: int, costs: Sequence[Sequence[float]],
                weight: float, contrast: float = 0, connectivity: int = 4) -> Model:
    """weight es λ. contrast > 0 abarata separar dos niveles que difieren más que él."""
    if len(values) != len(costs) or not width or len(values) % width:
        raise ValueError("Se requiere un costo por píxel de un plano rectangular.")
    if not weight >= 0 or not contrast >= 0:
        raise ValueError("El peso y el contraste no pueden ser negativos.")
    pairs = neighbor_pairs(width, len(values) // width, connectivity)
    weights = tuple(weight / d * (exp(-(int(values[p]) - int(values[q])) ** 2 / (2 * contrast ** 2))
                                  if contrast else 1.0) for p, q, d in pairs)
    edges = tuple((p, q) for p, q, _ in pairs)
    return Model(tuple(costs), edges, weights, build_graph(len(values), edges))


def energy(model: Model, labels: Sequence[int]) -> Energy:
    return Energy(sum(c[k] for c, k in zip(model.costs, labels, strict=True)),
                  sum(w for (p, q), w in zip(model.edges, model.weights) if labels[p] != labels[q]))


def cheapest(model: Model) -> tuple[int, ...]:
    """Mejor clase de cada píxel sin mirar a sus vecinos."""
    return tuple(min(range(len(c)), key=c.__getitem__) for c in model.costs)


def icm(model: Model, start: Sequence[int], *, limit: int = 50,
        cancelled: Callable[[], bool] | None = None) -> Labeling:
    """Cambia un píxel cada vez a su mejor clase con los vecinos fijos."""
    labels, (heads, leaving) = list(start), model.graph
    history = [energy(model, labels).total]
    for _ in range(limit):
        changed = False
        for p, costs in enumerate(model.costs):
            if p % 512 == 0 and cancelled is not None and cancelled():
                raise CancelledError
            # Coincidir con un vecino ahorra el peso de su arista.
            totals = list(costs)
            for arc in leaving[p]:
                totals[labels[heads[arc]]] -= model.weights[arc >> 1]
            best = min(range(len(totals)), key=totals.__getitem__)
            if totals[best] < totals[labels[p]] - 1e-12:
                labels[p] = best
                changed = True
        if not changed:
            return Labeling(tuple(labels), tuple(history), True)
        history.append(energy(model, labels).total)
    return Labeling(tuple(labels), tuple(history), False)


def expand(model: Model, labels: Sequence[int], alpha: int, *,
           cancelled: Callable[[], bool] | None = None) -> tuple[int, ...]:
    """Mejor cambio en el que cada píxel conserva su clase o toma alpha.

    Los nodos que quedan con la fuente conservan su clase.
    """
    terminals = [c[alpha] - c[k] for c, k in zip(model.costs, labels)]
    capacities = []
    for (p, q), w in zip(model.edges, model.weights):
        a, b = labels[p], labels[q]
        keep = w if a != b else 0.0
        # Costo si solo cambia q y si solo cambia p.
        second, first = (w if a != alpha else 0.0), (w if b != alpha else 0.0)
        terminals[p] += first - keep
        terminals[q] -= first
        capacities.extend((first + second - keep, 0.0))
    side = minimum_cut(model.graph, terminals, capacities, cancelled=cancelled).side
    return tuple(k if inside else alpha for k, inside in zip(labels, side))


def alpha_expansion(model: Model, start: Sequence[int], *, limit: int = 5,
                    cancelled: Callable[[], bool] | None = None) -> Labeling:
    """Repite las expansiones de cada clase hasta que ninguna reduce la energía.

    Con dos clases un solo corte desde la clase 0 da el mínimo exacto.
    """
    size = len(model.costs[0])
    if size == 2:
        constant = (0,) * len(model.costs)
        labels = expand(model, constant, 1, cancelled=cancelled)
        return Labeling(labels, (energy(model, start).total, energy(model, labels).total), True)
    labels = tuple(start)
    history = [energy(model, labels).total]
    idle = 0
    for step in range(limit * size):
        proposal = expand(model, labels, step % size, cancelled=cancelled)
        total = energy(model, proposal).total
        if total < history[-1] - 1e-7:
            labels, idle = proposal, 0
            history.append(total)
        else:
            idle += 1
            if idle == size:
                break
    return Labeling(labels, tuple(history), idle >= size)
