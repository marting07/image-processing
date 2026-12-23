"""Señales de control para los apartados 7.4, 7.7 y 7.8."""

from dataclasses import dataclass
from math import cos, log, sin, sqrt, tau
from random import Random

from image_processing.operations.bands import split_bands, tone_bin
from .signal_study import Graph


@dataclass(frozen=True)
class Example:
    label: str
    rate: int
    frequency: float
    clean: tuple[float, ...]
    samples: tuple[float, ...]

    @property
    def target(self):
        return tone_bin(len(self.clean), self.frequency, self.rate)


def example(case: str, rate: int = 800) -> Example:
    if case == "mix":
        def tone(k, n):
            return sin(tau * k * n / 64)

        clean = tuple(tone(12, n) for n in range(64))
        samples = tuple(tone(4, n) + x + tone(24, n) for n, x in enumerate(clean))
        return Example("Tonos de 4, 12 y 24 Hz", 64, 12, clean, samples)
    if case == "gaussian":
        frequency, rate, size, seed = 10 / tau, 20, 64, 741
        label = "sen(10t) + ruido · Ts = 0.05 s"
    elif case == "tuning" and rate in (800, 1600):
        frequency, size, seed = 100, 128, 771
        label = "sen(200πt) + ruido"
    else:
        raise ValueError("Ejemplo o muestreo desconocido.")
    clean = tuple(sin(tau * frequency * n / rate) for n in range(size))
    rng = Random(seed)
    # Box–Muller. La varianza de la distribución es 0.3.
    samples = tuple(x + sqrt(-0.6 * log(1 - rng.random())) * cos(tau * rng.random())
                    for x in clean)
    return Example(label, rate, frequency, clean, samples)


def study(source: Example, center: float, sigma: float):
    n = len(source.samples)
    bands = split_bands(source.samples, center, sigma)
    axis = tuple(range(n))
    signal = Graph(axis, ("Entrada", "Paso", "Rechazo"),
                   (source.samples, bands.passed, bands.rejected))
    bins = tuple(range(-n // 2, n // 2))
    gain = tuple(bands.gain[k] for k in bins)
    magnitude = tuple(abs(bands.spectrum[k]) / n for k in bins)
    response = Graph(bins, ("|X| / N", "H", "1 − H"),
                     (magnitude, gain, tuple(1 - h for h in gain)), "k")

    def rmse(values):
        return sqrt(sum((x - y) ** 2 for x, y in zip(source.clean, values, strict=True)) / n)

    error = max(abs(x - p - r) for x, p, r in zip(*signal.series, strict=True))
    return signal, response, rmse(source.samples), rmse(bands.passed), error
