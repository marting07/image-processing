"""Tareas de lectura y cálculo que se ejecutan fuera del hilo gráfico."""

import numpy as np

from image_processing.adapters.patterns import generate_pattern
from image_processing.adapters.waves import waves
from image_processing.operations.color import compose_rgb, extract_channel, to_grayscale


_cancel = None


def initialize(cancel):
    global _cancel
    _cancel = cancel


def generate(kind: str, width: int, height: int) -> np.ndarray:
    if kind == "waves":
        return waves(width, height)
    return generate_pattern(kind, width, height)


def read_file(path: str) -> np.ndarray:
    from image_processing.adapters.images import read_image

    return read_image(path)


def convert(image: np.ndarray, mode: str) -> np.ndarray:
    if mode == "gray":
        return to_grayscale(image, cancelled=_cancel.is_set if _cancel is not None else None)
    if mode == "compare":
        return compose_rgb(*(extract_channel(image, channel) for channel in range(3)))
    return extract_channel(image, ("r", "g", "b").index(mode))
