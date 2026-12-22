"""Estado de un experimento de intensidad, independiente de la interfaz."""

from itertools import count

import numpy as np

from image_processing.core.image import validate_image


# Una respuesta tardía también puede proceder de otra imagen ya cerrada.
_requests = count(1)


def _snapshot(image: np.ndarray) -> np.ndarray:
    copy = image.copy()
    copy.flags.writeable = False
    return copy


class Experiment:
    """Conserva el original y solo encadena resultados por promoción explícita."""

    def __init__(self, original: np.ndarray):
        validate_image(original)
        self.original = _snapshot(original)
        self.reset()

    def reset(self) -> None:
        """Volver al original y a los parámetros iniciales."""
        self.operation = "brightness"
        self.delta = 0
        self.input = self.original
        self.steps = 0
        self._clear_outputs()

    def _clear_outputs(self) -> None:
        self.cancel()
        self.result: np.ndarray | None = None
        self.result_label = ""
        self.preview: np.ndarray | None = None
        self.can_promote = False

    @property
    def stride(self) -> int:
        """Paso de muestreo para acotar ambos lados de la vista a 640 píxeles."""
        return max(1, (max(self.input.shape[:2]) + 639) // 640)

    def sample(self) -> np.ndarray:
        """Obtener una vista de solo lectura de la entrada activa."""
        step = self.stride
        return self.input[::step, ::step]

    def configure(self, operation: str, delta: int) -> None:
        """Conservar el resultado anterior como referencia al cambiar parámetros."""
        if operation not in ("brightness", "negative"):
            raise ValueError("Operación desconocida.")
        if type(delta) is not int or not -255 <= delta <= 255:
            raise ValueError("El brillo debe ser un entero entre -255 y 255.")
        if (operation, delta) == (self.operation, self.delta):
            return
        self.cancel()
        self.operation, self.delta = operation, delta
        self.preview = None
        self.can_promote = False

    @property
    def label(self) -> str:
        return f"Brillo {self.delta:+d}" if self.operation == "brightness" else "Negativo"

    def begin(self, preview: bool) -> int:
        """Sustituir cualquier solicitud anterior y devolver su nuevo identificador."""
        token = next(_requests)
        self._pending = (token, preview)
        return token

    def cancel(self) -> None:
        """Invalidar el trabajo pendiente sin descartar las imágenes aceptadas."""
        self._pending: tuple[int, bool] | None = None

    def complete(self, token: int, image: np.ndarray) -> bool:
        """Consumir una respuesta vigente una sola vez, incluso si falla la validación."""
        if self._pending is None or self._pending[0] != token:
            return False
        _, preview = self._pending
        self.cancel()
        validate_image(image)
        expected = self.sample() if preview else self.input
        if image.shape != expected.shape:
            raise ValueError("Las dimensiones no corresponden a la solicitud.")
        if preview:
            self.preview = _snapshot(image)
        else:
            self.result = _snapshot(image)
            self.result_label = self.label
            self.preview = None
            self.can_promote = True
        return True

    def promote(self) -> bool:
        """Usar el último resultado completo vigente como nueva entrada."""
        if not self.can_promote or self.result is None:
            return False
        self.input = self.result
        self.steps += 1
        self._clear_outputs()
        return True
