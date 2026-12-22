"""Rejilla común para el registro y la estereoscopía."""

from image_processing.core.image import validate_image


def region(image):
    """Recorta el centro antes de enviar la referencia al proceso hijo."""
    validate_image(image)
    h, w = image.shape[:2]
    if min(w, h) < 32:
        raise ValueError("Se requieren al menos 32 píxeles por eje.")
    x, y = max(0, w - 512) // 2, max(0, h - 512) // 2
    return image[y:y + 512, x:x + 512]
