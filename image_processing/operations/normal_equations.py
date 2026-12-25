"""Ecuaciones normales de un registro paramétrico."""

from collections.abc import Sequence
from math import isfinite, sqrt

from image_processing.operations.matrix import finite_real

_TOL = 1e-12
_RANK_ERROR = "Rango insuficiente. Prueba una pareja con más textura en ambas direcciones."


def _cholesky(matrix: list[list[float]], damping: float) -> list[list[float]]:
    """Factoriza la matriz normalizada más λI como L Lᵀ."""
    size = len(matrix)
    lower = [[0.0] * size for _ in range(size)]
    for i in range(size):
        for j in range(i + 1):
            value = matrix[i][j]
            for k in range(j):
                value -= lower[i][k] * lower[j][k]
            if i == j:
                value += damping
                if not isfinite(value) or value <= _TOL:
                    raise ValueError(_RANK_ERROR)
                lower[i][j] = sqrt(value)
            else:
                lower[i][j] = value / lower[j][j]
    return lower


def solve(
    hessian: Sequence[Sequence[float]],
    gradient: Sequence[float],
    damping: float = 0.0,
) -> tuple[float, ...]:
    """Resuelve (H + λ diag(H)) δ = −g sin modificar las entradas."""
    size = len(gradient)
    if not size:
        raise ValueError("Se requiere al menos un parámetro.")
    if len(hessian) != size or any(len(row) != size for row in hessian):
        raise ValueError(f"Se requiere una matriz de {size} × {size}.")
    damping = finite_real(damping)
    if damping < 0:
        raise ValueError("La amortiguación debe ser no negativa.")

    # D = diag(√Hᵢᵢ) hace que D⁻¹ H D⁻¹ tenga diagonal unitaria.
    matrix = [list(map(finite_real, row)) for row in hessian]
    if any(matrix[i][i] <= 0 for i in range(size)):
        raise ValueError(_RANK_ERROR)
    scale = [sqrt(matrix[i][i]) for i in range(size)]
    for i in range(size):
        for j in range(size):
            matrix[i][j] = finite_real(matrix[i][j] / scale[i] / scale[j])
            if j < i and abs(matrix[i][j] - matrix[j][i]) > _TOL:
                raise ValueError("La matriz debe ser simétrica.")

    # La amortiguación podría ocultar un sistema de rango insuficiente.
    lower = _cholesky(matrix, 0.0)
    if damping:
        lower = _cholesky(matrix, damping)

    # Sustitución hacia delante y hacia atrás para obtener D δ.
    x = [-finite_real(gradient[i]) / scale[i] for i in range(size)]
    for i in range(size):
        for j in range(i):
            x[i] -= lower[i][j] * x[j]
        x[i] /= lower[i][i]
    for i in reversed(range(size)):
        for j in range(i + 1, size):
            x[i] -= lower[j][i] * x[j]
        x[i] /= lower[i][i]
    return tuple(finite_real(x[i] / scale[i]) for i in range(size))
