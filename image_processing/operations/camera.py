"""Modelo de cámara finita, de la proyección pinhole al píxel del sensor CCD.

Los ejes de la cámara siguen a la imagen, con X a la derecha, Y hacia abajo y
Z hacia la escena. Las longitudes del mundo comparten una misma unidad.
"""

from collections.abc import Iterable
from dataclasses import dataclass
import math

from image_processing.operations.matrix import Matrix, finite_real, matrix, multiply

Point = tuple[float, float]
Vector = tuple[float, float, float]
Row = tuple[float, float, float, float]
Camera = tuple[Row, Row, Row]
_TOL = 1e-12


@dataclass(frozen=True)
class Sensor:
    """Rejilla de columnas × filas sobre un área física en milímetros."""

    columns: int
    rows: int
    width: float
    height: float

    def __post_init__(self) -> None:
        for count in (self.columns, self.rows):
            if type(count) is not int:
                raise TypeError("El número de píxeles debe ser entero.")
            if count < 1:
                raise ValueError("El sensor requiere al menos un píxel por eje.")
        for size in (self.width, self.height):
            if finite_real(size) <= 0:
                raise ValueError("El tamaño del sensor debe ser positivo.")

    @property
    def pitch(self) -> Point:
        """Ancho y alto de un píxel en milímetros."""
        return self.width / self.columns, self.height / self.rows

    @property
    def center(self) -> Point:
        """Centro geométrico cuando los centros de píxel son enteros."""
        return (self.columns - 1) / 2, (self.rows - 1) / 2


@dataclass(frozen=True)
class Projection:
    """Imagen homogénea, píxel continuo y profundidad con signo.

    ``pixel`` es None si la imagen está en el infinito. ``depth`` es None para
    una dirección o si el bloque izquierdo de la cámara es singular.
    """

    homogeneous: Vector
    pixel: Point | None
    depth: float | None


def _reals(values: Iterable[float], size: int, name: str) -> tuple[float, ...]:
    try:
        result = tuple(map(finite_real, values))
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{name} requiere {size} números reales finitos.") from exc
    if len(result) != size:
        raise ValueError(f"{name} requiere {size} números reales finitos.")
    return result


def _sum(terms: Iterable[float]) -> float:
    """Suma y anula el resto que queda por debajo de la precisión relativa."""
    terms = tuple(terms)
    if not all(map(math.isfinite, terms)):
        raise ValueError("La proyección excede la precisión disponible.")
    total = math.fsum(terms)
    return 0.0 if abs(total) <= _TOL * max(map(abs, terms)) else total


def pinhole(focal: float, point: Iterable[float]) -> Point | None:
    """Proyecta (X, Y, Z) en el plano Z = f. Sin imagen finita en Z = 0."""
    focal = finite_real(focal)
    if focal <= 0:
        raise ValueError("La focal debe ser positiva.")
    x, y, z = _reals(point, 3, "El punto")
    if z == 0:
        return None
    u, v = focal * (x / z), focal * (y / z)
    if not math.isfinite(u) or not math.isfinite(v):
        raise ValueError("La proyección excede la precisión disponible.")
    return u, v


def intrinsics(
    focal: float, sensor: Sensor, principal: Point | None = None, skew: float = 0,
) -> Matrix:
    """Matriz K en píxeles, con focal en milímetros y punto principal en píxeles."""
    focal = finite_real(focal)
    if focal <= 0:
        raise ValueError("La focal debe ser positiva.")
    cx, cy = _reals(sensor.center if principal is None else principal, 2,
                    "El punto principal")
    px, py = sensor.pitch
    return matrix(((focal / px, skew, cx), (0, focal / py, cy), (0, 0, 1)))


def pixel_index(sensor: Sensor, pixel: Point) -> tuple[int, int] | None:
    """Columna y fila del fotosensor que recibe la posición continua.

    La celda i cubre [i − 0,5, i + 0,5). Fuera del sensor devuelve None.
    """
    x, y = _reals(pixel, 2, "El píxel")
    if not (-0.5 <= x < sensor.columns - 0.5 and -0.5 <= y < sensor.rows - 0.5):
        return None
    return math.floor(x + 0.5), math.floor(y + 0.5)


