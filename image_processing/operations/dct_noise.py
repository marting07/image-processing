"""Filtrado de la sinusoidal con ruido del apartado 6.2.3."""

from math import cos, log, sin, sqrt, tau
from random import Random
from typing import NamedTuple

from .dct import dct


class Denoising(NamedTuple):
    clean: tuple[float, ...]
    noisy: tuple[float, ...]
    spectrum: tuple[float, ...]
    masked: tuple[float, ...]
    restored: tuple[float, ...]
    before: float
    after: float


def _rmse(reference, samples):
    total = 0.0
    for value, sample in zip(reference, samples, strict=True):
        total += (value - sample) ** 2
    return sqrt(total / len(reference))


def denoise(keep: int = 16, seed: int = 623) -> Denoising:
    """Retiene k < keep y compara ambas señales con la sinusoidal limpia."""
    if type(keep) is not int or type(seed) is not int:
        raise TypeError("La cantidad de coeficientes y la semilla deben ser enteras.")
    if not 0 <= keep <= 64:
        raise ValueError("Se pueden conservar entre 0 y 64 coeficientes.")

    rng = Random(seed)
    clean = tuple(sin(0.5 * n) for n in range(64))
    samples = []
    for value in clean:
        # Box–Muller con radio finito incluso cuando random() devuelve cero.
        radius = sqrt(-2 * log(1 - rng.random()))
        samples.append(value + 0.3 * radius * cos(tau * rng.random()))
    noisy = tuple(samples)
    spectrum = dct(noisy)
    masked = spectrum[:keep] + (0.0,) * (64 - keep)
    restored = dct(masked, inverse=True)
    return Denoising(
        clean, noisy, spectrum, masked, restored,
        _rmse(clean, noisy), _rmse(clean, restored),
    )
