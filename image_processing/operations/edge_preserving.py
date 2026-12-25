"""Membrana cuya suavidad cede en los saltos, por mínimos cuadrados reponderados."""

from collections.abc import Callable
from concurrent.futures import CancelledError
from math import isfinite, sqrt
from typing import NamedTuple

from .matrix import finite_real
from .membrane import Energy
from .regularization import System, conjugate_gradient


POTENTIALS = ("quadratic", "convex", "redescending")
# Tolerancia y máximo del gradiente conjugado dentro de cada paso.
INNER_TOLERANCE, INNER_LIMIT = 1e-4, 500


class Result(NamedTuple):
    """energies[k] es la energía tras k pasos y changes[k], el cambio relativo del paso k + 1."""

    values: tuple[float, ...]
    energies: tuple[Energy, ...]
    changes: tuple[float, ...]
    inner: int
    converged: bool


def potential(kind: str, difference: float, scale: float) -> float:
    """Coste del salto. Cerca de cero todos valen difference²."""
    square = difference * difference
    if kind == "quadratic":
        return square
    ratio = square / (scale * scale)
    if kind == "convex":
        # 2δ²(√(1 + t) − 1), sin restar dos valores casi iguales.
        return 2 * square / (sqrt(1 + ratio) + 1)
    if kind == "redescending":
        return square / (1 + ratio)
    raise ValueError("Potencial desconocido.")


def link(kind: str, difference: float, scale: float) -> float:
    """Factor ρ′(d) / 2d de la conexión, de uno sin salto a cero con uno grande."""
    if kind == "quadratic":
        return 1.0
    ratio = (difference / scale) ** 2
    if kind == "convex":
        return 1 / sqrt(1 + ratio)
    if kind == "redescending":
        return 1 / (1 + ratio) ** 2
    raise ValueError("Potencial desconocido.")


def differences(system: System, values):
    """Salto de cada píxel hacia la derecha y hacia abajo. Es cero donde no hay vecino."""
    height, width = system.shape
    right = [a - b for a, b in zip(values, values[1:])] + [0.0]
    for i in range(width - 1, height * width, width):
        right[i] = 0.0
    down = [a - b for a, b in zip(values, values[width:])] + [0.0] * width
    return right, down


def weighted_product(right, down):
    """Operador M + λL con un factor por conexión, sin construir la matriz."""
    def apply(system, values):
        weight, width = system.weight, system.shape[1]
        across, along = differences(system, values)
        across = [w * d for w, d in zip(right, across, strict=True)]
        along = [w * d for w, d in zip(down, along, strict=True)]
        # Lo que un píxel recibe por la izquierda o por arriba lo cedió su vecino.
        before, above = [0.0] + across[:-1], [0.0] * width + along[:-width]
        return [m * f + weight * (r - l + d - u) for m, f, r, l, d, u in
                zip(system.present, values, across, before, along, above, strict=True)]
    return apply


def robust_energy(system: System, values, kind: str, scale: float) -> Energy:
    """Fidelidad en los datos y suma del potencial, con cada conexión contada una vez."""
    fidelity = roughness = 0.0
    for f, g, m in zip(values, system.data, system.present, strict=True):
        fidelity += m * (f - g) ** 2
    for jumps in differences(system, values):
        for jump in jumps:
            roughness += potential(kind, jump, scale)
    total = fidelity + system.weight * roughness
    if not isfinite(total):
        raise ValueError("La energía excede la precisión disponible.")
    return Energy(fidelity, roughness, total)


def reweighted(system: System, start, kind: str, scale: float, tolerance: float, limit: int, *,
               cancelled: Callable[[], bool] | None = None) -> Result:
    """Alterna los factores de cada conexión y la solución del sistema lineal resultante.

    El sistema debe tener borde libre.

    Para cuando el cambio de un paso, relativo a la norma de f, no supera la
    tolerancia. La energía no aumenta salvo por el error del sistema interior.
    """
    scale = finite_real(scale)
    if scale <= 0:
        raise ValueError("La escala del salto debe ser positiva.")
    if not 0 < tolerance < 1:
        raise ValueError("La tolerancia debe estar entre 0 y 1.")
    if type(limit) is not int or limit < 1:
        raise ValueError("El máximo de pasos debe ser un entero positivo.")
    values = tuple(finite_real(v) for v in start)
    if len(values) != len(system.data):
        raise ValueError("El inicio debe tener un valor por píxel.")
    energies, changes, inner = [robust_energy(system, values, kind, scale)], [], 0
    while len(changes) < limit and (not changes or changes[-1] > tolerance):
        if cancelled is not None and cancelled():
            raise CancelledError
        factors = ([link(kind, jump, scale) for jump in jumps]
                   for jumps in differences(system, values))
        run = conjugate_gradient(system, values, INNER_TOLERANCE, INNER_LIMIT,
                                 apply=weighted_product(*factors), cancelled=cancelled)
        inner += len(run.history) - 1
        moved = size = 0.0
        for new, old in zip(run.values, values, strict=True):
            moved += (new - old) ** 2
            size += new * new
        values = run.values
        changes.append(sqrt(moved / size) if size else 0.0)
        energies.append(robust_energy(system, values, kind, scale))
    return Result(values, tuple(energies), tuple(changes), inner, changes[-1] <= tolerance)
