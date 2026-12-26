"""Varias clases de intensidad desde un histograma, por valles, Otsu y mezcla de gaussianas."""

from collections.abc import Callable, Sequence
from concurrent.futures import CancelledError
from math import exp, inf, log, pi, sqrt
from typing import NamedTuple


MAX_CLASSES = 6
# Varianza de redondear a enteros. Evita una clase de ancho nulo.
FLOOR = 1 / 12


class Class(NamedTuple):
    """Peso, media y desviación de una clase, en niveles."""

    weight: float
    mean: float
    deviation: float


class Partition(NamedTuple):
    """La clase k contiene thresholds[k − 1] ≤ v < thresholds[k]."""

    thresholds: tuple[int, ...]
    classes: tuple[Class, ...]
    separability: float


class Valleys(NamedTuple):
    """modes contiene los máximos del histograma suavizado passes veces."""

    thresholds: tuple[int, ...]
    classes: tuple[Class, ...]
    modes: tuple[int, ...]
    passes: int
    smoothed: tuple[float, ...]


class Mixture(NamedTuple):
    """history guarda la log-verosimilitud del inicio y de cada iteración."""

    classes: tuple[Class, ...]
    history: tuple[float, ...]
    converged: bool


def _validate(counts, size):
    if len(counts) != 256:
        raise ValueError("Se necesitan 256 conteos.")
    if any(type(count) is not int for count in counts):
        raise TypeError("Los conteos deben ser enteros.")
    if any(count < 0 for count in counts):
        raise ValueError("Los conteos no pueden ser negativos.")
    if type(size) is not int or not 1 <= size <= MAX_CLASSES:
        raise ValueError(f"Elija de 1 a {MAX_CLASSES} clases.")
    levels = [v for v, count in enumerate(counts) if count]
    if len(levels) < size:
        raise ValueError(f"La entrada tiene {len(levels)} niveles distintos y se pidieron "
                         f"{size} clases.")
    return levels


def _spread(moments, start, end):
    """Suma de cuadrados respecto a la media entre dos posiciones acumuladas."""
    n, s, q = (b - a for a, b in zip(moments[start], moments[end]))
    return q - s * s / n


