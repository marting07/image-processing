"""Vecinos más cercanos, umbral de aceptación y figuras desconocidas."""

from concurrent.futures import CancelledError
import unittest

import numpy as np

from image_processing.lab import unknown_shapes as lab
from image_processing.lab.segmentation import shapes
from image_processing.operations.nearest_class import acceptance_limit, neighbors
from image_processing.operations.shape_features import convex_hull, rectangle_share


class NeighborTests(unittest.TestCase):
    def test_hand_example(self):
        points, kinds = [(0,), (1,), (4,), (5,), (6,)], [0, 0, 1, 1, 1]
        self.assertEqual(neighbors(points, kinds, (2,), 1), (0, 1))
        # Distancias 1 y 2 a la clase 0 y 2 a la clase 1.
        self.assertEqual(neighbors(points, kinds, (2,), 3), (0, 5 / 3))
        self.assertEqual(neighbors(points, kinds, (2,), 5)[0], 1)

    def test_tie_takes_the_closer_class(self):
        self.assertEqual(neighbors([(0,), (3,)], [0, 1], (2,), 2), (1, 1.5))
        for count in (0, 3):
            with self.assertRaises(ValueError):
                neighbors([(0,), (3,)], [0, 1], (2,), count)

    def test_limit(self):
        values = [4, 1, 3, 2, 10]
        self.assertEqual(acceptance_limit(values, 0), 10)
        self.assertEqual(acceptance_limit(values, .19), 10)
        self.assertEqual(acceptance_limit(values, .2), 4)
        for bad in (([], 0), (values, 1), (values, -.1)):
            with self.assertRaises(ValueError):
                acceptance_limit(*bad)


class RectangleTests(unittest.TestCase):
    def test_hand_examples(self):
        self.assertEqual(rectangle_share(convex_hull([(0, 0), (4, 0), (4, 2), (0, 2)])), 1)
        # El rombo tiene área 4. Apoyado en un lado, su rectángulo mide 8/√5 por 4/√5.
        rhombus = convex_hull([(2, 0), (0, 1), (-2, 0), (0, -1)])
        self.assertAlmostEqual(rectangle_share(rhombus), 5 / 8)
        self.assertAlmostEqual(rectangle_share(convex_hull([(0, 0), (4, 0), (1, 3)])), .5)
        self.assertEqual(rectangle_share([(0, 0), (3, 1)]), 1)


class LabTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.field = lab.prepare(None, "gray", "figures", 10, 45, .3)

    def test_the_new_measure_rejects_more(self):
        three = lab.detect(self.field, "invariant", 3, .05).estimates["neighbors"]
        four = lab.detect(self.field, "box", 3, .05).estimates["neighbors"]
        names = lab.NAMES
        for name in ("Semicírculo", "Rombo"):
            self.assertEqual(three.table[names.index(name)][lab.REJECTED], 0)
            self.assertEqual(four.table[names.index(name)][lab.REJECTED], 12)
        self.assertGreater(four.refused, 60)
        self.assertGreaterEqual(four.correct, 65)

    def test_counts_and_curves(self):
        for estimate in lab.detect(self.field, "box", 3, .05).estimates.values():
            self.assertEqual([sum(row) for row in estimate.table], [12] * 12)
            self.assertEqual(len(estimate.found), 144)
            lost, taken = ([row[i] for row in estimate.rates] for i in (1, 2))
            self.assertEqual(lost, sorted(lost, reverse=True))
            self.assertEqual(taken, sorted(taken))
            # Las figuras de la vista y la tabla deben contar lo mismo.
            self.assertEqual(sum(k == lab.REJECTED for k in estimate.found[72:]), estimate.refused)
            self.assertEqual(sum(k == lab.REJECTED for k in estimate.found[:72]), estimate.lost)

    def test_the_limit_ignores_the_unknown(self):
        sheets = self.field.sheets | {"strange": self.field.sheets["test"]}
        other = lab.detect(self.field._replace(sheets=sheets), "box", 3, .05).estimates
        same = lab.detect(self.field, "box", 3, .05).estimates
        self.assertEqual([e.limit for e in other.values()], [e.limit for e in same.values()])

    def test_stacked_labels(self):
        shown = self.field.shown
        self.assertEqual(shown.plane.shape, (576, 576))
        for figure in shown.figures[::13]:
            r = figure.region
            self.assertEqual(int((shown.labels == r.label).sum()), r.area)
            self.assertTrue((shown.labels[r.top:r.bottom + 1, r.left:r.right + 1]
                             == r.label).sum() == r.area)

    def test_own_image_and_cancel(self):
        image = np.repeat(shapes(0, 0)[0][:, :, None], 3, axis=2)
        field = lab.prepare(image, "gray", "image", 0, 45, .3)
        found = lab.detect(field, "box", 3, .05).estimates["neighbors"].found
        # El anillo y los dos cuadrados unidos dejan de ser estrellas.
        self.assertEqual(found, (0, 3, lab.REJECTED, lab.REJECTED))
        with self.assertRaises(CancelledError):
            lab.prepare(None, "gray", "figures", 0, 0, 0, cancelled=lambda: True)


if __name__ == "__main__":
    unittest.main()
