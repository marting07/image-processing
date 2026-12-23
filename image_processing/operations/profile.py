"""Lectura de una línea de la imagen, en orden de índices crecientes."""

from image_processing.core.image import validate_image
from image_processing.operations.color import gray_value


def profile(image, axis: str, line: int, start: int, length: int,
            channel: str = "gray") -> tuple[int, ...]:
    """Devuelve intensidades enteras sin normalizar ni extender los bordes."""
    validate_image(image)
    if axis not in ("row", "column"):
        raise ValueError("Se requiere una fila o una columna.")
    if any(type(i) is not int for i in (line, start, length)):
        raise TypeError("Los índices del perfil deben ser enteros.")
    h, w = image.shape[:2]
    rows, size = (h, w) if axis == "row" else (w, h)
    if not (0 <= line < rows and 0 <= start < size and 1 <= length <= size - start):
        raise ValueError("El perfil excede la imagen.")
    values = image[line] if axis == "row" else image[:, line]
    values = values[start:start + length]
    if channel != "gray":
        if image.ndim != 3 or channel not in ("r", "g", "b"):
            raise ValueError("Canal no disponible.")
        values = values[:, ("r", "g", "b").index(channel)]
    if values.ndim == 1:
        return tuple(int(v) for v in values)
    return tuple(gray_value(*v) for v in values)
