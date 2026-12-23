"""Estado de un experimento, independiente de la interfaz."""

from dataclasses import dataclass
from itertools import count

import numpy as np

from image_processing.core.image import validate_image
from image_processing.lab.geometry import Geometry
from image_processing.lab.kernels import METHODS, RELIEF, kernel_name
from image_processing.operations.convolution import Kernel
from image_processing.operations.neighborhood import WINDOW_SIZES


# Una respuesta tardía también puede proceder de otra imagen ya cerrada.
_requests = count(1)


@dataclass(frozen=True)
class Operation:
    name: str
    low: int = 0
    high: int = 0
    default: int = 0
    parameter: str = ""


NEIGHBORHOODS = ("mean", "binomial")
BORDERS = {"replicate": "Réplica", "reflect": "Reflexión", "zero": "Ceros"}

OPERATIONS = {
    "brightness": Operation("Brillo", -255, 255, 0, "{:+d}"),
    "negative": Operation("Negativo"),
    "contrast": Operation("Contraste", 0, 300, 100, "{} %"),
    "range": Operation("Rango 10–50"),
    "sigmoid": Operation("Sigmoide", 0, 100, 10, "β = {}"),
    "threshold": Operation("Umbral", 0, 255, 128, "{}"),
    "gray": Operation("Gris"),
    "mean": Operation("Media", WINDOW_SIZES[0], WINDOW_SIZES[-1], 3),
    "binomial": Operation("Binomial", WINDOW_SIZES[0], WINDOW_SIZES[-1], 3),
}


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
        height, width = self.original.shape[:2]
        self.geometry = Geometry.create(width, height)
        self.kernel = RELIEF
        self.kernel_method = "convolution"
        self.border = "replicate"
        self._settings = {key: op.default for key, op in OPERATIONS.items()}
        self.input = self.original
        self.steps = 0
        self._clear_outputs()

    def _clear_outputs(self) -> None:
        self.cancel()
        self.result: np.ndarray | None = None
        self.result_label = ""
        self.preview: np.ndarray | None = None
        self.can_promote = False

    def setting(self, operation: str) -> int:
        return self._settings[operation]

    @property
    def delta(self) -> int:
        if self.operation == "geometry":
            return self.geometry.amount
        if self.operation == "kernel":
            return len(self.kernel.weights)
        return self._settings[self.operation]

    @property
    def stride(self) -> int:
        """Paso de muestreo para acotar ambos lados de la vista a 640 píxeles."""
        return max(1, (max(self.input.shape[:2]) + 639) // 640)

    def sample(self) -> np.ndarray:
        """Obtener una vista de solo lectura de la entrada activa."""
        step = self.stride
        return self.input[::step, ::step]

    @property
    def neighborhood(self) -> bool:
        return self.operation in NEIGHBORHOODS

    def configure_kernel(self, method: str, kernel: Kernel, border: str) -> bool:
        if method not in METHODS or border not in BORDERS:
            raise ValueError("Operación o borde desconocido.")
        if not isinstance(kernel, Kernel) or len(kernel.weights) != 3:
            raise ValueError("El laboratorio requiere un núcleo de 3 × 3.")
        if (self.operation == "kernel" and method == self.kernel_method
                and kernel == self.kernel and border == self.border):
            return False
        self.operation = "kernel"
        self.kernel_method = method
        self.kernel = kernel
        self.border = border
        self._invalidate()
        return True

    def configure_geometry(self, geometry: Geometry) -> bool:
        if self.operation == "geometry" and self.geometry == geometry:
            return False
        self.geometry = geometry
        self.operation = "geometry"
        self._invalidate()
        return True

    def _invalidate(self):
        self.cancel()
        self.preview = None
        self.can_promote = False

    def configure(self, operation: str, delta: int, *, border: str | None = None) -> bool:
        """Conservar el resultado anterior como referencia al cambiar parámetros."""
        if operation not in OPERATIONS:
            raise ValueError("Operación desconocida.")
        if operation == "gray" and self.input.ndim != 3:
            raise ValueError("La conversión a gris requiere RGB.")
        spec = OPERATIONS[operation]
        if type(delta) is not int or not spec.low <= delta <= spec.high:
            raise ValueError(f"Ajuste inválido para {spec.name}.")
        border = self.border if border is None else border
        if border not in BORDERS:
            raise ValueError("Modo de borde desconocido.")
        if operation in NEIGHBORHOODS and delta not in WINDOW_SIZES:
            raise ValueError("El lado de la ventana debe ser impar.")
        if (operation, delta, border) == (self.operation, self.delta, self.border):
            return False
        self._invalidate()
        self.operation = operation
        self.border = border
        # Comparar los dos filtros sobre la misma ventana y el mismo borde.
        keys = NEIGHBORHOODS if self.neighborhood else (operation,)
        for key in keys:
            self._settings[key] = delta
        return True

    @property
    def label(self) -> str:
        if self.operation == "geometry":
            return self.geometry.label
        if self.operation == "kernel":
            return f"{METHODS[self.kernel_method]} · {kernel_name(self.kernel)} · {BORDERS[self.border]}"
        spec = OPERATIONS[self.operation]
        if self.neighborhood:
            return f"{spec.name} {self.delta} × {self.delta} · {BORDERS[self.border]}"
        return f"{spec.name} {spec.parameter.format(self.delta)}".rstrip()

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
        shape = expected.shape[:2] if self.operation == "gray" else expected.shape
        if image.shape != shape:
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
        self._use_input(self.result)
        return True

    def use_complete_plane(self, plane: np.ndarray) -> None:
        """Encadena la vista completa elegida en Filtrado o Registro."""
        validate_image(plane)
        if plane.shape != self.input.shape[:2]:
            raise ValueError("El plano debe cubrir toda la entrada.")
        self._use_input(_snapshot(plane))

    def use_mapped_image(self, image: np.ndarray) -> None:
        """Encadena un resultado geométrico completo del mismo tipo que la entrada."""
        validate_image(image)
        if image.shape != self.input.shape:
            raise ValueError("El resultado geométrico debe conservar el tamaño y los canales.")
        self._use_input(_snapshot(image))

    def _use_input(self, image):
        self.input = image
        if self.operation == "gray":
            self.operation = "brightness"
        self.steps += 1
        self._clear_outputs()
