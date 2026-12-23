"""Lectura ordenada de los fotogramas de una secuencia."""

from pathlib import Path
import re

import numpy as np

from image_processing.lab.pairs import region
from image_processing.operations.color import to_grayscale

MAX_FRAMES = 60


def ordered(paths):
    """Ordena por nombre y compara los números por su valor, así 2 precede a 10."""
    def key(path):
        parts = re.split(r"([0-9]+)", Path(path).name.casefold())
        return [int(part) if i % 2 else part for i, part in enumerate(parts)], str(path)

    return tuple(sorted(paths, key=key))


def read_frames(paths, *, cancelled=None) -> tuple[np.ndarray, ...]:
    """Conserva solo el plano gris central de cada archivo."""
    from image_processing.adapters.images import read_image

    if not 2 <= len(paths) <= MAX_FRAMES:
        raise ValueError(f"Elige entre 2 y {MAX_FRAMES} fotogramas.")
    frames, size = [], None
    for path in paths:
        name = Path(path).name
        try:
            image = read_image(path, cancelled=cancelled)
        except ValueError as error:
            raise ValueError(f"{name}: {error}") from error
        height, width = image.shape[:2]
        if size is None:
            size = height, width
        elif size != (height, width):
            raise ValueError(f"{name} mide {width} × {height}. El primer fotograma mide "
                             f"{size[1]} × {size[0]} y todos deben tener el mismo ancho y alto.")
        frames.append(to_grayscale(region(image), cancelled=cancelled))
    return tuple(frames)
