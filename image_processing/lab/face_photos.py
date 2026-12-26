"""Práctica 21C. Verificación con fotografías reales leídas de una carpeta local."""

from typing import NamedTuple

import numpy as np

from image_processing.lab import face_verification
from image_processing.lab.face_verification import Detection, sheet
from image_processing.lab.faces import SIDE, Photo


# Cuántas personas se leen. MUCT tiene 276.
COUNTS = (80, 160, 276)


class Field(NamedTuple):
    """fixed son los puntos medios de validación y corner, la esquina común de lo que se muestra."""

    validation: tuple[Photo, ...]
    test: tuple[Photo, ...]
    plane: np.ndarray
    fixed: tuple[tuple[float, float], ...]
    corner: tuple[int, int]


def arrange(people) -> Field:
    """Reparte las personas alternadas entre validación y prueba, con todas sus fotos."""
    if len(people) < 4 or any(len(photos) < 2 for photos in people):
        raise ValueError("Se necesitan cuatro personas con dos fotos cada una.")
    validation, test = (tuple(p for photos in people[start::2] for p in photos)
                        for start in (0, 1))
    fixed = tuple(tuple(sum(p.points[i][axis] for p in validation) / len(validation)
                        for axis in (0, 1)) for i in range(3))
    height, width = test[0].plane.shape
    # Los ojos quedan algo por encima del centro del recuadro, como en la 21A.
    left = min(width - SIDE, max(0, round((fixed[0][0] + fixed[1][0]) / 2 - SIDE / 2)))
    top = min(height - SIDE, max(0, round((fixed[0][1] + fixed[1][1]) / 2 - SIDE / 2 + 5)))
    tiles = [p.plane[top:top + SIDE, left:left + SIDE] for p in test]
    return Field(validation, test, sheet(tiles, SIDE), fixed, (left, top))


def detect(field: Field, error, shift, tone, passes, admitted, *, cancelled=None) -> Detection:
    """shift mueve cada foto por separado, como si la persona se hubiera vuelto a sentar."""
    return face_verification.detect(field, error, tone, passes, admitted, fixed=field.fixed,
                                    shift=shift, cancelled=cancelled)
