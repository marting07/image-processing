"""Experimentos acotados de Fourier sobre un perfil y un recorte del plano activo."""

from cmath import phase
from typing import NamedTuple

import numpy as np

from image_processing.operations.fourier import fft_stages, transform1d, transform2d
from image_processing.operations.fourier_identities import identity
from image_processing.operations.fourier_pairs import analytic_pair
from image_processing.operations.fourier_planes import (
    compare_convolution, cosine_plane, row_pass, shifted_rows,
)
from image_processing.operations.harmonics import EIGHT, FOUR, PULSE, synthesize
from image_processing.operations.spectrum import spectrum_views

EXAMPLES = {"four": FOUR, "pulse": PULSE, "eight": EIGHT}


class Series(NamedTuple):
    source: tuple
    left: tuple
    right: tuple
    error: float
    phases: tuple
    spectrum: tuple
    stages: tuple


def profile(plane, x, y):
    """Toma dieciséis valores contiguos. Solo repite si la fila es más corta."""
    width = plane.shape[1]
    first = max(0, min(x - 8, width - 16))
    return first, tuple(int(plane[y, (first+i) % width]) for i in range(16))


def series(group, key, samples, count=0):
    spectrum = stages = ()
    if group == "pairs":
        source, right = analytic_pair(key)
        left = transform1d(source)
    elif group == "identities":
        source = samples
        left, right = identity(key, source)
    elif group == "harmonics":
        source = EXAMPLES.get(key, samples)
        spectrum = transform1d(source)
        left, right = synthesize(spectrum, count), tuple(complex(v) for v in source)
    elif group == "fft":
        source = EXAMPLES.get(key, samples)
        stages = fft_stages(source)
        left, right = stages[-1], transform1d(source)
    else:
        raise ValueError("Familia de Fourier desconocida.")
    error = max(abs(a-b) for a, b in zip(left, right, strict=True))
    floor = max(abs(z) for z in left) * 1e-12
    phases = tuple(phase(z) if abs(z) > floor else None for z in left)
    return Series(source, left, right, error, phases, spectrum, stages)


def patch(plane, x, y):
    h, w = plane.shape
    left, top = max(0, min(x-8, w-16)), max(0, min(y-8, h-16))
    return np.array(plane[top:top+16, left:left+16], dtype=np.complex128)


class Maps(NamedTuple):
    source: np.ndarray
    intermediate: np.ndarray | None
    result: np.ndarray
    reference: np.ndarray
    error: float
    views: tuple[np.ndarray, np.ndarray]


def _gray(values, *, stretch=False):
    low, high = 0.0, 255.0
    if stretch:
        low = min(complex(z).real for row in values for z in row)
        high = max(complex(z).real for row in values for z in row)
    view = np.empty(values.shape, dtype=np.uint8)
    for y, row in enumerate(values):
        for x, z in enumerate(row):
            level = (complex(z).real - low) / (high-low) if high > low else 0
            view[y, x] = min(255, max(0, int(255*level + 0.5)))
    return view


def planes(key, plane, x, y):
    if key == "matrix":
        source = np.array([[1, 2, 3, 4], [4, 3, 2, 1]], dtype=np.complex128)
    elif key == "cosine":
        source = cosine_plane()
    elif key == "diagonal":
        source = shifted_rows()
    elif key == "patch":
        source = patch(plane, x, y)
    else:
        raise ValueError("Plano de Fourier desconocido.")
    method = "fft" if all(n & (n-1) == 0 for n in source.shape) else "dft"
    result = transform2d(source, method)
    intermediate = row_pass(source)
    reference = row_pass(intermediate.T).T
    error = max(abs(complex(a)-complex(b)) for r, s in zip(result, reference)
                for a, b in zip(r, s))
    magnitude, _ = spectrum_views(result, centered=False, logarithmic=True)
    return Maps(source, intermediate, result, reference, error,
                (_gray(source, stretch=key != "patch"), magnitude))


def convolution(key, plane, x, y, *, linear):
    if key == "delay":
        kernel = np.array([[0, 0], [0, 1]], dtype=np.complex128)
    elif key == "average":
        kernel = np.full((3, 3), 1/9, dtype=np.complex128)
    else:
        raise ValueError("Núcleo de Fourier desconocido.")
    source = patch(plane, x, y)
    comparison = compare_convolution(source, kernel, linear=linear)
    return Maps(source, None, comparison.spectral, comparison.direct, comparison.error,
                (_gray(source), _gray(comparison.spectral)))