def camera_matrix(rows: Iterable[Iterable[float]]) -> Camera:
    """Copia una matriz de 3 × 4 no nula, conservando la escala."""
    try:
        first, second, third = (_reals(row, 4, "Cada fila") for row in rows)
    except (TypeError, ValueError) as exc:
        raise ValueError("Se requiere una matriz de 3 × 4 con valores finitos.") from exc
    if not any(first + second + third):
        raise ValueError("La matriz de cámara no puede ser nula.")
    return first, second, third


def compose(k: Matrix, rotation: Matrix, center: Iterable[float]) -> Camera:
    """Construye P = K R [I | −C] con C en coordenadas del mundo."""
    k, r = matrix(k), matrix(rotation)
    c = _reals(center, 3, "El centro")
    for i in range(3):
        for j in range(3):
            product = math.fsum(a * b for a, b in zip(r[i], r[j]))
            if abs(product - (i == j)) > 1e-9:
                raise ValueError("La rotación debe ser ortogonal.")
    if _determinant(r) <= 0:
        raise ValueError("La rotación no puede incluir una reflexión.")
    return camera_matrix(
        (*row, -_sum(a * b for a, b in zip(row, c))) for row in multiply(k, r)
    )


def _determinant(m: Iterable[Iterable[float]]) -> float:
    (a, b, c), (d, e, f), (g, h, i) = m
    return _sum((a * e * i, b * f * g, c * d * h, -c * e * g, -b * d * i, -a * f * h))


def _scaled(camera: Camera) -> Camera:
    """Ajusta la escala común de P, que no cambia la imagen.

    Una potencia de dos evita desbordar los productos sin redondear.
    """
    p = camera_matrix(camera)
    exponent = math.frexp(max(abs(a) for row in p for a in row))[1]
    first, second, third = (tuple(math.ldexp(a, -exponent) for a in row) for row in p)
    return first, second, third


def principal_point(camera: Camera) -> Point | None:
    """Píxel M m₃ del eje óptico. None si el plano principal está en el infinito."""
    p = _scaled(camera)
    axis = p[2][:3]
    size = math.hypot(*axis)
    if not size:
        return None
    # La fila unitaria da w = ‖m₃‖ y evita perder m₃ al elevarla al cuadrado.
    x, y = (_sum(a * b / size for a, b in zip(row, axis)) / size for row in p[:2])
    if not math.isfinite(x) or not math.isfinite(y):
        raise ValueError("El punto principal excede la precisión disponible.")
    return x, y


def principal_axis(camera: Camera) -> Vector | None:
    """Dirección unitaria det(M) m₃ hacia la escena. None si M es singular."""
    p = _scaled(camera)
    determinant = _determinant(row[:3] for row in p)
    if not determinant:
        return None
    size = math.copysign(math.hypot(*p[2][:3]), determinant)
    x, y, z = p[2][:3]
    return x / size, y / size, z / size


def project(camera: Camera, point: Iterable[float]) -> Projection:
    """Proyecta (X, Y, Z) o la columna homogénea (X, Y, Z, T).

    T = 0 describe una dirección, cuya imagen finita es su punto de fuga.
    """
    p = _scaled(camera)
    values = tuple(point)
    world = _reals(values if len(values) == 4 else (*values, 1.0), 4, "El punto")
    if not any(world):
        raise ValueError("La columna homogénea del punto no puede ser nula.")
    x, y, w = (_sum(a * b for a, b in zip(row, world)) for row in p)

    pixel = None
    if w:
        pixel = x / w, y / w
        if not all(map(math.isfinite, pixel)):
            raise ValueError("La proyección excede la precisión disponible.")
    depth = None
    determinant = _determinant(row[:3] for row in p)
    if world[3] and determinant:
        # El signo del determinante compensa el de la escala de P.
        depth = math.copysign(1.0, determinant) * w / (
            world[3] * math.hypot(*p[2][:3])
        )
    return Projection((x, y, w), pixel, depth)
