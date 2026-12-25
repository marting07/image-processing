"""Métodos para (M + λL)f = Mg, la membrana de 9E, con borde libre o periódico.

L compara cada píxel con sus vecinos arriba, abajo, izquierda y derecha. M es
diagonal y vale uno donde hay dato y cero donde falta.
"""

from collections.abc import Callable
from concurrent.futures import CancelledError
from math import isfinite, sqrt
from typing import NamedTuple

import numpy as np

from image_processing.core.image import validate_image

from .matrix import finite_real
from .membrane import Energy, solve


MAX_ITERATIONS = 5000


class System(NamedTuple):
    """Valores por filas. data es Mg, present, la diagonal de M y near, los índices vecinos."""

    data: tuple[float, ...]
    present: tuple[int, ...]
    near: tuple[tuple[int, ...], ...]
    weight: float
    shape: tuple[int, int]


class Run(NamedTuple):
    """history[k] es ‖Mg − Af‖ / ‖Mg‖ tras k iteraciones. history[0] es el inicio."""

    values: tuple[float, ...]
    history: tuple[float, ...]
    converged: bool


def _check(cancelled):
    if cancelled is not None and cancelled():
        raise CancelledError


def build_system(plane: np.ndarray, weight: float, periodic: bool,
                 mask: np.ndarray | None = None) -> System:
    """En el borde libre faltan los vecinos externos. En el periódico se pasa al lado opuesto.

    mask vale cero en los píxeles perdidos. Con None se conservan todos.
    """
    validate_image(plane)
    if plane.ndim != 2:
        raise ValueError("Se requiere un plano en escala de grises.")
    weight = finite_real(weight)
    if weight < 0:
        raise ValueError("El peso de la suavidad debe ser no negativo.")
    height, width = plane.shape
    present = (1,) * (height * width)
    if mask is not None:
        validate_image(mask)
        if mask.shape != plane.shape:
            raise ValueError("La máscara debe tener la forma de la imagen.")
        present = tuple(1 if value else 0 for row in mask.tolist() for value in row)
        if not any(present):
            raise ValueError("Se necesita al menos un píxel con dato.")
        if weight == 0 and not all(present):
            raise ValueError("Con datos perdidos λ debe ser positivo.")
    near = []
    for y in range(height):
        for x in range(width):
            found = []
            for j, i in ((y - 1, x), (y, x - 1), (y, x + 1), (y + 1, x)):
                if periodic:
                    j, i = j % height, i % width
                elif not (0 <= j < height and 0 <= i < width):
                    continue
                # Con un solo píxel en el eje la diferencia consigo mismo es cero.
                if (j, i) != (y, x):
                    found.append(j * width + i)
            near.append(tuple(found))
    values = (v for row in plane.tolist() for v in row)
    data = tuple(float(m * v) for m, v in zip(present, values, strict=True))
    return System(data, present, tuple(near), weight, (height, width))


def product(system: System, values) -> list[float]:
    """Aplica A = M + λL sin construir la matriz."""
    weight, output = system.weight, []
    for f, m, near in zip(values, system.present, system.near, strict=True):
        around = 0.0
        for j in near:
            around += values[j]
        output.append(m * f + weight * (len(near) * f - around))
    return output


def _dot(first, second):
    total = 0.0
    for a, b in zip(first, second, strict=True):
        total += a * b
    return total


def residual(system: System, values, apply=product) -> list[float]:
    """Diferencia Mg − Af de cada ecuación."""
    return [g - a for g, a in zip(system.data, apply(system, values), strict=True)]


def _prepare(system, start, tolerance, limit):
    if not 0 < tolerance < 1:
        raise ValueError("La tolerancia debe estar entre 0 y 1.")
    if type(limit) is not int or not 1 <= limit <= MAX_ITERATIONS:
        raise ValueError(f"El máximo de iteraciones debe estar entre 1 y {MAX_ITERATIONS}.")
    values = [finite_real(v) for v in start]
    if len(values) != len(system.data):
        raise ValueError("El inicio debe tener un valor por píxel.")
    # Con g = 0 la escala es arbitraria y la solución es cero.
    return values, sqrt(_dot(system.data, system.data)) or 1.0


def gauss_seidel(system: System, start, tolerance: float, limit: int, *,
                 cancelled: Callable[[], bool] | None = None) -> Run:
    """Despeja cada píxel por filas y usa de inmediato los valores ya actualizados."""
    values, scale = _prepare(system, start, tolerance, limit)
    data, near, weight = system.data, system.near, system.weight
    pivots = [m + weight * len(n) for m, n in zip(system.present, near, strict=True)]
    error = residual(system, values)
    history = [sqrt(_dot(error, error)) / scale]
    while history[-1] > tolerance and len(history) <= limit:
        _check(cancelled)
        for i, neighbours in enumerate(near):
            around = 0.0
            for j in neighbours:
                around += values[j]
            values[i] = (data[i] + weight * around) / pivots[i]
        error = residual(system, values)
        history.append(sqrt(_dot(error, error)) / scale)
    return Run(tuple(values), tuple(history), history[-1] <= tolerance)


def conjugate_gradient(system: System, start, tolerance: float, limit: int, *, apply=product,
                       cancelled: Callable[[], bool] | None = None) -> Run:
    """Minimiza la energía por direcciones conjugadas respecto a A.

    apply(system, values) calcula Af. Puede sustituirse por otra matriz simétrica
    y definida positiva.
    """
    values, scale = _prepare(system, start, tolerance, limit)
    error = residual(system, values, apply)
    direction = list(error)
    square = _dot(error, error)
    history = [sqrt(square) / scale]
    while history[-1] > tolerance and len(history) <= limit:
        _check(cancelled)
        image = apply(system, direction)
        step = square / _dot(direction, image)
        values = [f + step * d for f, d in zip(values, direction, strict=True)]
        error = [r - step * a for r, a in zip(error, image, strict=True)]
        previous, square = square, _dot(error, error)
        ratio = square / previous
        direction = [r + ratio * d for r, d in zip(error, direction, strict=True)]
        history.append(sqrt(square) / scale)
    return Run(tuple(values), tuple(history), history[-1] <= tolerance)


def fourier_solution(plane: np.ndarray, weight: float, periodic: bool, *,
                     cancelled: Callable[[], bool] | None = None) -> tuple[float, ...]:
    """Solución directa sin datos perdidos. Requiere lados potencia de dos.

    Con borde libre se refleja la imagen hasta doblar sus lados. En la unión
    los dos vecinos son iguales, su diferencia es cero y el anillo cumple la
    misma ecuación que el borde libre.
    """
    height, width = plane.shape
    if not periodic:
        mirrored = np.empty((2 * height, 2 * width), dtype=np.uint8)
        for y in range(2 * height):
            _check(cancelled)
            source = plane[min(y, 2 * height - 1 - y)]
            mirrored[y, :width] = source
            mirrored[y, width:] = source[::-1]
        plane = mirrored
    values = solve(plane, weight, "fft", cancelled=cancelled).values
    return tuple(v for row in values[:height, :width].tolist() for v in row)


def energy(system: System, values) -> Energy:
    """D + λS. Cada conexión entre vecinos se cuenta una vez."""
    fidelity = roughness = 0.0
    for f, g, m, near in zip(values, system.data, system.present, system.near, strict=True):
        fidelity += m * (f - g) ** 2
        for j in near:
            roughness += (f - values[j]) ** 2
    roughness /= 2
    total = fidelity + system.weight * roughness
    if not isfinite(total):
        raise ValueError("La energía excede la precisión disponible.")
    return Energy(fidelity, roughness, total)
