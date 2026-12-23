"""Validación de los escalares de muestreo e interpolación."""

from math import isfinite
from numbers import Real


def finite_real(value: float, name: str = "El valor", *, positive: bool = False) -> float:
    if type(value) is not float and (isinstance(value, bool) or not isinstance(value, Real)):
        raise TypeError(f"{name} debe ser real.")
    value = float(value)
    if not isfinite(value) or (positive and value <= 0):
        raise ValueError(f"{name} fuera de dominio.")
    return value
