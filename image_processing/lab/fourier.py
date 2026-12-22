"""Análisis de un plano sin alterar la entrada activa del laboratorio."""

from concurrent.futures import CancelledError
from dataclasses import dataclass
from time import perf_counter

import numpy as np

from image_processing.core.image import validate_image
from image_processing.operations.color import extract_channel, to_grayscale
from image_processing.operations.fourier import transform2d
from image_processing.operations.spectrum import reconstruction, spectrum_views


@dataclass(frozen=True)
class Analysis:
    plane: np.ndarray
    coefficients: np.ndarray
    restored: np.ndarray
    maximum: float
    rmse: float
    seconds: float
    direct_seconds: float | None
    difference: float | None


def regions(width, height):
    """Ofrece regiones centradas sin cambiar el paso ni rellenar la imagen."""
    sizes = []
    for limit in (512, 256, 128, 64, 32, 16, 8):
        size = min(width, limit), min(height, limit)
        if size not in sizes:
            sizes.append(size)
    # También ofrecer una región compatible con radix 2 para ejes cortos o impares.
    compatible = tuple(1 << (n.bit_length() - 1) for n in sizes[0])
    if compatible not in sizes:
        sizes.insert(1, compatible)
    return sizes


def center_region(image, size):
    validate_image(image)
    h, w = image.shape[:2]
    if size not in regions(w, h):
        raise ValueError("La región no corresponde a la entrada.")
    width, height = size
    x, y = (w - width) // 2, (h - height) // 2
    return image[y:y + height, x:x + width]


def _difference(first, second, cancelled):
    peak = 0.0
    for row, other in zip(first, second, strict=True):
        if cancelled is not None and cancelled():
            raise CancelledError
        for a, b in zip(row, other, strict=True):
            peak = max(peak, abs(complex(a) - complex(b)))
    return peak


def analyze(region, channel, method, centered, logarithmic, *, cancelled=None):
    """En la comparación se reconstruye desde la FFT y se contrastan las directas."""
    validate_image(region)
    if channel == "gray":
        plane = to_grayscale(region, cancelled=cancelled)
    else:
        plane = extract_channel(region, ("r", "g", "b").index(channel))
    algorithm = "fft" if method == "compare" else method
    start = perf_counter()
    coefficients = transform2d(plane, algorithm, cancelled=cancelled)
    seconds = perf_counter() - start
    direct_seconds = difference = None
    if method == "compare":
        start = perf_counter()
        direct = transform2d(plane, "dft", cancelled=cancelled)
        direct_seconds = perf_counter() - start
        difference = _difference(coefficients, direct, cancelled)
    inverse = transform2d(coefficients, algorithm, inverse=True, cancelled=cancelled)
    restored, maximum, rmse = reconstruction(inverse, plane, cancelled=cancelled)
    result = Analysis(plane, coefficients, restored, maximum, rmse, seconds, direct_seconds, difference)
    views = spectrum_views(coefficients, centered=centered, logarithmic=logarithmic, cancelled=cancelled)
    return result, views
