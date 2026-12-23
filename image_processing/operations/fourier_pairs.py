"""Pares analíticos de Calderón, §5.4. La directa no divide por N."""

from cmath import exp
from math import cos, sin, tau

_N = 128
_W = tau / _N

PAIRS = {
    "exponential": "Exponencial compleja · 5 ciclos",
    "sine": "Seno · 5 ciclos",
    "cosine": "Coseno · 5 ciclos",
    "impulse": "Impulso en n = 3",
    "constant": "Constante 2",
    "step": "Escalón desde n = 32",
    "box": "Caja centrada · −10 a 10",
    "box_zeros": "Caja · 0 a 15",
    "example1": "Ejemplo 1 · coseno y seno",
    "example2": "Ejemplo 2 · dos impulsos",
    "example3": "Ejemplo 3 · señal compleja",
    "leakage": "Fuga espectral · 5,5 ciclos",
}


def _rectangle(k: float, start: int, length: int) -> complex:
    """Suma geométrica en una frecuencia entera o fraccionaria."""
    if k == 0:
        return complex(length)
    angle = -1j * _W * k
    return exp(angle * start) * (1 - exp(angle * length)) / (1 - exp(angle))


def _delta(index: int) -> int:
    return int(index % _N == 0)


def _sample(key: str, n: int) -> complex:
    angle = _W * n
    match key:
        case "exponential":
            return exp(5j * angle)
        case "sine":
            return sin(5 * angle)
        case "cosine":
            return cos(5 * angle)
        case "impulse":
            return _delta(n - 3)
        case "constant":
            return 2
        case "step":
            return int(n >= 32)
        case "box":
            return int(min(n, _N - n) <= 10)
        case "box_zeros":
            return int(n < 16)
        case "example1":
            return cos(angle) + sin(5 * angle)
        case "example2":
            return _delta(n) + _delta(n - 3)
        case "example3":
            return 1 + _delta(n + 5) + cos(3 * angle) + exp(-1j * angle)
        case "leakage":
            return exp(5.5j * angle)
        case _:
            raise ValueError("Par de Fourier desconocido.")


def _prediction(key: str, k: int) -> complex:
    match key:
        case "exponential":
            return _N * _delta(k - 5)
        case "sine":
            return _N / (2j) * (_delta(k - 5) - _delta(k + 5))
        case "cosine":
            return _N / 2 * (_delta(k - 5) + _delta(k + 5))
        case "impulse":
            return exp(-3j * _W * k)
        case "constant":
            return 2 * _N * _delta(k)
        case "step":
            return _rectangle(k, 32, _N - 32)
        case "box":
            return _rectangle(k, -10, 21)
        case "box_zeros":
            return _rectangle(k, 0, 16)
        case "example1":
            return _N / 2 * (_delta(k - 1) + _delta(k + 1)) + _prediction("sine", k)
        case "example2":
            return 1 + _prediction("impulse", k)
        case "example3":
            return (
                _N * _delta(k)
                + exp(5j * _W * k)
                + _N / 2 * (_delta(k - 3) + _delta(k + 3))
                + _N * _delta(k + 1)
            )
        case "leakage":
            return _rectangle(k - 5.5, 0, _N)
        case _:
            raise ValueError("Par de Fourier desconocido.")


def analytic_pair(key: str) -> tuple[tuple[complex, ...], tuple[complex, ...]]:
    """Devuelve x[n] y su predicción X[k] en orden natural, sin ejecutar la DFT."""
    samples = tuple(complex(_sample(key, n)) for n in range(_N))
    prediction = tuple(complex(_prediction(key, k)) for k in range(_N))
    return samples, prediction
