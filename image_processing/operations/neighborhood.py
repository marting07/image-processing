"""Media y suavizado binomial separables sobre muestras grises o RGB."""

from collections.abc import Callable
from concurrent.futures import CancelledError

import numpy as np

from image_processing.core.image import validate_image


WINDOW_SIZES = range(1, 16, 2)


def weights(kind: str, size: int) -> tuple[int, ...]:
    """Pesos de una dimensión, sin normalizar."""
    if type(size) is not int or not isinstance(kind, str):
        raise TypeError("Se requieren un nombre de filtro y un tamaño entero.")
    if size not in WINDOW_SIZES:
        raise ValueError("El tamaño debe ser impar entre 1 y 15.")
    if kind == "mean":
        return (1,) * size
    if kind != "binomial":
        raise ValueError("Filtro de vecindad desconocido.")
    # Coeficientes consecutivos de la fila size - 1 del triángulo de Pascal.
    row = [1]
    for k in range(1, size):
        row.append(row[-1] * (size - k) // k)
    return tuple(row)


def normalization(kernel: tuple[int, ...]) -> int:
    """La suma de la matriz de pesos separable es el cuadrado de la suma del vector."""
    mass = 0
    for coefficient in kernel:
        mass += coefficient
    return mass * mass


def validate_border(border: str) -> None:
    if not isinstance(border, str):
        raise TypeError("El borde debe ser una cadena.")
    if border not in ("zero", "replicate", "reflect"):
        raise ValueError("Modo de borde desconocido.")


def border_index(index: int, length: int, border: str) -> int | None:
    """Resuelve un índice exterior. None representa una muestra de valor cero."""
    validate_border(border)
    if type(index) is not int or type(length) is not int:
        raise TypeError("El índice y la longitud deben ser enteros.")
    if length < 1:
        raise ValueError("La longitud debe ser positiva.")
    if 0 <= index < length:
        return index
    if border == "zero":
        return None
    if border == "replicate" or length == 1:
        return 0 if index < 0 else length - 1
    period = 2 * (length - 1)
    position = index % period
    return min(position, period - position)


def _neighbors(center: int, length: int, border: str, kernel: tuple[int, ...]):
    """Omite los ceros exteriores conservando el divisor de la ventana completa."""
    start = center - len(kernel) // 2
    pairs = []
    for offset, weight in enumerate(kernel):
        index = border_index(start + offset, length, border)
        if index is not None:
            pairs.append((index, weight))
    return pairs


def horizontal_sums(source: memoryview, y: int, columns: list) -> list[int]:
    """Guarda las sumas enteras de una franja, sin redondeo intermedio."""
    row = []
    if source.ndim == 2:
        for neighbors in columns:
            total = 0
            for x, weight in neighbors:
                total += source[y, x] * weight
            row.append(total)
    else:
        for neighbors in columns:
            red = green = blue = 0
            for x, weight in neighbors:
                red += source[y, x, 0] * weight
                green += source[y, x, 1] * weight
                blue += source[y, x, 2] * weight
            row.extend((red, green, blue))
    return row


def filter_image(
    image: np.ndarray,
    kind: str,
    size: int,
    border: str,
    *,
    stride: int = 1,
    cancelled: Callable[[], bool] | None = None,
) -> np.ndarray:
    """Filtra centros (0, 0), (stride, 0), … con vecinos de la entrada original."""
    validate_image(image)
    kernel = weights(kind, size)
    validate_border(border)
    if type(stride) is not int:
        raise TypeError("El paso debe ser un entero.")
    if stride < 1:
        raise ValueError("El paso debe ser positivo.")

    divisor = normalization(kernel)
    height, width = image.shape[:2]
    xs, ys = range(0, width, stride), range(0, height, stride)
    channels = 1 if image.ndim == 2 else 3
    output = np.empty((len(ys), len(xs), *image.shape[2:]), dtype=np.uint8)
    source = memoryview(image)
    destination = memoryview(output).cast("B")

    # Cada franja conserva solo las filas que intervienen en la ventana actual.
    block_size = 512
    for start in range(0, len(xs), block_size):
        if cancelled is not None and cancelled():
            raise CancelledError
        columns = [_neighbors(x, width, border, kernel) for x in xs[start:start + block_size]]
        cache = {}
        for out_y, y in enumerate(ys):
            if cancelled is not None and cancelled():
                raise CancelledError
            neighbors = _neighbors(y, height, border, kernel)
            cache = {i: cache[i] for i, _ in neighbors if i in cache}
            rows = []
            for i, weight in neighbors:
                if i not in cache:
                    cache[i] = horizontal_sums(source, i, columns)
                rows.append((cache[i], weight))

            base = (out_y * len(xs) + start) * channels
            for j in range(len(columns) * channels):
                total = 0
                for row, weight in rows:
                    total += row[j] * weight
                # Pesos positivos y divisor completo garantizan el rango 0..255.
                destination[base + j] = (total + divisor // 2) // divisor
    return output
