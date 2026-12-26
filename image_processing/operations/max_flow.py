"""Flujo máximo con dos árboles de búsqueda, según Boykov y Kolmogorov."""

from collections import deque
from collections.abc import Callable, Sequence
from concurrent.futures import CancelledError
from typing import NamedTuple


FREE, SOURCE, SINK = 0, 1, 2
# Padres especiales. Los demás valores son arcos.
TERMINAL, ORPHAN, NONE = -1, -2, -3
# Una capacidad menor es redondeo y se trata como agotada.
EPSILON = 1e-9


class Graph(NamedTuple):
    """La arista k une dos nodos con los arcos 2k (ida) y 2k + 1 (vuelta).

    heads es el destino de cada arco y leaving, los arcos que salen de cada nodo.
    """

    heads: tuple[int, ...]
    leaving: tuple[tuple[int, ...], ...]


class Cut(NamedTuple):
    """side indica si el nodo queda con la fuente. flow es también el costo del corte."""

    flow: float
    side: tuple[bool, ...]


def build_graph(size: int, edges: Sequence[tuple[int, int]]) -> Graph:
    heads, leaving = [], [[] for _ in range(size)]
    for p, q in edges:
        if not (0 <= p < size and 0 <= q < size) or p == q:
            raise ValueError("Cada arista debe unir dos nodos distintos del grafo.")
        leaving[p].append(len(heads))
        leaving[q].append(len(heads) + 1)
        heads.extend((q, p))
    return Graph(tuple(heads), tuple(map(tuple, leaving)))


def minimum_cut(graph: Graph, terminals: Sequence[float], capacities: Sequence[float], *,
                cancelled: Callable[[], bool] | None = None) -> Cut:
    """Separa la fuente del sumidero con el menor costo.

    terminals[p] > 0 es la capacidad de la fuente a p y su opuesto negativo, la de p al
    sumidero. capacities contiene la capacidad de cada arco.
    """
    heads, leaving = graph
    size = len(leaving)
    if len(terminals) != size or len(capacities) != len(heads):
        raise ValueError("Se requiere una capacidad por nodo y por arco.")
    if any(not c >= 0 for c in capacities):
        raise ValueError("Las capacidades de los arcos no pueden ser negativas.")
    rest, excess = list(capacities), list(terminals)
    tree, parent = [FREE] * size, [NONE] * size
    # stamp y depth guardan la última vez que se comprobó el camino hasta la raíz.
    stamp, depth = [0] * size, [0] * size
    active = deque()
    for p, value in enumerate(excess):
        if abs(value) > EPSILON:
            tree[p] = SOURCE if value > 0 else SINK
            parent[p], depth[p] = TERMINAL, 1
            active.append(p)
    flow, clock = 0.0, 0

    while active:
        if cancelled is not None and cancelled():
            raise CancelledError
        p = active[0]
        side = tree[p]
        if side == FREE:
            active.popleft()
            continue
        # Crecimiento. Se buscan arcos con capacidad hacia nodos libres o del otro árbol.
        bridge = NONE
        for arc in leaving[p]:
            if (rest[arc] if side == SOURCE else rest[arc ^ 1]) <= EPSILON:
                continue
            q = heads[arc]
            other = tree[q]
            if other == FREE:
                tree[q], parent[q] = side, arc ^ 1
                stamp[q], depth[q] = stamp[p], depth[p] + 1
                active.append(q)
            elif other != side:
                bridge = arc if side == SOURCE else arc ^ 1
                break
            elif stamp[q] <= stamp[p] and depth[q] > depth[p] + 1:
                # Colgar q de p acorta su camino.
                parent[q], stamp[q], depth[q] = arc ^ 1, stamp[p], depth[p] + 1
        if bridge == NONE:
            active.popleft()
            continue

        # Aumento. bridge va del árbol de la fuente al del sumidero.
        start, end = heads[bridge ^ 1], heads[bridge]
        amount = rest[bridge]
        q = start
        while parent[q] != TERMINAL:
            amount = min(amount, rest[parent[q] ^ 1])
            q = heads[parent[q]]
        amount = min(amount, excess[q])
        q = end
        while parent[q] != TERMINAL:
            amount = min(amount, rest[parent[q]])
            q = heads[parent[q]]
        amount = min(amount, -excess[q])
        orphans = deque()
        rest[bridge] -= amount
        rest[bridge ^ 1] += amount
        q = start
        while parent[q] != TERMINAL:
            arc = parent[q]
            rest[arc] += amount
            rest[arc ^ 1] -= amount
            above = heads[arc]
            if rest[arc ^ 1] <= EPSILON:
                parent[q] = ORPHAN
                orphans.append(q)
            q = above
        excess[q] -= amount
        if excess[q] <= EPSILON:
            parent[q] = ORPHAN
            orphans.append(q)
        q = end
        while parent[q] != TERMINAL:
            arc = parent[q]
            rest[arc] -= amount
            rest[arc ^ 1] += amount
            above = heads[arc]
            if rest[arc] <= EPSILON:
                parent[q] = ORPHAN
                orphans.append(q)
            q = above
        excess[q] += amount
        if -excess[q] <= EPSILON:
            parent[q] = ORPHAN
            orphans.append(q)
        flow += amount
        clock += 1

        # Adopción. Cada huérfano busca otro padre unido todavía a su raíz.
        while orphans:
            q = orphans.popleft()
            side = tree[q]
            best, nearest = NONE, None
            for arc in leaving[q]:
                r = heads[arc]
                if tree[r] != side or (rest[arc ^ 1] if side == SOURCE else rest[arc]) <= EPSILON:
                    continue
                # Sube hasta la raíz o hasta un nodo ya comprobado en esta vuelta.
                steps, node = 0, r
                while True:
                    if stamp[node] == clock:
                        steps += depth[node]
                        break
                    above = parent[node]
                    steps += 1
                    if above == TERMINAL:
                        stamp[node], depth[node] = clock, 1
                        break
                    if above < 0:
                        steps = None
                        break
                    node = heads[above]
                if steps is None:
                    continue
                if nearest is None or steps < nearest:
                    best, nearest = arc, steps
                node = r
                while stamp[node] != clock:
                    stamp[node], depth[node] = clock, steps
                    steps -= 1
                    node = heads[parent[node]]
            if best != NONE:
                parent[q], stamp[q], depth[q] = best, clock, nearest + 1
                continue
            for arc in leaving[q]:
                r = heads[arc]
                if tree[r] != side:
                    continue
                if (rest[arc ^ 1] if side == SOURCE else rest[arc]) > EPSILON:
                    active.append(r)
                if parent[r] >= 0 and heads[parent[r]] == q:
                    parent[r] = ORPHAN
                    orphans.append(r)
            tree[q], parent[q] = FREE, NONE
    return Cut(flow, tuple(side == SOURCE for side in tree))


def cut_cost(graph: Graph, terminals: Sequence[float], capacities: Sequence[float],
             side: Sequence[bool]) -> float:
    """Capacidad total que pasa de la parte de la fuente a la del sumidero."""
    total = 0.0
    for p, inside in enumerate(side):
        total += max(0.0, -terminals[p]) if inside else max(0.0, terminals[p])
        if inside:
            total += sum(capacities[arc] for arc in graph.leaving[p] if not side[graph.heads[arc]])
    return total
