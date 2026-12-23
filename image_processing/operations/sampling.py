"""Muestreo de tonos y diezmado de un periodo real sin cuantización."""

from collections.abc import Iterable
from typing import NamedTuple

from .fourier import transform1d
from .sample_values import finite_real
from .signals import sample, sinusoid


class Decimation(NamedTuple):
    original: tuple[complex, ...]
    raw: tuple[float, ...]
    filtered: tuple[float, ...]
    raw_spectrum: tuple[complex, ...]
    filtered_spectrum: tuple[complex, ...]


def tone(frequency: float, rate: float, phase: float, count: int) -> tuple[float, ...]:
    """Coseno unitario desde t = 0. Frecuencia en Hz, tasa en muestras/s y fase en rad."""
    if type(count) is not int:
        raise TypeError("El número de muestras debe ser entero.")
    frequency, rate, phase = finite_real(frequency), finite_real(rate), finite_real(phase)
    if count < 1 or rate <= 0:
        raise ValueError("La cantidad de muestras y la tasa deben ser positivas.")
    return sample(lambda t: sinusoid(t, 1, frequency, phase), range(count), 1 / rate)


def _check_grid(size: int, period: int, offset: int) -> None:
    if any(type(value) is not int for value in (size, period, offset)):
        raise TypeError("Longitud, periodo y desplazamiento deben ser enteros.")
    if size < 1 or period < 1 or size % period:
        raise ValueError("El periodo debe dividir la longitud y ambos deben ser positivos.")
    if not 0 <= offset < period:
        raise ValueError("El desplazamiento debe estar entre cero y el periodo menos uno.")


def pulse_train(size: int, period: int, offset: int = 0) -> tuple[int, ...]:
    """Tren de impulsos de Kronecker en offset + m · period."""
    _check_grid(size, period, offset)
    return tuple(int(n % period == offset) for n in range(size))


def decimate(samples: Iterable[float], factor: int, offset: int = 0) -> Decimation:
    """Conserva cada M-ésima muestra desde offset, con y sin paso bajo previo.

    El filtro periódico anula |f| ≥ 1/(2M) ciclos por muestra de entrada.
    Las tres DFT se entregan sin normalizar y con continua en el índice cero.
    """
    values = tuple(finite_real(value) for value in samples)
    size = len(values)
    _check_grid(size, factor, offset)
    original = transform1d(values)
    # Distancia a la continua en índices circulares. Comparación entera estricta.
    passed = tuple(
        value if 2 * factor * min(k, size - k) < size else 0j
        for k, value in enumerate(original)
    )
    smooth = transform1d(passed, inverse=True)
    raw = values[offset::factor]
    filtered = tuple(z.real for z in smooth[offset::factor])
    return Decimation(original, raw, filtered, transform1d(raw), transform1d(filtered))
