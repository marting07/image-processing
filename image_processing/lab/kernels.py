"""Núcleos para comparar la orientación y la respuesta a un impulso."""

from image_processing.operations.convolution import Kernel
from image_processing.operations.neighborhood import normalization, weights


def _separable(kind):
    vector = weights(kind, 3)
    matrix = tuple(tuple(y * x for x in vector) for y in vector)
    return Kernel(matrix, normalization(vector))


METHODS = {"convolution": "Convolución", "correlation": "Correlación"}
RELIEF = Kernel(((-1, -1, 0), (-1, 0, 1), (0, 1, 1)), offset=128)
PRESETS = {
    "Relieve": RELIEF,
    "Asimétrico": Kernel(((1, 2, 3), (4, 5, 6), (7, 8, 9)), divisor=45),
    "Identidad": Kernel(((0, 0, 0), (0, 1, 0), (0, 0, 0))),
    "Media": _separable("mean"),
    "Binomial": _separable("binomial"),
    "Enfoque": Kernel(((0, -1, 0), (-1, 5, -1), (0, -1, 0))),
    "Sobel X": Kernel(((-1, 0, 1), (-2, 0, 2), (-1, 0, 1)), 4, 128),
    "Sobel Y": Kernel(((-1, -2, -1), (0, 0, 0), (1, 2, 1)), 4, 128),
}


def kernel_name(kernel):
    return next((name for name, preset in PRESETS.items() if kernel == preset), "Personalizado")
