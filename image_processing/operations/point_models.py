"""Traslación y modelo afín ajustados a parejas de puntos por mínimos cuadrados."""

from collections.abc import Sequence

from .matrix import IDENTITY, Matrix
from .normal_equations import solve


Point = tuple[float, float]


def _pairs(source, target, fewest):
    if len(source) != len(target) or len(source) < fewest:
        raise ValueError(f"Se requieren al menos {fewest} parejas.")


def fit_translation(source: Sequence[Point], target: Sequence[Point]) -> Matrix:
    """La media de los desplazamientos minimiza la suma de errores al cuadrado."""
    _pairs(source, target, 1)
    count = len(source)
    dx, dy = (sum(q[i] - p[i] for p, q in zip(source, target)) / count for i in (0, 1))
    return (1.0, 0.0, dx), (0.0, 1.0, dy), IDENTITY[2]


def fit_similarity(source: Sequence[Point], target: Sequence[Point]) -> Matrix:
    """Giro, escala uniforme y traslación que minimizan la suma de distancias al cuadrado.

    Con dos parejas el ajuste es exacto.
    """
    _pairs(source, target, 2)
    count = len(source)
    mx, my, mu, mv = (sum(p[axis] for p in points) / count
                      for points in (source, target) for axis in (0, 1))
    rows = [(x - mx, y - my, u - mu, v - mv) for (x, y), (u, v) in zip(source, target)]
    spread = sum(x * x + y * y for x, y, _, _ in rows)
    if spread == 0:
        raise ValueError("Los puntos deben ser distintos.")
    a = sum(x * u + y * v for x, y, u, v in rows) / spread
    b = sum(x * v - y * u for x, y, u, v in rows) / spread
    return (a, -b, mu - a * mx + b * my), (b, a, mv - b * mx - a * my), IDENTITY[2]


def fit_affine(source: Sequence[Point], target: Sequence[Point]) -> Matrix:
    """Cada fila es un sistema con (x, y, 1) medido desde el centro de los puntos."""
    _pairs(source, target, 3)
    count = len(source)
    cx, cy = (sum(p[i] for p in source) / count for i in (0, 1))
    rows = [(x - cx, y - cy, 1.0) for x, y in source]
    normal = [[sum(r[i] * r[j] for r in rows) for j in range(3)] for i in range(3)]
    output = []
    for axis in (0, 1):
        # solve resuelve H δ = −g.
        a, b, c = solve(normal, [-sum(r[i] * q[axis] for r, q in zip(rows, target))
                                 for i in range(3)])
        output.append((a, b, c - a * cx - b * cy))
    return output[0], output[1], IDENTITY[2]
