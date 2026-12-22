"""Desglose de un único píxel de la entrada a resolución completa."""

from dataclasses import dataclass

from image_processing.core.image import validate_image
from image_processing.operations.neighborhood import border_index, weights


@dataclass(frozen=True)
class Term:
    source: tuple[int, int] | None
    value: int
    weight: int

    @property
    def product(self):
        return self.value * self.weight


@dataclass(frozen=True)
class Detail:
    rows: tuple[tuple[Term, ...], ...]
    total: int
    divisor: int

    @property
    def result(self):
        return (self.total + self.divisor // 2) // self.divisor


def pixel_detail(image, x, y, kind, size, border, channel=0) -> Detail:
    validate_image(image)
    height, width = image.shape[:2]
    if not (0 <= x < width and 0 <= y < height):
        raise ValueError("El centro debe estar dentro de la entrada.")
    if not 0 <= channel < (1 if image.ndim == 2 else 3):
        raise ValueError("Canal fuera de rango.")
    vector = weights(kind, size)
    radius = size // 2
    rows = []
    total = divisor = 0
    for i, wy in enumerate(vector):
        sy = border_index(y + i - radius, height, border)
        row = []
        for j, wx in enumerate(vector):
            sx = border_index(x + j - radius, width, border)
            if sx is None or sy is None:
                term = Term(None, 0, wx * wy)
            else:
                value = image[sy, sx] if image.ndim == 2 else image[sy, sx, channel]
                term = Term((sx, sy), int(value), wx * wy)
            row.append(term)
            total += term.product
            divisor += term.weight
        rows.append(tuple(row))
    return Detail(tuple(rows), total, divisor)
