"""Una inspección siempre identifica la misma posición del original y de la vista."""

from dataclasses import dataclass

import numpy as np

from image_processing.core.image import validate_image


@dataclass
class Session:
    name: str
    original: np.ndarray
    view: np.ndarray
    x: int
    y: int
    mode: str = "original"

    @classmethod
    def open(cls, name: str, image: np.ndarray) -> "Session":
        validate_image(image)
        original = image.copy()
        original.flags.writeable = False
        height, width = original.shape[:2]
        return cls(name, original, original, width // 2, height // 2)

    def set_view(self, mode: str, result: np.ndarray) -> None:
        validate_image(result)
        shape = self.original.shape if mode == "compare" else self.original.shape[:2]
        if result.shape != shape or mode not in ("gray", "r", "g", "b", "compare"):
            raise ValueError("La vista no corresponde a la imagen original.")
        if mode != "gray" and self.original.ndim != 3:
            raise ValueError("La imagen no tiene canales RGB.")
        result.flags.writeable = False
        self.mode, self.view = mode, result

    def restore(self) -> None:
        self.mode, self.view = "original", self.original

    def select(self, x: int, y: int) -> None:
        height, width = self.view.shape[:2]
        if not (0 <= x < width and 0 <= y < height):
            raise ValueError("Píxel fuera de la imagen.")
        self.x, self.y = x, y
