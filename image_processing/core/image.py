"""Contrato de entrada de imágenes en escala de grises y RGB."""

import numpy as np


def validate_image(image: np.ndarray) -> None:
    """Valida una imagen uint8 de forma H×W o H×W×3 sin modificarla.

    Acepta vistas y matrices de solo lectura. Lanza TypeError si el objeto
    o el tipo de píxel no es válido y ValueError si la forma es inválida.
    """
    if not isinstance(image, np.ndarray):
        raise TypeError("La imagen debe ser un numpy.ndarray.")
    if image.dtype != np.uint8:
        raise TypeError("Los píxeles deben ser de tipo uint8.")
    if image.ndim != 2 and not (image.ndim == 3 and image.shape[2] == 3):
        raise ValueError("La imagen debe tener forma H×W (gris) o H×W×3 (RGB).")
    if image.shape[0] == 0 or image.shape[1] == 0:
        raise ValueError("La altura y el ancho deben ser mayores que cero.")
