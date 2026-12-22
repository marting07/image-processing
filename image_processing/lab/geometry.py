"""Transformaciones del laboratorio en coordenadas de la imagen completa."""

from dataclasses import dataclass, field

from image_processing.operations.matrix import IDENTITY, Matrix, affine, inverse, matrix


@dataclass(frozen=True)
class Preset:
    name: str
    low: int = 0
    high: int = 0
    default: int = 0
    unit: str = ""


PRESETS = {
    "rotation": Preset("Rotación", -180, 180, 20, "°"),
    "scale": Preset("Escala", 10, 300, 80, " %"),
    "tx": Preset("Traslación X", -1024, 1024, 32, " px"),
    "ty": Preset("Traslación Y", -1024, 1024, 32, " px"),
    "shear_x": Preset("Cizalla X", -75, 75, 20, "°"),
    "shear_y": Preset("Cizalla Y", -75, 75, 20, "°"),
    "perspective": Preset("Proyectiva", -40, 40, 10, " × 10⁻⁴"),
    "identity": Preset("Identidad"),
    "custom": Preset("Personalizada"),
}
INTERPOLATIONS = {"bilinear": "Bilineal", "nearest": "Vecino más cercano"}


@dataclass(frozen=True)
class Geometry:
    """Identifica en conjunto el método, sus parámetros y ambas direcciones del mapa."""

    key: str
    amount: int
    interpolation: str
    direct: Matrix
    backward: Matrix = field(init=False)

    def __post_init__(self):
        direct = matrix(self.direct)
        object.__setattr__(self, "direct", direct)
        object.__setattr__(self, "backward", inverse(direct))

    @classmethod
    def create(cls, width, height, key="rotation", amount=None,
               interpolation="bilinear", custom=IDENTITY):
        if key not in PRESETS or interpolation not in INTERPOLATIONS:
            raise ValueError("Transformación o interpolación desconocida.")
        spec = PRESETS[key]
        if amount is None:
            amount = spec.default
        if type(amount) is not int or not spec.low <= amount <= spec.high:
            raise ValueError("Parámetro geométrico fuera del intervalo.")
        if key == "custom":
            direct = custom
        elif key == "identity":
            direct = IDENTITY
        elif key == "perspective":
            # La figura 1.20 da el mapa de destino a origen. El editor recibe H directa.
            direct = (IDENTITY[0], IDENTITY[1], (-amount / 10000, 0.0, 1.0))
        else:
            if key == "rotation":
                args = {"angle": amount}
            elif key == "scale":
                args = {"sx": amount / 100, "sy": amount / 100}
            else:
                args = {key: amount}
            direct = affine(width, height, **args)
        return cls(key, amount, interpolation, direct)

    @property
    def label(self):
        spec = PRESETS[self.key]
        value = f" {self.amount}{spec.unit}" if spec.unit else ""
        return f"{spec.name}{value} · {INTERPOLATIONS[self.interpolation]}"

    @property
    def formula(self):
        if self.key == "perspective":
            return f"(u, v) = (x, y) / (1 {self.amount / 10000:+.4f} x)"
        if self.key == "rotation":
            return "Giro centrado · Positivo en sentido horario"
        if self.key == "scale":
            return "Escala uniforme sobre el centro"
        if self.key in ("tx", "ty"):
            return "Desplazamiento · +X derecha, +Y abajo"
        if self.key.startswith("shear"):
            return "Cizalla centrada · Factor = tan(ángulo)"
        return "Origen = H⁻¹ × destino · Dividir entre w"
