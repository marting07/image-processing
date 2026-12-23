"""Escenas y vistas de las derivadas espaciales de la práctica 7D."""

from concurrent.futures import CancelledError
from math import isnan

import numpy as np

from image_processing.operations.color import to_grayscale
from image_processing.operations.geometry import round_sample
from image_processing.operations.spatial_derivatives import analyze


def _rows(height, cancelled):
    for y in range(height):
        if cancelled is not None and cancelled():
            raise CancelledError
        yield y


def _scene(image, scene, cancelled):
    if scene == "image":
        return to_grayscale(image, cancelled=cancelled)
    if scene not in ("ramp", "step"):
        raise ValueError("Escena desconocida.")
    plane = np.empty((65, 65), dtype=np.uint8)
    for y in _rows(65, cancelled):
        for x in range(65):
            plane[y, x] = 20 + 2 * x + y if scene == "ramp" else (40 if x < 32 else 200)
    return plane


def _scales(values, cancelled):
    """Comparte el máximo absoluto de cada orden, incluida la traza del Hessiano."""
    scales = {}
    groups = (("dx", "dy"), ("dxx", "dxy", "dyy", "laplacian"), ("magnitude",))
    for group in groups:
        peak = 0.0
        for name in group:
            plane = values[name]
            height, width = plane.shape
            for y in _rows(height, cancelled):
                for x in range(width):
                    peak = max(peak, abs(float(plane[y, x])))
        # Evita amplificar residuos en planos constantes. Se usa la misma
        # tolerancia absoluta que para el ángulo indefinido del motor.
        if peak <= 1e-10:
            peak = 0.0
        for name in group:
            scales[name] = peak
    return scales


def _color(angle):
    """HSV con saturación y valor máximos. Se reserva el negro para NaN."""
    if isnan(angle):
        return 0, 0, 0
    hue = (angle % 360) / 60
    sector = int(hue)
    fraction = hue - sector
    middle = round_sample(255 * (1 - fraction if sector % 2 else fraction))
    return (
        (255, middle, 0), (middle, 255, 0), (0, 255, middle),
        (0, middle, 255), (middle, 0, 255), (255, 0, middle),
    )[sector % 6]


def study(
    image, scene, kind, radius, sigma, method, border, *, cancelled=None,
) -> tuple[dict[str, np.ndarray], dict[str, np.ndarray], dict[str, float]]:
    """Conserva los planos numéricos y devuelve sus vistas y amplitudes de escala.

    El cero de las derivadas corresponde a 128 y los extremos a 1 y 255.
    La magnitud se muestra de 0 a 255. Una escala nula conserva el nivel de cero.
    """
    plane = _scene(image, scene, cancelled)
    values = analyze(plane, kind, radius, sigma, method, border, cancelled=cancelled)
    values["input"] = plane
    scales = _scales(values, cancelled)
    height, width = plane.shape
    views = {"input": plane.copy()}
    for name, peak in scales.items():
        source = values[name]
        view = np.empty(plane.shape, dtype=np.uint8)
        offset, span = (0, 255) if name == "magnitude" else (128, 127)
        for y in _rows(height, cancelled):
            for x in range(width):
                ratio = float(source[y, x]) / peak if peak else 0.0
                view[y, x] = round_sample(offset + span * ratio)
        views[name] = view

    smooth = np.empty(plane.shape, dtype=np.uint8)
    angle = np.empty((height, width, 3), dtype=np.uint8)
    for y in _rows(height, cancelled):
        for x in range(width):
            sample = round_sample(float(values["smooth"][y, x]))
            smooth[y, x] = min(255, max(0, sample))
            angle[y, x] = _color(float(values["angle"][y, x]))
    views["smooth"] = smooth
    views["angle"] = angle
    return values, views, scales
