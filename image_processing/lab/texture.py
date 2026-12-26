"""Textura sintética con detalle en todas las direcciones."""

import numpy as np

from image_processing.lab.segmentation import SIDE, with_noise
from image_processing.operations.geometry import round_sample
from image_processing.operations.horn_flow import smooth


def texture(*, cancelled=None):
    """Ruido de semilla fija suavizado y extendido a todo el rango de grises."""
    base = with_noise(np.full((SIDE, SIDE), 128, dtype=np.uint8), 40, cancelled=cancelled)
    rows = smooth(base.tolist(), 4, cancelled=cancelled)
    low, high = min(map(min, rows)), max(map(max, rows))
    return np.array([[round_sample(255 * (v - low) / (high - low)) for v in row] for row in rows],
                    dtype=np.uint8)
