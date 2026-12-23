"""Comparación de reconstrucciones de la DCT."""

from image_processing.lab.compression import View, display
from image_processing.operations.compression import Cancel
from image_processing.operations.dct_compression import Prepared, compare, global_only


def render(prepared: Prepared, percent: int, figure: bool, *,
           cancelled: Cancel = None) -> tuple[View, ...]:
    if figure:
        results = (global_only(prepared, percent, cancelled=cancelled),)
    else:
        results = compare(prepared, percent, cancelled=cancelled)
    return tuple(display(prepared.original, result, cancelled) for result in results)
