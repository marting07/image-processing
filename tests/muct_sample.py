"""Corpus de dibujos con los nombres y el formato de MUCT."""

from pathlib import Path

import numpy as np

from image_processing.adapters.images import to_qimage
from image_processing.adapters.muct import COLUMNS, FACTOR, HEIGHT, MARKS, POINTS, WIDTH
from image_processing.lab.face_verification import album
from image_processing.lab.faces import SIDE


# Esquina del dibujo dentro de la foto reducida.
LEFT, TOP = 16, 30


def write_sample(folder, count=6, shots=2):
    """Escribe count personas con shots fotos ampliadas y devuelve los dibujos."""
    photos = album(77, count, shots, .3, 3)
    folder = Path(folder)
    (folder / "jpg").mkdir()
    (folder / "muct-landmarks").mkdir()
    rows = [",".join(["name", "tag", *(f"{axis}{i:02}" for i in range(76) for axis in "xy")])]
    for place, photo in enumerate(photos):
        name = f"i{photo.person:03}{'qrs'[place % shots]}a-fn"
        whole = np.full((HEIGHT, WIDTH), 90, dtype=np.uint8)
        whole[TOP * FACTOR:(TOP + SIDE) * FACTOR, LEFT * FACTOR:(LEFT + SIDE) * FACTOR] = \
            photo.plane.repeat(FACTOR, axis=0).repeat(FACTOR, axis=1)
        to_qimage(whole).save(str(folder / "jpg" / f"{name}.jpg"), quality=95)
        values = ["1"] * (COLUMNS - 2)
        for index, (x, y) in zip(POINTS, photo.points):
            values[2 * index] = f"{(x + LEFT + .5) * FACTOR - .5:.3f}"
            values[2 * index + 1] = f"{(y + TOP + .5) * FACTOR - .5:.3f}"
        # Un espejo sin foto y otra cámara, que el lector debe ignorar.
        for other in (name, "ir" + name[1:], name[:5] + "b" + name[6:]):
            rows.append(",".join([other, "0000", *values]))
    (folder / "muct-landmarks" / MARKS).write_text("\n".join(rows) + "\n", encoding="ascii")
    return photos
