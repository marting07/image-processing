"""Medidas de una figura, clase más cercana y separación de las muestras."""

from concurrent.futures import CancelledError
from math import pi, sqrt
import unittest

import numpy as np

from image_processing.lab import shape_recognition as lab
from image_processing.lab.segmentation import shapes
from image_processing.operations.components import connected_components
from image_processing.operations.nearest_class import confusion, distances, nearest, train
from image_processing.operations.shape_features import convex_hull, lattice_points, measure


def shape(rows):
    mask = np.array([[255 * int(v) for v in row] for row in rows], dtype=np.uint8)
    parts = connected_components(mask, 8)
    return measure(parts.labels, parts.regions[0])


class MeasureTests(unittest.TestCase):
    def test_rectangle_by_hand(self):
        found = shape(("00000", "01110", "01110", "00000"))
        self.assertEqual(found[:3], (6, 2 / 3, 1))
        self.assertAlmostEqual(found.fill, 3 / pi)
        self.assertAlmostEqual(found.elongation, 2 / 3)
        self.assertEqual(found.solidity, 1)

    def test_notch_by_hand(self):
        # Una U de 5 píxeles. Su envolvente contiene 6.
        found = shape(("101", "111"))
        self.assertAlmostEqual(found.solidity, 5 / 6)
        self.assertAlmostEqual(found.extent, 5 / 6)

    def test_hull_and_pick(self):
        square = convex_hull([(x, y) for x in range(4) for y in range(3)])
        self.assertEqual(sorted(square), [(0, 0), (0, 2), (3, 0), (3, 2)])
        self.assertEqual(lattice_points(square), 12)
        self.assertEqual(lattice_points(convex_hull([(0, 0), (1, 1), (3, 3)])), 4)
        self.assertEqual(lattice_points([(2, 5)]), 1)

    def test_turn_keeps_only_three_measures(self):
        figure = np.zeros((40, 40), dtype=np.uint8)
        turned = figure.copy()
        for y in range(40):
            for x in range(40):
                dx, dy = x - 20, y - 20
                if abs(dx) <= 14 and abs(dy) <= 6:
                    figure[y, x] = 255
                if abs(dx + dy) <= 14 * sqrt(2) and abs(dx - dy) <= 6 * sqrt(2):
                    turned[y, x] = 255
        first, second = (measure(p.labels, p.regions[0])
                         for p in (connected_components(m, 8) for m in (figure, turned)))
        np.testing.assert_allclose(first[3:], second[3:], atol=.03)
        self.assertGreater(first.extent - second.extent, .3)


class NearestTests(unittest.TestCase):
    def test_hand_example(self):
        samples, kinds = [(1,), (3,), (7,), (9,)], [0, 0, 1, 1]
        model = train(samples, kinds, 2)
        self.assertEqual((model.means, model.deviations), ((5,), (1,)))
        self.assertEqual(model.centers, ((-3,), (3,)))
        self.assertEqual(distances(model, (4,)), (2, 4))
        self.assertAlmostEqual(train(samples, kinds, 2, False).deviations[0], sqrt(10))
        self.assertEqual(nearest((2, 4)), 0)
        self.assertEqual(nearest((3, 3)), 0)

    def test_the_unit_changes_the_class(self):
        # La segunda medida separa las clases y varía poco dentro de cada una.
        samples = [(0, 0), (10, .1), (4, 1), (14, 1.1)]
        kinds = [0, 0, 1, 1]
        for within, expected in ((True, 1), (False, 0)):
            model = train(samples, kinds, 2, within)
            self.assertEqual(nearest(distances(model, (-10, 1))), expected)

    def test_constant_measure_and_errors(self):
        self.assertEqual(train([(2, 1), (2, 3)], [0, 1], 2).deviations, (1, 1))
        with self.assertRaises(ValueError):
            train([(1,)], [0], 2)
        with self.assertRaises(ValueError):
            train([(1,)], [0, 1], 2)

    def test_confusion(self):
        self.assertEqual(confusion([0, 0, 1, 1], [0, 1, 1, None], 2), ((1, 1, 0), (0, 1, 1)))


class LabTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.field = lab.prepare(None, "gray", "figures", 10, 45, .3)

    def test_turn_defeats_the_box(self):
        found = lab.detect(self.field, 4)
        self.assertEqual(found.chosen, "invariant")
        self.assertGreater(found.estimates["invariant"].test, .95)
        self.assertLess(found.estimates["box"].test, .8)
        total = lab.detect(self.field, 4, False).estimates["invariant"]
        self.assertLess(total.validation, found.estimates["invariant"].validation)
        table = found.estimates["invariant"].table
        self.assertEqual([sum(row) for row in table], [12] * 6)
        self.assertAlmostEqual(sum(table[k][k] for k in range(6)) / 72,
                               found.estimates["invariant"].test)

    def test_without_turn_the_box_is_enough(self):
        field = lab.prepare(None, "gray", "figures", 0, 0, 0)
        found = lab.detect(field, 4)
        self.assertEqual(found.estimates["box"].test, 1)
        self.assertEqual(found.chosen, "box")

    def test_parts_do_not_share_figures(self):
        train_, validation, test = (self.field.sheets[p].plane.tobytes() for p in lab.PARTS)
        self.assertEqual(len({train_, validation, test}), 3)
        again = lab.make_sheet("test", 10, 45, .3)
        self.assertEqual(again.plane.tobytes(), test)
        # La prueba no interviene en el modelo.
        changed = self.field._replace(sheets=self.field.sheets
                                      | {"test": self.field.sheets["validation"]})
        self.assertEqual(lab.detect(changed, 4).estimates["all"].model,
                         lab.detect(self.field, 4).estimates["all"].model)

    def test_own_image_in_both_polarities(self):
        plane = shapes(0, 0)[0]
        for source in (plane, 255 - plane):
            image = np.repeat(source[:, :, None], 3, axis=2)
            field = lab.prepare(image, "gray", "image", 0, 45, .3)
            found = lab.detect(field, 4).estimates["invariant"].found
            # Disco, rectángulo, anillo y dos cuadrados unidos por una esquina.
            self.assertEqual(found[:2], (3, 0) if field.shown.figures[0].region.x > 128 else (0, 3))
            self.assertEqual(len(found), 4)

    def test_errors_and_cancel(self):
        flat = np.full((60, 60, 3), 90, dtype=np.uint8)
        touching = flat.copy()
        touching[20:40, :20] = 200
        for image in (flat, touching):
            with self.assertRaises(ValueError):
                lab.prepare(image, "gray", "image", 0, 0, 0)
        for scene, turn, growth in (("other", 0, 0), ("figures", 181, 0), ("figures", 0, .6)):
            with self.assertRaises(ValueError):
                lab.prepare(flat, "gray", scene, 0, turn, growth)
        with self.assertRaises(ValueError):
            lab.detect(self.field, 0)
        with self.assertRaises(CancelledError):
            lab.prepare(None, "gray", "figures", 0, 0, 0, cancelled=lambda: True)


if __name__ == "__main__":
    unittest.main()
