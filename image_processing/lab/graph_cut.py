"""Práctica 18B. Corte mínimo sobre las clases del histograma, comparado con ICM."""

from typing import NamedTuple

import numpy as np

from image_processing.lab.histogram_classes import Estimate, Field, measure, pair_classes, relabel
from image_processing.operations.histogram_classes import (
    Class, best_mixture, log_densities, mixture_table,
)
from image_processing.operations.label_energy import (
    Energy, alpha_expansion, build_model, cheapest, energy, icm,
)


METHODS = ("cut", "icm", "alone")


class Result(NamedTuple):
    """steps cuenta los cambios aceptados después del inicio."""

    estimate: Estimate
    labels: tuple[int, ...]
    energy: Energy
    steps: int
    changed_view: np.ndarray


class Detection(NamedTuple):
    """costs contiene −ln(π N) por nivel y clase. known es la energía de la respuesta conocida."""

    estimates: dict[str, Result]
    classes: tuple[Class, ...]
    costs: tuple[tuple[float, ...], ...]
    known: Energy | None


def _known_energy(field: Field, model, labels, size):
    """Energía de la escena correcta si cada clase conocida tiene una estimada."""
    if field.truth is None:
        return None
    truth = [kind for row in field.truth.tolist() for kind in row]
    joint = [[0] * size for _ in field.real]
    for kind, label in zip(truth, labels, strict=True):
        joint[kind][label] += 1
    partners, _ = pair_classes(joint)
    return None if None in partners else energy(model, [partners[kind] for kind in truth])


def detect(field, size, source, weight, contrast, connectivity, *, cancelled=None) -> Detection:
    """source elige las clases de la mezcla de 18A o los parámetros con los que se creó la escena."""
    if source == "real" and field.real is not None:
        classes = field.real
    elif source == "mixture":
        fit = best_mixture(field.counts, size, cancelled=cancelled)
        classes, _ = relabel(fit.classes, mixture_table(fit.classes)[0])
    else:
        raise ValueError("Origen de las clases desconocido.")
    # Una clase sin peso no puede elegirse y su costo infinito no sirve en el grafo.
    classes = tuple(c for c in classes if c.weight > 1e-12)
    costs = tuple(tuple(-v for v in log_densities(classes, level)) for level in range(256))
    height, width = field.plane.shape
    values = [v for row in field.plane.tolist() for v in row]
    model = build_model(values, width, [costs[v] for v in values], weight, contrast, connectivity)
    alone = cheapest(model)
    local = icm(model, alone, cancelled=cancelled)
    if len(classes) > 1:
        cut = alpha_expansion(model, alone, cancelled=cancelled)
        found = {"cut": (cut.labels, len(cut.history) - 1)}
    else:
        found = {"cut": (alone, 0)}
    found |= {"icm": (local.labels, len(local.history) - 1), "alone": (alone, 0)}
    estimates = {}
    for name in METHODS:
        labels, steps = found[name]
        changed = bytes(255 if a != b else 0 for a, b in zip(labels, alone, strict=True))
        estimates[name] = Result(
            measure(field, classes, labels, cancelled=cancelled), labels, energy(model, labels), steps,
            np.frombuffer(changed, dtype=np.uint8).reshape(height, width).copy())
    return Detection(estimates, classes, costs,
                     _known_energy(field, model, found["cut"][0], len(classes)))