def partition(counts: Sequence[int], size: int) -> Partition:
    """Umbrales que minimizan la varianza dentro de las clases, por programación dinámica.

    best[j] es el menor costo de repartir los primeros j niveles ocupados en k clases.
    """
    levels = _validate(counts, size)
    moments = [(0, 0, 0)]
    for v in levels:
        n, s, q = moments[-1]
        moments.append((n + counts[v], s + v * counts[v], q + v * v * counts[v]))
    total = len(levels)
    best = [inf] + [_spread(moments, 0, j) for j in range(1, total + 1)]
    choices = []
    for k in range(2, size + 1):
        following, origin = [inf] * (total + 1), [0] * (total + 1)
        for j in range(k, total + 1):
            for i in range(k - 1, j):
                cost = best[i] + _spread(moments, i, j)
                if cost < following[j]:
                    following[j], origin[j] = cost, i
        best = following
        choices.append(origin)
    cuts = [total]
    for origin in reversed(choices):
        cuts.append(origin[cuts[-1]])
    cuts = [0, *reversed(cuts)]
    # Entre dos niveles ocupados se toma el centro, como en el Otsu de dos clases.
    thresholds = tuple((levels[i - 1] + levels[i] + 2) // 2 for i in cuts[1:-1])
    whole = _spread(moments, 0, total)
    classes = []
    for start, end in zip(cuts, cuts[1:]):
        n, s, _ = (b - a for a, b in zip(moments[start], moments[end]))
        # El redondeo puede dejar la suma apenas por debajo de cero.
        spread = max(0.0, _spread(moments, start, end))
        classes.append(Class(n / moments[-1][0], s / n, sqrt(spread / n)))
    return Partition(thresholds, tuple(classes), 1 - best[total] / whole if whole else 0.0)


def _peaks(values):
    """Centro de cada meseta más alta que sus dos lados."""
    output, start = [], 0
    for i in range(1, len(values) + 1):
        if i < len(values) and values[i] == values[start]:
            continue
        rises = start == 0 or values[start - 1] < values[start]
        falls = i == len(values) or values[i] < values[start]
        if rises and falls and values[start] > 0:
            output.append((start + i - 1) // 2)
        start = i
    return tuple(output)


def valleys(counts: Sequence[int], size: int, *, limit: int = 4000,
            cancelled: Callable[[], bool] | None = None) -> Valleys:
    """Suaviza con [1, 2, 1] / 4 hasta dejar size modos o menos y corta en los mínimos."""
    _validate(counts, size)
    values, passes = [float(c) for c in counts], 0
    modes = _peaks(values)
    while len(modes) > size and passes < limit:
        if cancelled is not None and cancelled():
            raise CancelledError
        padded = [values[0], *values, values[-1]]
        values = [(a + 2 * b + c) / 4 for a, b, c in zip(padded, values, padded[2:])]
        passes += 1
        modes = _peaks(values)
    thresholds = []
    for left, right in zip(modes, modes[1:]):
        lowest = min(values[left:right + 1])
        ties = [v for v in range(left, right + 1) if values[v] == lowest]
        # El nivel del mínimo pasa a la clase alta. En un empate se toma el centro.
        thresholds.append((ties[0] + ties[-1] + 1) // 2)
    classes, total = [], sum(counts)
    for start, end in zip((0, *thresholds), (*thresholds, 256)):
        n = sum(counts[start:end])
        if not n:
            # Un valle ancho puede dejar un tramo vacío tras muchas pasadas.
            classes.append(Class(0.0, (start + end - 1) / 2, sqrt(FLOOR)))
            continue
        mean = sum(v * counts[v] for v in range(start, end)) / n
        spread = sum(counts[v] * (v - mean) ** 2 for v in range(start, end))
        classes.append(Class(n / total, mean, sqrt(spread / n)))
    return Valleys(tuple(thresholds), tuple(classes), modes, passes, tuple(values))


def _log_densities(classes, level):
    """ln(π N(v; μ, σ)) por clase. Una clase sin peso devuelve −∞."""
    return [log(c.weight) - log(c.deviation) - log(2 * pi) / 2
            - ((level - c.mean) / c.deviation) ** 2 / 2 if c.weight > 0 else -inf for c in classes]


def posteriors(classes: Sequence[Class], level: float) -> tuple[tuple[float, ...], float]:
    """Probabilidad de cada clase dado el nivel y logaritmo de la densidad de la mezcla."""
    values = _log_densities(classes, level)
    # Restar el mayor evita que todas las exponenciales sean cero.
    top = max(values)
    scaled = [exp(v - top) for v in values]
    total = sum(scaled)
    return tuple(v / total for v in scaled), top + log(total)


def step(counts: Sequence[int], classes: Sequence[Class]) -> tuple[tuple[Class, ...], float]:
    """Una iteración EM. Devuelve las clases nuevas y la log-verosimilitud de las recibidas."""
    size = len(classes)
    shares, sums = [0.0] * size, [0.0] * size
    likelihood, table = 0.0, []
    for v, count in enumerate(counts):
        if not count:
            continue
        chance, logarithm = posteriors(classes, v)
        likelihood += count * logarithm
        table.append((v, [count * p for p in chance]))
        for k, part in enumerate(table[-1][1]):
            shares[k] += part
            sums[k] += part * v
    total = sum(shares)
    output = []
    for k, old in enumerate(classes):
        if shares[k] <= 1e-9:
            output.append(old._replace(weight=0.0))
            continue
        mean = sums[k] / shares[k]
        variance = sum(parts[k] * (v - mean) ** 2 for v, parts in table) / shares[k]
        output.append(Class(shares[k] / total, mean, sqrt(max(FLOOR, variance))))
    return tuple(output), likelihood


def mixture(counts: Sequence[int], start: Sequence[Class], *, limit: int = 300,
            tolerance: float = 1e-7, cancelled: Callable[[], bool] | None = None) -> Mixture:
    """Ajusta la mezcla por EM. Se detiene si la mejora por píxel es menor que tolerance."""
    _validate(counts, len(start))
    if type(limit) is not int or limit < 1:
        raise ValueError("El máximo de iteraciones debe ser positivo.")
    size = sum(counts)
    classes = tuple(c._replace(deviation=max(sqrt(FLOOR), c.deviation)) for c in start)
    history = []
    for _ in range(limit + 1):
        if cancelled is not None and cancelled():
            raise CancelledError
        following, likelihood = step(counts, classes)
        history.append(likelihood)
        if len(history) > 1 and history[-1] - history[-2] <= tolerance * size:
            return Mixture(classes, tuple(history), True)
        if len(history) <= limit:
            classes = following
    return Mixture(classes, tuple(history), False)


def best_mixture(counts: Sequence[int], size: int, *, limit: int = 300,
                 cancelled: Callable[[], bool] | None = None) -> Mixture:
    """EM solo mejora su inicio. Se prueban tres y queda el resultado más verosímil.

    Los inicios son Otsu, los valles y clases iguales repartidas entre los niveles extremos.
    """
    starts = [partition(counts, size).classes]
    other = valleys(counts, size, cancelled=cancelled).classes
    if len(other) == size and all(c.weight for c in other):
        starts.append(other)
    levels = _validate(counts, size)
    width = (levels[-1] - levels[0]) / size
    starts.append(tuple(Class(1 / size, levels[0] + (k + 0.5) * width, max(1.0, width / 2))
                        for k in range(size)))
    fits = [mixture(counts, start, limit=limit, cancelled=cancelled) for start in starts]
    return max(fits, key=lambda fit: fit.history[-1])


def bic(likelihood: float, size: int, samples: int) -> float:
    """Criterio de Bayes. Una mezcla de K clases tiene 3K − 1 parámetros libres."""
    return (3 * size - 1) * log(samples) - 2 * likelihood


def threshold_table(thresholds: Sequence[int]) -> tuple[int, ...]:
    """Clase de cada nivel de 0 a 255 según los umbrales."""
    return tuple(sum(v >= t for t in thresholds) for v in range(256))


def mixture_table(classes: Sequence[Class]) -> tuple[tuple[int, ...], tuple[float, ...]]:
    """Clase más probable de cada nivel y probabilidad de equivocarse al elegirla."""
    chosen, doubt = [], []
    for v in range(256):
        chance, _ = posteriors(classes, v)
        best = max(range(len(chance)), key=chance.__getitem__)
        chosen.append(best)
        doubt.append(1 - chance[best])
    return tuple(chosen), tuple(doubt)
