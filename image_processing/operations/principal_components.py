"""Componentes principales de pocas muestras con muchas medidas."""

from collections.abc import Sequence
from concurrent.futures import CancelledError
from math import copysign, hypot, sqrt
from operator import mul
from typing import NamedTuple


SWEEPS = 60


class Components(NamedTuple):
    """axes son vectores unitarios, ordenados de mayor a menor varianza."""

    mean: tuple[float, ...]
    axes: tuple[tuple[float, ...], ...]
    variances: tuple[float, ...]


def symmetric_eigen(rows: Sequence[Sequence[float]], *, cancelled=None):
    """Autovalores de mayor a menor y sus autovectores unitarios, por el método de Jacobi.

    Cada giro anula un par de elementos fuera de la diagonal. Los barridos se repiten hasta
    que su suma de cuadrados es despreciable.
    """
    size = len(rows)
    a = [list(map(float, row)) for row in rows]
    if not size or any(len(row) != size for row in a):
        raise ValueError("Se requiere una matriz cuadrada.")
    total = sum(v * v for row in a for v in row)
    if any(abs(a[i][j] - a[j][i]) > 1e-9 * (1 + sqrt(total)) for i in range(size) for j in range(i)):
        raise ValueError("La matriz debe ser simétrica.")
    vectors = [[float(i == j) for j in range(size)] for i in range(size)]
    for _ in range(SWEEPS):
        if sum(a[i][j] ** 2 for i in range(size) for j in range(i)) <= 1e-24 * total:
            break
        for p in range(size - 1):
            if cancelled is not None and cancelled():
                raise CancelledError
            for q in range(p + 1, size):
                if abs(a[p][q]) <= 1e-300:
                    continue
                # tan θ es la raíz menor de t² + 2kt − 1 = 0, que da el giro más pequeño.
                k = (a[q][q] - a[p][p]) / (2 * a[p][q])
                t = copysign(1, k) / (abs(k) + hypot(k, 1))
                c = 1 / hypot(t, 1)
                s = t * c
                up, uq = a[p], a[q]
                a[p] = [c * x - s * y for x, y in zip(up, uq)]
                a[q] = [s * x + c * y for x, y in zip(up, uq)]
                for row in a:
                    x, y = row[p], row[q]
                    row[p], row[q] = c * x - s * y, s * x + c * y
                x, y = vectors[p], vectors[q]
                vectors[p] = [c * m - s * n for m, n in zip(x, y)]
                vectors[q] = [s * m + c * n for m, n in zip(x, y)]
    order = sorted(range(size), key=lambda i: -a[i][i])
    return tuple(a[i][i] for i in order), tuple(tuple(vectors[i]) for i in order)


def principal_components(samples: Sequence[Sequence[float]], *, cancelled=None) -> Components:
    """Obtiene los ejes desde la matriz de productos entre muestras.

    Con n muestras de d medidas y n menor que d, X Xᵀ es de n × n y tiene los mismos autovalores
    no nulos que Xᵀ X, que es de d × d. Si X Xᵀ w = λ w, el eje es Xᵀ w / √λ.
    """
    count = len(samples)
    if count < 2:
        raise ValueError("Se necesitan al menos dos muestras.")
    mean = tuple(sum(column) / count for column in zip(*samples, strict=True))
    centered = [[v - m for v, m in zip(sample, mean)] for sample in samples]
    products = [[0.0] * count for _ in range(count)]
    for i, row in enumerate(centered):
        for j in range(i + 1):
            products[i][j] = products[j][i] = sum(map(mul, row, centered[j]))
    values, weights = symmetric_eigen(products, cancelled=cancelled)
    axes, variances = [], []
    for value, weight in zip(values, weights):
        # Al restar la media siempre queda al menos una dirección sin varianza.
        if value <= 1e-10 * values[0] or value <= 0:
            break
        scale = 1 / sqrt(value)
        axis = [0.0] * len(mean)
        for w, row in zip(weight, centered):
            axis = [a + scale * w * v for a, v in zip(axis, row)]
        axes.append(tuple(axis))
        variances.append(value / count)
    if not axes:
        raise ValueError("Las muestras son iguales.")
    return Components(mean, tuple(axes), tuple(variances))


def project(components: Components, sample: Sequence[float]) -> tuple[float, ...]:
    """Coordenadas de una muestra en los ejes."""
    centered = [v - m for v, m in zip(sample, components.mean, strict=True)]
    return tuple(sum(map(mul, axis, centered)) for axis in components.axes)
