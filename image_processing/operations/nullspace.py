"""Vector singular derecho mínimo mediante rotaciones de Jacobi unilaterales."""

from collections.abc import Iterable
import math

from image_processing.operations.matrix import finite_real


def _rotate(x: list[float], y: list[float], c: float, s: float) -> None:
    for i, (a, b) in enumerate(zip(x, y)):
        x[i], y[i] = c * a - s * b, s * a + c * b


def _dot(x: list[float], y: list[float]) -> float:
    return math.fsum(a * b for a, b in zip(x, y))


def smallest_right_vector(
    rows: Iterable[Iterable[float]],
) -> tuple[tuple[float, ...], tuple[float, ...]]:
    """Devuelve v unitario que minimiza ‖Av‖ y un σ por columna, de mayor a menor."""
    try:
        data = [tuple(map(finite_real, row)) for row in rows]
    except TypeError as exc:
        raise ValueError("Se requieren filas de números reales.") from exc
    if not data or not data[0] or any(len(row) != len(data[0]) for row in data):
        raise ValueError("Se requiere una matriz rectangular no vacía.")
    scale = max(abs(a) for row in data for a in row) or 1.0
    columns = [[a / scale for a in col] for col in zip(*data)]
    n = len(columns)
    vectors = [[float(i == j) for i in range(n)] for j in range(n)]

    # Se conserva B = A V (salvo escala). Las columnas nulas a precisión
    # de máquina no necesitan más giros, incluso si A tiene menos filas.
    for _ in range(100):
        changed = False
        for p, x in enumerate(columns):
            for q in range(p + 1, n):
                y = columns[q]
                a, b = _dot(x, x), _dot(y, y)
                if min(a, b) <= 1e-30:
                    continue
                cross = _dot(x, y)
                if abs(cross) <= 1e-14 * math.sqrt(a * b):
                    continue
                tau = (b - a) / (2 * cross)
                t = math.copysign(1.0, tau) / (abs(tau) + math.hypot(1, tau))
                c = 1 / math.hypot(1, t)
                _rotate(x, y, c, t * c)
                _rotate(vectors[p], vectors[q], c, t * c)
                changed = True
        if not changed:
            break
    else:
        raise ValueError("La descomposición de Jacobi no convergió.")

    norms = [math.sqrt(_dot(col, col)) for col in columns]
    smallest = norms.index(min(norms))
    values = tuple(finite_real(k * scale) for k in sorted(norms, reverse=True))
    return tuple(vectors[smallest]), values
