"""Restauración regularizada en el orden natural de la DFT bidimensional."""

from cmath import isfinite
from math import cos, tau
from typing import NamedTuple

import numpy as np

from .fourier import _check
from .matrix import finite_real

# Umbral absoluto para el denominador con respuestas de filtros normalizados.
_MIN_DENOMINATOR = 1e-12


class Restoration(NamedTuple):
    spectrum: np.ndarray
    gain: np.ndarray
    blocked: int


def _power(z: complex) -> float:
    return z.real * z.real + z.imag * z.imag


def restore_spectrum(
    observed: np.ndarray,
    transfer: np.ndarray,
    strength: float,
    *,
    penalty: np.ndarray | None = None,
    cancelled=None,
) -> Restoration:
    """Calcula X y G para X = G Y. Sin L, strength es γ. Con L, es β."""
    if not isinstance(observed, np.ndarray) or observed.dtype != np.complex128:
        raise TypeError("Se requiere un espectro observado complex128.")
    if observed.ndim != 2 or not observed.size:
        raise ValueError("El espectro debe ser un plano no vacío.")
    responses = (transfer,) if penalty is None else (transfer, penalty)
    for response in responses:
        if not isinstance(response, np.ndarray) or response.dtype not in (
            np.float64, np.complex128
        ):
            raise TypeError("Cada respuesta debe ser float64 o complex128.")
        if response.shape != observed.shape:
            raise ValueError("Las respuestas deben tener la forma del espectro.")
    strength = finite_real(strength)
    if strength < 0:
        raise ValueError("La regularización debe ser no negativa.")

    _check(cancelled)
    spectrum = np.empty(observed.shape, dtype=np.complex128)
    gain = np.empty(observed.shape, dtype=np.complex128)
    blocked = 0
    height, width = observed.shape
    for v in range(height):
        for u in range(width):
            if u % 512 == 0:
                _check(cancelled)
            y = complex(observed[v, u])
            h = complex(transfer[v, u])
            operator = 1 + 0j if penalty is None else complex(penalty[v, u])
            if not (isfinite(y) and isfinite(h) and isfinite(operator)):
                raise ValueError("El espectro y las respuestas deben ser finitos.")
            denominator = _power(h)
            if strength:
                denominator += strength * _power(operator)
            if not isfinite(denominator):
                raise ValueError("El denominador excede la precisión disponible.")
            if denominator <= _MIN_DENOMINATOR:
                blocked += 1
                g = 0j
            else:
                g = h.conjugate() / denominator
            estimate = g * y
            if not isfinite(estimate):
                raise ValueError("El coeficiente restaurado debe ser finito.")
            gain[v, u] = g
            spectrum[v, u] = estimate
    return Restoration(spectrum, gain, blocked)


def _axis(length, cancelled):
    values = []
    for k in range(length // 2 + 1):
        if k % 512 == 0:
            _check(cancelled)
        values.append(2 - 2 * cos(tau * k / length))
    return values


def laplacian_response(shape: tuple[int, int], *, cancelled=None) -> np.ndarray:
    """Respuesta del laplaciano positivo de cuatro vecinos con borde periódico."""
    if not isinstance(shape, tuple) or any(type(d) is not int for d in shape):
        raise TypeError("La forma debe ser una tupla de enteros.")
    if len(shape) != 2 or min(shape) < 1:
        raise ValueError("Se requieren alto y ancho positivos.")
    height, width = shape
    rows = _axis(height, cancelled)
    columns = _axis(width, cancelled)
    response = np.empty(shape, dtype=np.float64)
    for v in range(height):
        vertical = rows[min(v, height - v)]
        for u in range(width):
            if u % 512 == 0:
                _check(cancelled)
            response[v, u] = vertical + columns[min(u, width - u)]
    return response
