"""Lectura de una imagen PPM de texto (P3) desde un flujo binario."""

from collections.abc import Callable, Iterator
from concurrent.futures import CancelledError

import numpy as np

_MAX_BYTES = 256 * 1024 * 1024
_BLOCK_SIZE = 64 * 1024
_MAX_TOKEN = 32
_COMMENT = ord("#")
_WHITESPACE = b" \t\n\r\v\f"


def _tokens(stream, cancelled: Callable[[], bool] | None) -> Iterator[bytes]:
    """Conserva solo el token en curso, incluso si un comentario ocupa varios bloques."""
    remaining = _MAX_BYTES
    token = bytearray()
    comment = False
    while True:
        if cancelled is not None and cancelled():
            raise CancelledError
        # Un byte de prueba permite distinguir el límite exacto de un exceso.
        block = bytes(stream.read(min(_BLOCK_SIZE, remaining + 1)))
        if not block:
            break
        if remaining == _MAX_BYTES and block[0] != ord("P"):
            raise ValueError("El archivo debe comenzar con P3.")
        remaining -= len(block)
        if remaining < 0:
            raise ValueError("El archivo PPM supera el límite de 256 MiB.")
        if not block.isascii():
            raise ValueError("PPM P3 requiere texto ASCII.")
        for byte in block:
            if comment:
                if byte in b"\r\n":
                    comment = False
            elif byte in _WHITESPACE or byte == _COMMENT:
                comment = byte == _COMMENT
                if token:
                    yield bytes(token)
                    token.clear()
            else:
                if len(token) == _MAX_TOKEN:
                    raise ValueError("Un campo PPM supera el límite de 32 bytes.")
                token.append(byte)
    if token:
        yield bytes(token)


def _number(tokens: Iterator[bytes]) -> int:
    token = next(tokens, None)
    if token is None:
        raise ValueError("La cabecera o los datos del PPM están incompletos.")
    if not token.isdigit():
        raise ValueError("Se esperaba un entero decimal sin signo en el PPM.")
    return int(token)


def read_p3(
    stream, *, max_pixels: int, cancelled: Callable[[], bool] | None = None
) -> np.ndarray:
    """Lee desde la posición inicial y devuelve una matriz RGB uint8 de alto × ancho × 3."""
    tokens = _tokens(stream, cancelled)
    if next(tokens, None) != b"P3":
        raise ValueError("El archivo debe comenzar con P3.")
    width = _number(tokens)
    height = _number(tokens)
    maximum = _number(tokens)
    if width == 0 or height == 0:
        raise ValueError("El ancho y el alto del PPM deben ser positivos.")
    if width * height > max_pixels:
        raise ValueError(f"La imagen supera el límite de {max_pixels} píxeles.")
    if not 1 <= maximum <= 65535:
        raise ValueError("El máximo del PPM debe estar entre 1 y 65535.")

    image = np.empty((height, width, 3), dtype=np.uint8)
    for y in range(height):
        for x in range(width):
            for channel in range(3):
                value = _number(tokens)
                if value > maximum:
                    raise ValueError("Una muestra supera el máximo declarado en el PPM.")
                # Redondeo al entero más cercano, con los medios hacia arriba.
                image[y, x, channel] = (255 * value + maximum // 2) // maximum
    if next(tokens, None) is not None:
        raise ValueError("Sobran datos después de la última tripleta RGB del PPM.")
    return image
