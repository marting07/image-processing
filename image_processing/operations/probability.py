"""Eventos, inferencia discreta y estimación de una media gaussiana (7.11.1–5)."""

from collections.abc import Iterable
from math import exp, log, pi, sqrt
from typing import NamedTuple

from image_processing.operations.sample_values import finite_real


class EventSummary(NamedTuple):
    a: float
    b: float
    joint: float
    a_given_b: float | None
    b_given_a: float | None
    independent: bool
    total: int


class GaussianEstimate(NamedTuple):
    ml: float
    map: float


def events(both: int, only_a: int, only_b: int, neither: int) -> EventSummary:
    """Usa las cuatro regiones disjuntas. None indica un condicionante nulo."""
    for count in (both, only_a, only_b, neither):
        if type(count) is not int:
            raise TypeError("Los conteos deben ser enteros.")
        if count < 0:
            raise ValueError("Los conteos deben ser no negativos.")
    total = both + only_a + only_b + neither
    if total == 0:
        raise ValueError("Se requiere al menos un resultado.")
    a, b = both + only_a, both + only_b
    return EventSummary(
        a / total,
        b / total,
        both / total,
        both / b if b else None,
        both / a if a else None,
        both * total == a * b,
        total,
    )


def _probability(value: float) -> float:
    value = finite_real(value, "La probabilidad")
    if not 0 <= value <= 1:
        raise ValueError("La probabilidad debe estar entre 0 y 1.")
    return value


def bayes(priors: Iterable[float], likelihoods: Iterable[float]) -> tuple[float, ...]:
    """Obtiene P(B_i | A) a partir de P(B_i) y P(A | B_i) en el mismo orden."""
    prior_sum = 0.0
    log_weights = []
    for prior, likelihood in zip(priors, likelihoods, strict=True):
        prior = _probability(prior)
        likelihood = _probability(likelihood)
        prior_sum += prior
        log_weights.append(log(prior) + log(likelihood) if prior and likelihood else -float("inf"))
    if abs(prior_sum - 1) > 1e-9:
        raise ValueError("Las probabilidades a priori deben sumar uno.")
    # Una evidencia diminuta puede redondearse a cero al multiplicar directamente.
    peak = max(log_weights)
    if peak == -float("inf"):
        raise ValueError("La evidencia tiene probabilidad cero.")
    weights = []
    normalizer = 0.0
    for value in log_weights:
        weight = exp(value - peak)
        weights.append(weight)
        normalizer += weight
    return tuple(weight / normalizer for weight in weights)


def log_likelihood(samples: Iterable[float], mean: float, variance: float) -> float:
    """Logaritmo natural de la densidad conjunta de observaciones normales iid."""
    mean = finite_real(mean, "La media")
    variance = finite_real(variance, "La varianza", positive=True)
    sigma = sqrt(variance)
    squared_error = 0.0
    count = 0
    for sample in samples:
        z = (finite_real(sample, "La muestra") - mean) / sigma
        squared_error += z * z
        count += 1
    if not count:
        raise ValueError("Se requiere al menos una muestra.")
    return -0.5 * (count * (log(2 * pi) + log(variance)) + squared_error)


def gaussian_estimate(
    samples: Iterable[float], variance: float, prior_mean: float, prior_variance: float
) -> GaussianEstimate:
    """Media común con varianza conocida y distribución previa normal."""
    variance = finite_real(variance, "La varianza", positive=True)
    prior_mean = finite_real(prior_mean, "La media previa")
    prior_variance = finite_real(prior_variance, "La varianza previa", positive=True)
    total = 0.0
    count = 0
    for sample in samples:
        total += finite_real(sample, "La muestra")
        count += 1
    if not count:
        raise ValueError("Se requiere al menos una muestra.")
    ml = total / count
    scale = max(variance, prior_variance)
    data_weight = count * (prior_variance / scale)
    prior_weight = variance / scale
    denominator = data_weight + prior_weight
    posterior = ml * (data_weight / denominator) + prior_mean * (prior_weight / denominator)
    return GaussianEstimate(ml, posterior)
