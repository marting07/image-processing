"""Reducción de una figura binaria a la cuadrícula de 8 × 8 de los dígitos de UCI."""

import numpy as np

from .components import Region


# Mapa de 32 × 32 dividido en bloques de 4 × 4. Cada bloque vale de 0 a 16.
SIDE, BLOCK, GRID = 32, 4, 8
# El trazo ocupa todo el alto y entre 8 y 24 columnas. Una raya fina se ensancha.
NARROWEST, WIDEST = 8, 24


def digit_grid(labels: np.ndarray, region: Region) -> tuple[int, ...]:
    """Ajusta la región al alto del mapa, la centra a lo ancho y cuenta píxeles por bloque."""
    height, width = region.bottom - region.top + 1, region.right - region.left + 1
    columns = min(WIDEST, max(NARROWEST, int(width * SIDE / height + .5)))
    left = (SIDE - columns) // 2
    counts = [0] * (GRID * GRID)
    for y in range(SIDE):
        # El centro de cada celda del mapa se lee en la caja de la región.
        row = region.top + int((y + .5) * height / SIDE)
        for x in range(columns):
            column = region.left + int((x + .5) * width / columns)
            if labels[row, column] == region.label:
                counts[y // BLOCK * GRID + (left + x) // BLOCK] += 1
    return tuple(counts)


def shift_grid(values: tuple[int, ...], columns: int) -> tuple[int, ...]:
    """Desplaza la cuadrícula hacia la derecha y rellena con 0."""
    return tuple(values[y * GRID + x - columns] if 0 <= x - columns < GRID else 0
                 for y in range(GRID) for x in range(GRID))
