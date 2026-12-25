"""Lectura de las fotos de una panorámica, giradas según la cámara y reducidas."""

from concurrent.futures import CancelledError
from math import ceil
from pathlib import Path

import numpy as np
from PyQt6.QtGui import QImageIOHandler, QImageReader

from image_processing.adapters.images import read_image
from image_processing.operations.geometry import round_sample

MAX_PHOTOS = 7
# Muestras por eje que se promedian como máximo en cada píxel de salida.
TAPS = 4


def upright(image: np.ndarray, transformation) -> np.ndarray:
    """Aplica la orientación que guarda la cámara. Solo reordena los píxeles."""
    kind = QImageIOHandler.Transformation
    bits = transformation.value
    if bits & kind.TransformationMirror.value:
        image = image[:, ::-1]
    if bits & kind.TransformationFlip.value:
        image = image[::-1]
    if bits & kind.TransformationRotate90.value:
        # Un cuarto de vuelta horario. La última fila pasa a ser la primera columna.
        image = image[::-1].swapaxes(0, 1)
    return np.ascontiguousarray(image)


def reduce(image: np.ndarray, side: int, *, cancelled=None) -> np.ndarray:
    """Lleva el lado mayor a side con el promedio de cada celda. No amplía."""
    height, width = image.shape[:2]
    scale = max(height, width) / side
    if scale <= 1:
        return image.copy()
    rows, columns = max(1, round(height / scale)), max(1, round(width / scale))
    taps = min(TAPS, ceil(scale))

    def places(count, length):
        """Centros de taps partes iguales de cada celda."""
        return [[int((i + (t + .5) / taps) * length / count) for t in range(taps)]
                for i in range(count)]

    xs, ys = places(columns, width), places(rows, height)
    output = np.empty((rows, columns, *image.shape[2:]), dtype=np.uint8)
    area = taps * taps
    for y, lines in enumerate(ys):
        if cancelled is not None and cancelled():
            raise CancelledError
        source = [image[line].tolist() for line in lines]
        for x, places_x in enumerate(xs):
            if image.ndim == 2:
                output[y, x] = round_sample(sum(row[i] for row in source for i in places_x) / area)
                continue
            red = green = blue = 0
            for row in source:
                for i in places_x:
                    r, g, b = row[i]
                    red += r
                    green += g
                    blue += b
            output[y, x] = [round_sample(v / area) for v in (red, green, blue)]
    return output


def read_photos(paths, side: int, *, cancelled=None) -> tuple[np.ndarray, ...]:
    """Lee de 2 a 7 fotos del mismo tamaño en el orden recibido."""
    if not 2 <= len(paths) <= MAX_PHOTOS:
        raise ValueError(f"Elige entre 2 y {MAX_PHOTOS} fotos.")
    photos, size = [], None
    for path in paths:
        name = Path(path).name
        try:
            image = read_image(path, cancelled=cancelled)
        except ValueError as error:
            raise ValueError(f"{name}: {error}") from error
        image = upright(image, QImageReader(path).transformation())
        if size is None:
            size = image.shape[:2]
        elif size != image.shape[:2]:
            raise ValueError(f"{name} mide {image.shape[1]} × {image.shape[0]}. La primera foto mide "
                             f"{size[1]} × {size[0]} y todas deben tener el mismo ancho y alto.")
        photos.append(reduce(image, side, cancelled=cancelled))
    return tuple(photos)
