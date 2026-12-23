"""Sistemas discretos sobre muestras reales en [0, N), con ceros fuera."""

from collections.abc import Callable
import math

from .matrix import finite_real

Signal = tuple[float, ...]
Matrix = tuple[Signal, ...]


def _signal(x: Signal) -> Signal:
    values = tuple(finite_real(value) for value in x)
    if not values:
        raise ValueError("Se requiere al menos una muestra.")
    return values


def _integer(value: int) -> None:
    if isinstance(value, bool) or not isinstance(value, int):
        raise TypeError("El índice o desplazamiento debe ser entero.")


def shift(x: Signal, delay: int = 1) -> Signal:
    """D_d x[n] = x[n-d]. Un valor negativo anticipa la entrada."""
    _integer(delay)
    x = _signal(x)
    return tuple(x[n - delay] if 0 <= n - delay < len(x) else 0.0
                 for n in range(len(x)))


def shift_paths(
    operator: Callable[[Signal], Signal], x: Signal, delay: int = 1
) -> tuple[Signal, Signal]:
    """Compara T(Dx) con D(Tx) en la misma ventana."""
    x = _signal(x)
    before = _signal(operator(shift(x, delay)))
    after = shift(operator(x), delay)
    if len(before) != len(x) or len(after) != len(x):
        raise ValueError("El operador debe conservar la longitud.")
    return before, after


def gain(x: Signal, factor: float) -> Signal:
    factor = finite_real(factor)
    return tuple(finite_real(factor * value) for value in _signal(x))


def threshold(x: Signal, level: float) -> Signal:
    level = finite_real(level)
    return tuple(1.0 if value >= level else 0.0 for value in _signal(x))


def clip(x: Signal, low: float, high: float) -> Signal:
    low, high = finite_real(low), finite_real(high)
    if low > high:
        raise ValueError("El límite inferior supera al superior.")
    return tuple(min(high, max(low, value)) for value in _signal(x))


def difference(x: Signal) -> Signal:
    """Primera diferencia hacia atrás con x[-1] = 0."""
    x = _signal(x)
    return (x[0],) + tuple(finite_real(x[n] - x[n - 1]) for n in range(1, len(x)))


def accumulate(x: Signal, start: int = 0) -> Signal:
    """Suma de start a n, con cero si n < start."""
    _integer(start)
    x = _signal(x)
    if not 0 <= start <= len(x):
        raise ValueError("El inicio debe estar entre cero y la longitud.")
    total = 0.0
    result = [0.0] * start
    for n in range(start, len(x)):
        total = finite_real(total + x[n])
        result.append(total)
    return tuple(result)


def moving_sum(x: Signal, lag: int = 1) -> Signal:
    """Suma de n-lag a n, incluidos ambos extremos."""
    _integer(lag)
    if lag < 0:
        raise ValueError("El número de muestras anteriores debe ser no negativo.")
    x = _signal(x)
    result = []
    for n in range(len(x)):
        total = 0.0
        for k in range(max(0, n - lag), n + 1):
            total += x[k]
        result.append(finite_real(total))
    return tuple(result)


def recurrence(x: Signal, initial: float = 0.0) -> Signal:
    """y[n] = x[n] + y[n-1]/4, con y[-1] = initial."""
    state = finite_real(initial)
    result = []
    for value in _signal(x):
        state = finite_real(value + state / 4)
        result.append(state)
    return tuple(result)


def geometric_sum(x: Signal, initial: float = 0.0) -> Signal:
    """Expansión independiente de la recurrencia para ejemplos pequeños."""
    x = _signal(x)
    initial = finite_real(initial)
    result = []
    for n in range(len(x)):
        total = math.ldexp(initial, -2 * (n + 1))
        for k in range(n + 1):
            total += math.ldexp(x[n - k], -2 * k)
        result.append(finite_real(total))
    return tuple(result)


def _square(matrix: Matrix) -> Matrix:
    rows = tuple(_signal(row) for row in matrix)
    if not rows or any(len(row) != len(rows) for row in rows):
        raise ValueError("Se requiere una matriz cuadrada no vacía.")
    return rows


def apply_matrix(matrix: Matrix, x: Signal) -> Signal:
    rows = _square(matrix)
    x = _signal(x)
    if len(rows) != len(x):
        raise ValueError("La dimensión de la matriz debe coincidir con la señal.")
    result = []
    for row in rows:
        total = 0.0
        for coefficient, value in zip(row, x):
            total += coefficient * value
        result.append(finite_real(total))
    return tuple(result)


def commutes(matrix: Matrix, delay: int = 1) -> bool:
    """Verifica AD = DA por índices, sin construir la matriz D."""
    _integer(delay)
    rows = _square(matrix)
    size = len(rows)
    for i in range(size):
        for j in range(size):
            ad = rows[i][j + delay] if 0 <= j + delay < size else 0.0
            da = rows[i - delay][j] if 0 <= i - delay < size else 0.0
            if ad != da:
                return False
    return True
