"""Núcleos 1D para convolución con paso de una muestra y origen central."""

from math import exp, isfinite, pi, sqrt

Kernel = tuple[float, ...]


def _order(order: int) -> None:
    if type(order) is not int:
        raise TypeError("El orden debe ser entero.")
    if not 0 <= order <= 6:
        raise ValueError("El orden debe estar entre 0 y 6.")


def _support(radius: int, sigma: float) -> range:
    if type(radius) is not int or type(sigma) not in (int, float):
        raise TypeError("Se requieren un radio entero y una desviación real.")
    if not 1 <= radius <= 8 or not 0.6 <= sigma <= 3.0:
        raise ValueError("Se requiere radio de 1 a 8 y sigma de 0.6 a 3.")
    return range(-radius, radius + 1)


def _pascal(order: int, sign: float) -> Kernel:
    """Convoluciona sucesivamente con (1, signo)."""
    row = [1.0]
    for _ in range(order):
        row.append(0.0)
        for i in range(len(row) - 1, 0, -1):
            row[i] += sign * row[i - 1]
    return tuple(row)


def repeated_difference(order: int) -> Kernel:
    """Diferencia hacia atrás repetida, con origen en el primer coeficiente."""
    _order(order)
    return _pascal(order, -1.0)


def difference_kernel(order: int) -> Kernel:
    """Diferencias centradas con índices −1, 0, 1."""
    _order(order)
    if order == 1:
        return (0.5, 0.0, -0.5)
    if order == 2:
        return repeated_difference(2)
    raise ValueError("La diferencia centrada admite órdenes 1 y 2.")


def hermite(order: int, z: float) -> float:
    """Polinomio de Hermite probabilista He_n(z)."""
    _order(order)
    if type(z) not in (int, float):
        raise TypeError("El argumento debe ser real.")
    if not isfinite(z):
        raise ValueError("El argumento debe ser finito.")
    previous, current = 0.0, 1.0
    for n in range(order):
        previous, current = current, z * current - n * previous
    return current


def gaussian_samples(order: int, radius: int, sigma: float) -> Kernel:
    """Muestras de la derivada continua, sin compensar el truncamiento."""
    _order(order)
    offsets = _support(radius, sigma)
    scale = (-1 / sigma) ** order / (sqrt(2 * pi) * sigma)
    samples = []
    for k in offsets:
        z = k / sigma
        samples.append(scale * hermite(order, z) * exp(-0.5 * z * z))
    return tuple(samples)


def _mass(kernel: Kernel) -> float:
    total = 0.0
    for weight in kernel:
        total += weight
    return total


def smooth_kernel(kind: str, radius: int, sigma: float = 1.0) -> Kernel:
    """Suavizador par de suma unitaria sobre 2r + 1 muestras."""
    offsets = _support(radius, sigma)
    if not isinstance(kind, str):
        raise TypeError("El nombre del suavizador debe ser texto.")
    if kind == "box":
        return (1.0 / len(offsets),) * len(offsets)
    if kind == "binomial":
        weights = _pascal(2 * radius, 1.0)
    elif kind == "gaussian":
        weights = gaussian_samples(0, radius, sigma)
    else:
        raise ValueError("Suavizador desconocido.")
    total = _mass(weights)
    return tuple(weight / total for weight in weights)


def gaussian_derivative(order: int, radius: int, sigma: float) -> Kernel:
    """Ajusta momentos de órdenes 0, 1 y 2. Conserva 3 a 6 para inspección."""
    _order(order)
    if order == 0:
        return smooth_kernel("gaussian", radius, sigma)
    samples = gaussian_samples(order, radius, sigma)
    if order > 2:
        return samples
    if order == 2:
        # Distribuir el residuo según G conserva la paridad y evita un
        # momento nulo cuando G'' se anula en ambos extremos (r = σ = 1).
        residual = _mass(samples)
        smooth = smooth_kernel("gaussian", radius, sigma)
        samples = tuple(d - residual * g for d, g in zip(samples, smooth))
    moment = 0.0
    for k, weight in enumerate(samples, start=-radius):
        moment += (-k) ** order * weight
    scale = order / moment
    return tuple(scale * weight for weight in samples)
