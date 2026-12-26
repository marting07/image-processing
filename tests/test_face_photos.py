"""Lectura de MUCT y verificación con fotos, probadas con dibujos en el mismo formato."""

from concurrent.futures import CancelledError
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import numpy as np

from image_processing.adapters import muct
from image_processing.lab import face_photos as lab
from image_processing.lab.face_verification import compare, totals
from image_processing.lab.faces import SIDE, Photo
from tests.muct_sample import LEFT, TOP, write_sample


class ReaderTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.holder = TemporaryDirectory()
        cls.addClassCleanup(cls.holder.cleanup)
        cls.drawn = write_sample(cls.holder.name)
        cls.people = muct.read_people(cls.holder.name, 6)

    def test_photos_and_points_match_the_drawings(self):
        self.assertEqual([len(p) for p in self.people], [2] * 6)
        for photo, drawn in zip((p for person in self.people for p in person), self.drawn):
            self.assertEqual((photo.person, photo.plane.shape), (drawn.person, (128, 96)))
            np.testing.assert_allclose(photo.points, np.add(drawn.points, (LEFT, TOP)), atol=1e-3)
            face = photo.plane[TOP:TOP + SIDE, LEFT:LEFT + SIDE].astype(int)
            self.assertLess(np.abs(face - drawn.plane).mean(), 2)

    def test_pixel_centers_by_hand(self):
        # El centro de la primera celda de 5 × 5 está en (2, 2) y pasa a ser (0, 0).
        self.assertEqual([muct._shrunk(v) for v in (2, 7, 12)], [0, 1, 2])

    def test_mirrors_and_other_cameras_are_ignored(self):
        names = [name for _, name, _ in muct.read_marks(self.holder.name)]
        self.assertEqual(len(names), 12)
        self.assertTrue(all(name[0:2] != "ir" and name[5] == "a" for name in names))

    def test_people_are_spread_over_the_corpus(self):
        rows = [(who, f"{who}{shot}", ()) for who in range(10) for shot in range(1 + (who != 4))]
        self.assertEqual([p[0][0] for p in muct.choose(rows, 3)], [0, 3, 7])
        with self.assertRaises(ValueError):
            muct.choose(rows, 10)

    def test_damaged_or_missing_files(self):
        with TemporaryDirectory() as empty:
            with self.assertRaisesRegex(ValueError, "no contiene"):
                muct.read_people(empty, 4)
            head, good = (Path(self.holder.name) / "muct-landmarks" / muct.MARKS).read_text().splitlines()[:2]
            path = Path(empty) / muct.MARKS
            values = good.split(",")
            for index, bad in ((2 + 2 * 31, "0"), (3 + 2 * 66, "640"), (2 + 2 * 36, "nan"),
                               (2 + 2 * 36, "x")):
                changed = [*values]
                changed[index] = bad
                path.write_text(f"{head}\n{','.join(changed)}\n")
                with self.assertRaisesRegex(ValueError, "dañado"):
                    muct.read_marks(empty)
            path.write_text(f"{head}\n{good}\n{good.replace('qa', 'ra', 1)}\n")
            with self.assertRaisesRegex(ValueError, "las fotos"):
                muct.read_people(empty, 1)
        with self.assertRaises(CancelledError):
            muct.read_people(self.holder.name, 4, cancelled=lambda: True)

    def test_verification_keeps_people_apart(self):
        field = lab.arrange(self.people)
        self.assertFalse({p.person for p in field.validation} & {p.person for p in field.test})
        self.assertEqual((field.plane.shape, totals(field)), ((64, 768), (3, 12)))
        found = lab.detect(field, 0, 0, "plane", 2, 0)
        self.assertLess(found.estimates["mouth"].refused, .5)
        moved = lab.detect(field, 0, 4, "plane", 2, 0)
        # Mover la foto entera mueve también sus puntos, así que solo afecta a no alinear.
        self.assertEqual(moved.estimates["mouth"].vectors, found.estimates["mouth"].vectors)
        self.assertNotEqual(moved.estimates["fixed"].vectors, found.estimates["fixed"].vectors)
        nearest = compare(field, found.estimates["mouth"], 0)
        self.assertEqual([i for _, i in nearest.same], [1])
        # Los puntos medios caen dentro del recuadro mostrado.
        for x, y in field.fixed:
            self.assertTrue(0 < x - field.corner[0] < SIDE and 0 < y - field.corner[1] < SIDE)


class ArrangeTests(unittest.TestCase):
    def test_alternate_people_and_mean_points(self):
        plane = np.zeros((128, 96), dtype=np.uint8)

        def person(who):
            return tuple(Photo(who, plane, ((30 + who, 50), (50 + who, 50), (40 + who, 70)))
                         for _ in range(2))

        field = lab.arrange([person(i) for i in range(4)])
        self.assertEqual([p.person for p in field.test], [1, 1, 3, 3])
        # La validación tiene a las personas 0 y 2.
        self.assertEqual(field.fixed, ((31, 50), (51, 50), (41, 70)))
        self.assertEqual(field.corner, (9, 23))
        for people in ([person(0)] * 3, [person(0)[:1]] * 4):
            with self.assertRaises(ValueError):
                lab.arrange(people)


if __name__ == "__main__":
    unittest.main()
