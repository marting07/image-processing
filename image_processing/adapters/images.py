"""Decodificación y transferencia de píxeles entre Qt y NumPy."""

import numpy as np
from PyQt6.QtCore import QFile, QFileDevice, QIODevice
from PyQt6.QtGui import QImage, QImageIOHandler, QImageReader

from image_processing.adapters.ppm import read_p3
from image_processing.core.image import validate_image

IMAGE_FILTER = "Imágenes (*.png *.jpg *.jpeg *.ppm *.PNG *.JPG *.JPEG *.PPM)"
_MAX_PIXELS = 16_000_000
_GRAY = QImage.Format.Format_Grayscale8
_RGB = QImage.Format.Format_RGB888
_INVALID = "La imagen está dañada o incompleta."
_UNSUPPORTED = "Se admite PNG o JPEG estático de 8 bits en gris o RGB sin transparencia, o PPM P3 ASCII."


def _check_png(file: QFile) -> None:
    # Qt puede expandir paletas o leer solo el primer cuadro de un APNG.
    header = bytes(file.peek(26))
    if len(header) < 26 or header[8:16] != b"\x00\x00\x00\rIHDR":
        raise ValueError(_INVALID)
    if header[24] != 8 or header[25] not in (0, 2):
        raise ValueError(_UNSUPPORTED)
    offset = 8
    size = file.size()
    while offset + 12 <= size and file.seek(offset):
        chunk = bytes(file.read(8))
        if chunk[4:] in (b"acTL", b"tRNS"):
            raise ValueError(_UNSUPPORTED)
        if chunk[4:] == b"IEND":
            if chunk[:4] == bytes(4) and bytes(file.read(4)) == bytes.fromhex("ae426082"):
                return
            break
        offset += 12 + int.from_bytes(chunk[:4], "big")
    raise ValueError(_INVALID)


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


def _decode(file: QFile):
    """Imagen decodificada y la orientación que guardó la cámara."""
    signature = bytes(file.peek(8))
    if signature == b"\x89PNG\r\n\x1a\n":
        _check_png(file)
        codec = b"png"
    elif signature.startswith(b"\xff\xd8"):
        # El lector JPEG puede recuperar parcialmente una imagen truncada.
        if not file.seek(file.size() - 2) or bytes(file.read(2)) != b"\xff\xd9":
            raise ValueError(_INVALID)
        codec = b"jpeg"
    else:
        raise ValueError(_UNSUPPORTED)
    if not file.seek(0):
        raise ValueError(_INVALID)
    reader = QImageReader(file, codec)
    reader.setAutoDetectImageFormat(False)
    size = reader.size()
    if size.isEmpty():
        raise ValueError(_INVALID)
    if size.width() * size.height() > _MAX_PIXELS:
        raise ValueError("La imagen supera el límite de 16 megapíxeles.")
    decoded = reader.read()
    if decoded.isNull() or decoded.size() != size:
        raise ValueError(_INVALID)
    turn = reader.transformation()
    if decoded.format() == _GRAY:
        return decoded, turn
    if decoded.format() not in (_RGB, QImage.Format.Format_RGB32):
        raise ValueError(_UNSUPPORTED)
    # Quitar el byte de relleno de RGB32 y conservar el orden R, G, B.
    return decoded.convertToFormat(_RGB), turn


def read_image(path: str, *, cancelled=None) -> np.ndarray:
    """Lee un PNG, JPEG o PPM P3 local y devuelve una copia uint8 sin relleno de filas.

    Una foto se endereza según la orientación que guardó la cámara.
    """
    file = QFile(path)
    if not file.open(QIODevice.OpenModeFlag.ReadOnly):
        raise ValueError("No se pudo abrir el archivo de imagen.")
    try:
        if bytes(file.peek(2)) == b"P3":
            image = read_p3(file, max_pixels=_MAX_PIXELS, cancelled=cancelled)
            if file.error() != QFileDevice.FileError.NoError:
                raise ValueError(_INVALID)
            return image
        decoded, turn = _decode(file)
    finally:
        file.close()
    if decoded.isNull():
        raise ValueError("No hay memoria suficiente para copiar la imagen.")
    height, width = decoded.height(), decoded.width()
    gray = decoded.format() == _GRAY
    data = decoded.constBits()
    data.setsize(decoded.sizeInBytes())
    pixels = np.ndarray(
        (height, width) if gray else (height, width, 3),
        dtype=np.uint8,
        buffer=data,
        strides=(decoded.bytesPerLine(), 1) if gray else (decoded.bytesPerLine(), 3, 1),
    )
    return upright(pixels, turn).copy()


def to_qimage(image: np.ndarray) -> QImage:
    """Copia incluso vistas no contiguas a una imagen con memoria propia."""
    validate_image(image)
    height, width = image.shape[:2]
    pixels = image.tobytes(order="C")
    stride = width if image.ndim == 2 else width * 3
    fmt = _GRAY if image.ndim == 2 else _RGB
    result = QImage(pixels, width, height, stride, fmt).copy()
    if result.isNull():
        raise ValueError("No hay memoria suficiente para mostrar la imagen.")
    return result


def channel_image(plane: np.ndarray, channel: int, color: bool) -> QImage:
    """Usa el valor de cada muestra como índice de la paleta de presentación."""
    validate_image(plane)
    if plane.ndim != 2 or channel not in (0, 1, 2):
        raise ValueError("Se necesita un plano de intensidad y un canal R, G o B.")
    if not color:
        return to_qimage(plane)
    height, width = plane.shape
    pixels = plane.tobytes(order="C")
    result = QImage(pixels, width, height, width, QImage.Format.Format_Indexed8).copy()
    if result.isNull():
        raise ValueError("No hay memoria suficiente para mostrar el canal.")
    # Entradas opacas en orden ARGB. Solo se enciende el componente elegido.
    shift = (16, 8, 0)[channel]
    result.setColorTable([0xFF000000 | (v << shift) for v in range(256)])
    return result
