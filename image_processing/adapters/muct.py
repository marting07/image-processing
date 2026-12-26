"""Lectura local del corpus MUCT. Las fotos se quedan en la carpeta que elige el usuario."""

import csv
import re
from concurrent.futures import CancelledError
from itertools import groupby
from pathlib import Path

from image_processing.adapters.images import read_image
from image_processing.adapters.photos import reduce
from image_processing.operations.color import to_grayscale
from image_processing.lab.faces import Photo


MARKS = "muct76-opencv.csv"
# Persona, iluminación, cámara frontal, sexo y gafas. Las filas «ir…» son espejos sin foto.
NAME = re.compile(r"i(\d{3})[q-z]a-[a-z][a-z0-9]")
COLUMNS = 2 + 2 * 76
# Pupilas y centro de la boca entre los 76 puntos.
POINTS = 31, 36, 66
WIDTH, HEIGHT = 480, 640
# Cada píxel reducido promedia una celda de 5 × 5. Los ojos quedan a unos 18 píxeles.
FACTOR = 5


def _find(folder: Path, name: str) -> Path | None:
    """Busca en la carpeta y en sus subcarpetas directas."""
    return next((p for p in (folder / name, *sorted(folder.glob(f"*/{name}"))) if p.is_file()), None)


def read_marks(folder) -> list[tuple[int, str, tuple[tuple[float, float], ...]]]:
    """(persona, nombre, puntos) de cada foto frontal, ordenadas por nombre."""
    path = _find(Path(folder), MARKS)
    if path is None:
        raise ValueError(f"La carpeta no contiene {MARKS}. Descarga los puntos marcados de MUCT.")
    rows = []
    try:
        with open(path, newline="", encoding="ascii") as file:
            lines = csv.reader(file)
            next(lines, None)
            for row in lines:
                found = NAME.fullmatch(row[0]) if row else None
                if found is None:
                    continue
                if len(row) != COLUMNS:
                    raise ValueError
                points = tuple((float(row[2 + 2 * i]), float(row[3 + 2 * i])) for i in POINTS)
                # Un punto sin marcar vale 0, 0. La comparación también descarta NaN.
                if not all(0 < x < WIDTH and 0 < y < HEIGHT for x, y in points):
                    raise ValueError
                rows.append((int(found[1]), row[0], points))
    except (ValueError, csv.Error) as error:
        raise ValueError(f"{MARKS} está dañado.") from error
    return sorted(rows, key=lambda row: row[1])


def _shrunk(value: float) -> float:
    """Coordenada en la foto reducida. El centro del píxel 0 está a medio píxel del borde."""
    return (value + .5) / FACTOR - .5


def choose(rows, count: int):
    """count personas repartidas por todo el corpus, con al menos dos fotos cada una."""
    people = [tuple(g) for _, g in groupby(rows, key=lambda row: row[0])]
    people = [p for p in people if len(p) > 1]
    if len(people) < count:
        raise ValueError(f"MUCT contiene {len(people)} personas con varias fotos y se piden {count}.")
    return [people[i * len(people) // count] for i in range(count)]


def read_people(folder, count: int, *, cancelled=None) -> tuple[tuple[Photo, ...], ...]:
    """Fotos en gris de 96 × 128 de cada persona, con los puntos en esas coordenadas."""
    people = choose(read_marks(folder), count)
    first = _find(Path(folder), people[0][0][1] + ".jpg")
    if first is None:
        raise ValueError("La carpeta no contiene las fotos de la cámara frontal de MUCT.")
    output = []
    for person in people:
        photos = []
        for who, name, points in person:
            if cancelled is not None and cancelled():
                raise CancelledError
            try:
                image = read_image(str(first.with_name(name + ".jpg")), cancelled=cancelled)
            except ValueError as error:
                raise ValueError(f"{name}.jpg: {error}") from error
            if image.shape[:2] != (HEIGHT, WIDTH):
                raise ValueError(f"{name}.jpg no mide {WIDTH} × {HEIGHT}.")
            plane = to_grayscale(reduce(image, HEIGHT // FACTOR, cancelled=cancelled))
            photos.append(Photo(who, plane, tuple((_shrunk(x), _shrunk(y)) for x, y in points)))
        output.append(tuple(photos))
    return tuple(output)
