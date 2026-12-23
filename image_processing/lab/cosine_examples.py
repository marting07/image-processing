"""Ejemplos acotados de coseno para inspección interactiva."""

import numpy as np

from image_processing.lab.signal_study import Graph, Study
from image_processing.operations.dct import dct, even_extension, odd_cosine
from image_processing.operations.dct_noise import denoise
from image_processing.operations.dct_planes import dct2d, direct2d, passes
from image_processing.operations.fourier import transform1d


def _error(a, b):
    return max(abs(x - y) for x, y in zip(a, b, strict=True))


def profile(plane, x, y, kind):
    width = plane.shape[1]
    size = min(64, width)
    first = min(max(0, x - size // 2), width - size)
    values = tuple(float(v) for v in plane[y, first:first + size])
    coefficients = dct(values, kind)
    restored = dct(coefficients, kind, inverse=True)
    axis = tuple(range(size))
    inverse = ("I", "III", "II", "IV")[kind - 1]
    return first, Study(
        Graph(axis, ("Original", "Recuperada"), (values, restored)),
        Graph(axis, ("Coeficiente",), (coefficients,), "k"),
        f"Fila {y} · Columnas {first} a {first + size - 1}",
        f"Inversa con DCT-{inverse} · N = {size}\nError máximo  {_error(values, restored):.3e}",
    )


def odd():
    values = (1, 2, 3, 4)
    extension = even_extension(values)
    spectrum = transform1d(extension)
    coefficients = odd_cosine(values)
    restored = odd_cosine(coefficients, inverse=True)
    axis = tuple(range(4))
    return extension, spectrum, Study(
        Graph(axis, ("Original", "Recuperada"), (values, restored)),
        Graph(axis, ("Coseno", "DFT real"), (coefficients, tuple(z.real for z in spectrum[:4])), "k"),
        "La extensión par de cuatro muestras tiene periodo 7. Los cuatro primeros términos "
        "de su DFT coinciden con la suma de cosenos de (6.28).",
        f"Error máximo frente a DFT  {_error(coefficients, spectrum[:4]):.3e}\n"
        f"Error de la inversa (6.29)  {_error(values, restored):.3e}",
    )


def noise(keep):
    data = denoise(keep)
    axis = tuple(range(64))
    return Study(
        Graph(axis, ("Limpia", "Ruidosa", "Salida"), (data.clean, data.noisy, data.restored)),
        Graph(axis, ("DCT-II", "Filtrada"), (data.spectrum, data.masked), "k"),
        "Seno de 0,5 rad/muestra con ruido gaussiano (σ = 0,3, semilla 623). "
        "Se conservan los primeros coeficientes desde la continua.",
        f"RMSE respecto al seno limpio\nAntes  {data.before:.6f}     Después  {data.after:.6f}",
    )


def rectangular(columns_first):
    plane = np.array([[1 + 5*y + x for x in range(5)] for y in range(3)], dtype=np.uint8)
    middle, result = passes(plane, columns_first=columns_first)
    reference = direct2d(plane)
    restored = dct2d(result, inverse=True)
    difference = _error(map(float, result.flat), map(float, reference.flat))
    reconstruction = _error(map(float, plane.flat), map(float, restored.flat))
    return (plane, middle, result), difference, reconstruction
