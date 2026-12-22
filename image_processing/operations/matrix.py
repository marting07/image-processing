"""Álgebra escalar de transformaciones homogéneas sobre columnas (x, y, 1)."""

from collections.abc import Iterable
import math
from numbers import Real

Row = tuple[float, float, float]
Matrix = tuple[Row, Row, Row]
IDENTITY: Matrix = ((1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0))
_TOL = 1e-12


def finite_real(value: float) -> float:
    if isinstance(value, bool) or not isinstance(value, Real):
        raise TypeError("Se esperaba un número real.")
    try:
        result = float(value)
    except OverflowError as exc:
        raise ValueError("El número excede la precisión disponible.") from exc
    if not math.isfinite(result):
        raise ValueError("Se esperaba un número finito.")
    return result


def matrix(rows: Iterable[Iterable[float]]) -> Matrix:
    """Copia tres filas de tres reales finitos, conservando la escala."""
    def row(values: Iterable[float]) -> Row:
        x, y, z = values
        return finite_real(x), finite_real(y), finite_real(z)

    try:
        first, second, third = map(row, rows)
        return first, second, third
    except ValueError as exc:
        raise ValueError("Se requiere una matriz de 3 × 3 con valores finitos.") from exc


def multiply(a: Matrix, b: Matrix) -> Matrix:
    """Compone A B, que aplica B primero."""
    a, b = matrix(a), matrix(b)
    return matrix(
        (x * b[0][j] + y * b[1][j] + z * b[2][j] for j in range(3))
        for x, y, z in a
    )


def inverse(h: Matrix) -> Matrix:
    """Calcula la adjunta dividida por el determinante."""
    h = matrix(h)
    # Una potencia de dos evita desbordar los productos por escala global
    # sin introducir errores de redondeo en las traslaciones enteras.
    largest = max(abs(value) for row in h for value in row)
    exponent = math.frexp(largest)[1]
    a, b, c, d, e, f, g, i, j = (
        math.ldexp(value, -exponent) for row in h for value in row
    )
    terms = (a * e * j, b * f * g, c * d * i, -c * e * g, -b * d * j, -a * f * i)
    determinant = math.fsum(terms)
    if abs(determinant) <= _TOL * sum(abs(term) for term in terms):
        raise ValueError("La transformación es singular o numéricamente inestable.")
    adjugate = (
        (e * j - f * i, c * i - b * j, b * f - c * e),
        (f * g - d * j, a * j - c * g, c * d - a * f),
        (d * i - e * g, b * g - a * i, a * e - b * d),
    )
    try:
        return matrix(
            (math.ldexp(value / determinant, -exponent) for value in row)
            for row in adjugate
        )
    except OverflowError as exc:
        raise ValueError("La inversa excede la precisión disponible.") from exc


def project(h: Matrix, x: float, y: float) -> tuple[float, float] | None:
    """Proyecta con una matriz ya validada. En el horizonte devuelve None."""
    (a, b, c), (d, e, f), (g, i, j) = h
    gx, iy = g * x, i * y
    w = gx + iy + j
    if not math.isfinite(w) or abs(w) <= _TOL * max(abs(gx), abs(iy), abs(j)):
        return None
    u = (a * x + b * y + c) / w
    v = (d * x + e * y + f) / w
    if not math.isfinite(u) or not math.isfinite(v):
        return None
    return u, v


def _translation(x: float, y: float) -> Matrix:
    return ((1.0, 0.0, x), (0.0, 1.0, y), IDENTITY[2])


def _shear(degrees: float) -> float:
    degrees = math.remainder(finite_real(degrees), 180)
    if abs(degrees) == 90:
        raise ValueError("La cizalla no está definida a 90° ni a sus equivalentes.")
    return math.tan(math.radians(degrees))


def affine(
    width: int, height: int, *, tx: float = 0, ty: float = 0,
    sx: float = 1, sy: float = 1, angle: float = 0,
    shear_x: float = 0, shear_y: float = 0, centered: bool = True,
) -> Matrix:
    """Aplica cizalla, escala, giro horario en grados y traslación."""
    if type(width) is not int or type(height) is not int or type(centered) is not bool:
        raise TypeError("Las dimensiones deben ser enteras y centered debe ser booleano.")
    if width < 1 or height < 1:
        raise ValueError("Las dimensiones deben ser positivas.")
    cx, cy = ((finite_real(width - 1) / 2, finite_real(height - 1) / 2)
              if centered else (0.0, 0.0))
    angle = math.remainder(finite_real(angle), 360)
    if angle % 90 == 0:
        cos, sin = ((1, 0), (0, 1), (-1, 0), (0, -1))[int(angle / 90)]
    else:
        cos, sin = math.cos(math.radians(angle)), math.sin(math.radians(angle))

    shear = ((1, _shear(shear_x), 0), (_shear(shear_y), 1, 0), IDENTITY[2])
    inverse(shear)
    scale = ((finite_real(sx), 0, 0), (0, finite_real(sy), 0), IDENTITY[2])
    rotation = ((cos, -sin, 0), (sin, cos, 0), IDENTITY[2])
    linear = multiply(rotation, multiply(scale, shear))
    shift = _translation(finite_real(tx) + cx, finite_real(ty) + cy)
    result = multiply(shift, multiply(linear, _translation(-cx, -cy)))
    inverse(result)
    return result
