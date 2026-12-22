"""Filtrado de un plano y comparación antes de la cuantización de pantalla."""

from concurrent.futures import CancelledError
from dataclasses import dataclass
from math import log1p

import numpy as np

from image_processing.core.image import validate_image
from image_processing.operations.fourier import transform2d
from image_processing.operations.frequency_filter import apply_response, frequency_response
from image_processing.operations.geometry import round_sample
from image_processing.operations.spatial_filter import spatial_filter


FAMILIES = {
    "binomial": "Binomial", "mean": "Media", "ideal": "Ideal",
    "gaussian": "Gaussiano", "butterworth": "Butterworth",
}
SPATIAL = ("binomial", "mean")


@dataclass(frozen=True)
class Filter:
    kind: str
    high: bool
    size: int = 5
    cutoff: float = 0.10
    order: int = 2


@dataclass(frozen=True)
class FilterResult:
    response: np.ndarray
    filtered: np.ndarray
    inverse: np.ndarray
    spatial: np.ndarray | None
    output: np.ndarray
    spatial_view: np.ndarray | None
    mask: np.ndarray
    spectrum: np.ndarray
    difference: float | None
    imaginary: float


def _sample(value):
    return min(255, max(0, round_sample(value)))


def filter_plane(plane, coefficients, method, spec, *, cancelled=None):
    """Usa los coeficientes naturales de la entrada elegida en Fourier."""
    validate_image(plane)
    if not isinstance(coefficients, np.ndarray):
        raise TypeError("Se requiere una matriz de coeficientes.")
    if plane.ndim != 2 or plane.shape != coefficients.shape:
        raise ValueError("El plano y su transformada deben tener las mismas dimensiones.")
    response = frequency_response(
        plane.shape, spec.kind, spec.high, size=spec.size, cutoff=spec.cutoff,
        order=spec.order, cancelled=cancelled,
    )
    filtered = apply_response(coefficients, response, cancelled=cancelled)
    inverse = transform2d(filtered, method, inverse=True, cancelled=cancelled)
    spatial = spatial_view = difference = None
    if spec.kind in SPATIAL:
        spatial = spatial_filter(plane, spec.kind, spec.high, size=spec.size, cancelled=cancelled)
        spatial_view = np.empty(plane.shape, dtype=np.uint8)
        difference = 0.0

    output = np.empty(plane.shape, dtype=np.uint8)
    mask = np.empty(plane.shape, dtype=np.uint8)
    spectrum = np.empty(plane.shape, dtype=np.uint8)
    # Referencia fija para poder comparar la intensidad espectral entre filtros.
    scale = log1p(abs(complex(coefficients[0, 0])))
    offset = 128 if spec.high else 0
    imaginary = 0.0
    h, w = plane.shape
    for y in range(h):
        if cancelled is not None and cancelled():
            raise CancelledError
        row = (y + h // 2) % h
        for x in range(w):
            value = complex(inverse[y, x])
            imaginary = max(imaginary, abs(value.imag))
            output[y, x] = _sample(value.real + offset)
            if spatial is not None:
                reference = float(spatial[y, x])
                difference = max(difference, abs(value - reference))
                spatial_view[y, x] = _sample(reference + offset)
            col = (x + w // 2) % w
            mask[row, col] = _sample(255 * abs(float(response[y, x])))
            level = log1p(abs(complex(filtered[y, x])))
            spectrum[row, col] = _sample(255 * level / scale) if scale else 0
    return FilterResult(response, filtered, inverse, spatial, output, spatial_view,
                        mask, spectrum, difference, imaginary)
