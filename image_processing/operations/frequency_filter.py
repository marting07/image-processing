"""Ganancias reales y filtrado de coeficientes en el orden natural de Fourier."""

from cmath import isfinite
from collections.abc import Callable
from concurrent.futures import CancelledError
from math import cos, exp, hypot, tau

import numpy as np

from image_processing.operations.neighborhood import WINDOW_SIZES, weights
from image_processing.operations.spectrum import signed_frequency


def _check(cancelled):
    if cancelled is not None and cancelled():
        raise CancelledError


def _axis(length, kernel, cancelled):
    """Frecuencias en ciclos/píxel o ganancias del núcleo centrado en ese eje."""
    values = []
    mass = 0
    for weight in kernel:
        mass += weight
    center = len(kernel) // 2
    for index in range(length):
        if index % 512 == 0:
            _check(cancelled)
        frequency = signed_frequency(index, length) / length
        if kernel:
            # Las muestras a ±k cancelan el seno y duplican el coseno.
            total = kernel[center]
            for k in range(1, center + 1):
                total += 2 * kernel[center + k] * cos(tau * frequency * k)
            values.append(total / mass)
        else:
            values.append(frequency)
    return values


def frequency_response(
    shape: tuple[int, int],
    kind: str,
    high: bool,
    *,
    cutoff: float = 0.10,
    order: int = 2,
    size: int = 5,
    cancelled: Callable[[], bool] | None = None,
) -> np.ndarray:
    """Respuesta float64 con continua en [0, 0] y paso alto igual a 1 − paso bajo.

    El corte radial se expresa en ciclos/píxel. Media y binomial emplean
    el tamaño de ventana y representan convolución circular sin redondear.
    """
    if not isinstance(shape, tuple) or any(type(d) is not int for d in shape):
        raise TypeError("La forma debe ser una tupla de enteros.")
    if len(shape) != 2 or min(shape) < 1:
        raise ValueError("Se requieren alto y ancho positivos.")
    if not isinstance(kind, str) or type(high) is not bool:
        raise TypeError("Se requieren un nombre de filtro y un selector booleano.")
    if kind not in ("ideal", "gaussian", "butterworth", "mean", "binomial"):
        raise ValueError("Filtro de frecuencia desconocido.")
    if type(cutoff) not in (int, float):
        raise TypeError("El corte debe ser un número real.")
    if not 0.001 <= cutoff <= 0.71:
        raise ValueError("El corte debe estar entre 0.001 y 0.71 ciclos/píxel.")
    if type(order) is not int or type(size) is not int:
        raise TypeError("El orden y el tamaño deben ser enteros.")
    if order not in range(1, 9) or size not in WINDOW_SIZES:
        raise ValueError("El orden debe ser de 1 a 8 y el tamaño impar de 1 a 15.")

    kernel = weights(kind, size) if kind in ("mean", "binomial") else ()
    rows = _axis(shape[0], kernel, cancelled)
    columns = _axis(shape[1], kernel, cancelled)
    response = np.empty(shape, dtype=np.float64)
    for y, v in enumerate(rows):
        for x, u in enumerate(columns):
            if x % 512 == 0:
                _check(cancelled)
            if kernel:
                low = u * v
            else:
                radius = hypot(u, v)
                if kind == "ideal":
                    low = 1.0 if radius <= cutoff else 0.0
                elif kind == "gaussian":
                    low = exp(-0.5 * (radius / cutoff) ** 2)
                else:
                    low = 1 / (1 + (radius / cutoff) ** (2 * order))
            response[y, x] = 1 - low if high else low
    return response


def apply_response(
    coefficients: np.ndarray,
    response: np.ndarray,
    *,
    cancelled: Callable[[], bool] | None = None,
) -> np.ndarray:
    """Multiplica cada coeficiente complejo por su ganancia real con signo."""
    if not isinstance(coefficients, np.ndarray) or coefficients.dtype != np.complex128:
        raise TypeError("Se requieren coeficientes complex128.")
    if not isinstance(response, np.ndarray) or response.dtype != np.float64:
        raise TypeError("Se requiere una respuesta float64.")
    if coefficients.ndim != 2 or not coefficients.size or response.shape != coefficients.shape:
        raise ValueError("Se requieren dos planos no vacíos de la misma forma.")
    _check(cancelled)
    output = np.empty(coefficients.shape, dtype=np.complex128)
    height, width = coefficients.shape
    for y in range(height):
        for x in range(width):
            if x % 512 == 0:
                _check(cancelled)
            value = complex(coefficients[y, x]) * float(response[y, x])
            if not isfinite(value):
                raise ValueError("El coeficiente filtrado debe ser finito.")
            output[y, x] = value
    return output
