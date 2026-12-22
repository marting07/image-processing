"""Inspección de una muestra RGB del original en formato PPM ASCII."""

from dataclasses import dataclass

import numpy as np

from image_processing.core.image import validate_image


EXAMPLE_P3 = """P3
# Ancho y alto en pixeles
3 2
# Valor maximo por canal
255
# Rojo, verde y azul
255 0 0 0 255 0 0 0 255
# Negro, gris y blanco
0 0 0 128 128 128 255 255 255
"""


@dataclass(frozen=True)
class Patch:
    """Origen superior izquierdo, copia RGB de solo lectura y texto P3."""

    x: int
    y: int
    pixels: np.ndarray
    text: str


def sample_p3(image: np.ndarray, x: int, y: int) -> Patch:
    """Sitúa (x, y) abajo al centro de una ventana de hasta 3 × 2.

    En los bordes desplaza la ventana para conservar todas las muestras
    posibles sin rellenar ni replicar píxeles.
    """
    validate_image(image)
    if image.ndim != 3:
        raise ValueError("La muestra P3 requiere una imagen RGB.")
    if type(x) is not int or type(y) is not int:
        raise TypeError("Las coordenadas deben ser enteros.")
    height, width = image.shape[:2]
    if not (0 <= x < width and 0 <= y < height):
        raise ValueError("Píxel fuera de la imagen.")

    columns, rows = min(3, width), min(2, height)
    left = min(max(0, x - 1), width - columns)
    top = max(0, y - 1)
    pixels = image[top:top + rows, left:left + columns].copy()
    pixels.flags.writeable = False

    return Patch(left, top, pixels, patch_text(pixels))


def patch_text(pixels: np.ndarray) -> str:
    """Serializa la muestra editable sin metadatos, en filas de hasta tres tripletas."""
    validate_image(pixels)
    rows, columns = pixels.shape[:2]
    if pixels.ndim != 3 or rows > 2 or columns > 3:
        raise ValueError("Se requiere una muestra RGB de hasta 3 × 2 píxeles.")
    lines = ["P3", f"{columns} {rows}", "255"]
    for row in pixels:
        lines.append(" ".join(f"{int(r)} {int(g)} {int(b)}" for r, g, b in row))
    return "\n".join(lines) + "\n"
