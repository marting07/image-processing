"""Lectura de los dígitos, cuadrícula de 8 × 8 y reconocimiento por centros y vecinos."""

from concurrent.futures import CancelledError
from random import Random
import unittest

import numpy as np

from image_processing.adapters.digits import TRAINING, read_digits
from image_processing.lab import digit_recognition as lab
from image_processing.operations.components import connected_components
from image_processing.operations.digit_grid import digit_grid, shift_grid
from image_processing.operations.nearest_class import SampleSearch, vote


def grid(mask):
    parts = connected_components(mask, 8)
    return digit_grid(parts.labels, parts.regions[0])


class DataTests(unittest.TestCase):
    def test_parts_and_first_rows(self):
        train, test = read_digits()
        self.assertEqual((len(train), len(test)), (TRAINING, 1797))
        self.assertEqual([kind for _, kind in train[:6]], [0, 0, 7, 4, 6, 2])
        self.assertEqual([kind for _, kind in test[:6]], [0, 1, 2, 3, 4, 5])
        # Dígitos de cada clase en la parte de prueba.
        self.assertEqual([sum(kind == k for _, kind in test) for k in range(10)],
                         [178, 182, 177, 183, 181, 182, 181, 179, 174, 180])
        self.assertFalse({v for v, _ in train} & {v for v, _ in test})


class GridTests(unittest.TestCase):
    def test_bar_by_hand(self):
        # Una barra de 4 × 16 pasa a 8 × 32 y llena las dos columnas centrales de bloques.
        mask = np.zeros((20, 12), dtype=np.uint8)
        mask[2:18, 3:7] = 255
        self.assertEqual(grid(mask), (0, 0, 0, 16, 16, 0, 0, 0) * 8)

    def test_wide_figure_keeps_the_margin(self):
        mask = np.zeros((20, 30), dtype=np.uint8)
        mask[5:15, 2:28] = 255
        self.assertEqual(grid(mask), (0, *(16,) * 6, 0) * 8)

    def test_thin_stroke_is_widened(self):
        mask = np.zeros((40, 9), dtype=np.uint8)
        mask[2:34, 4] = 255
        self.assertEqual(grid(mask), (0, 0, 0, 16, 16, 0, 0, 0) * 8)

    def test_shift(self):
        row = (1, 2, 3, 4, 5, 6, 7, 8)
        self.assertEqual(shift_grid(row * 8, 1)[:8], (0, 1, 2, 3, 4, 5, 6, 7))
        self.assertEqual(shift_grid(row * 8, -2)[8:16], (3, 4, 5, 6, 7, 8, 0, 0))
        self.assertEqual(shift_grid(row * 8, 0), row * 8)


class SearchTests(unittest.TestCase):
    def test_hand_example(self):
        search = SampleSearch([(0, 0), (3, 4), (1, 0)])
        # |a − b|² = 0 + 1 − 0, 25 + 1 − 8 y 1 + 1 − 0.
        self.assertEqual(search.closest((0, 1), 3), ((1, 0), (2, 2), (18, 1)))
        self.assertEqual(search.closest((3, 3), 1), ((1, 1),))
        for count in (0, 4):
            with self.assertRaises(ValueError):
                search.closest((0, 1), count)

    def test_matches_the_direct_sum(self):
        random = Random(5)
        samples = [[random.randint(0, 16) for _ in range(6)] for _ in range(60)]
        search = SampleSearch(samples)
        for _ in range(10):
            point = [random.randint(0, 16) for _ in range(6)]
            direct = sorted((sum((a - b) ** 2 for a, b in zip(point, s)), i)
                            for i, s in enumerate(samples))
            self.assertEqual([d for d, _ in search.closest(point, 7)], [d for d, _ in direct[:7]])

    def test_vote(self):
        self.assertEqual(vote([(1, 4), (2, 7), (3, 7)]), 7)
        self.assertEqual(vote([(1, 4), (2, 7)]), 4)


class LabTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = read_digits()
        cls.field = lab.prepare(*cls.data, None, "gray", "figures", 0)
        cls.found = lab.detect(cls.field, 300)

    def test_neighbors_beat_centers(self):
        neighbors, centers = (self.found.estimates[m] for m in lab.METHODS)
        self.assertGreater(neighbors.test, .9)
        self.assertLess(centers.test, .85)
        for e in (neighbors, centers):
            self.assertEqual(sum(map(sum, e.table)), 1797)
            self.assertAlmostEqual(sum(e.table[k][k] for k in range(10)) / 1797, e.test)
            self.assertEqual(len(e.references), 1797)
        self.assertEqual(self.found.count, 1)

    def test_shift_only_moves_the_test(self):
        moved = lab.prepare(*self.data, None, "gray", "figures", 1)
        self.assertEqual((moved.train, moved.validation),
                         (self.field.train, self.field.validation))
        found = lab.detect(moved, 100)
        still = lab.detect(self.field, 100)
        self.assertEqual(found.counts, still.counts)
        for method in lab.METHODS:
            self.assertLess(found.estimates[method].test, still.estimates[method].test - .2)

    def test_own_image_is_read_from_left_to_right(self):
        # Dos dígitos de la prueba ampliados y colocados al revés.
        plane = np.zeros((120, 200), dtype=np.uint8)
        for left, place in ((110, 0), (20, 3)):
            for i, value in enumerate(self.field.test[place].values):
                y, x = 20 + 10 * (i // 8), left + 10 * (i % 8)
                plane[y:y + 10, x:x + 10] = 255 if value >= 5 else 0
        image = np.repeat(plane[:, :, None], 3, axis=2)
        field = lab.prepare(*self.data, image, "gray", "image", 0)
        found = lab.detect(field, 300).estimates["neighbors"]
        self.assertEqual(found.found, (3, 0))
        self.assertEqual(found.view.shape, (120, 200, 3))
        self.assertEqual(found.test, self.found.estimates["neighbors"].test)

    def test_errors_and_cancel(self):
        for scene, shift in (("other", 0), ("figures", 3)):
            with self.assertRaises(ValueError):
                lab.prepare(*self.data, None, "gray", scene, shift)
        with self.assertRaises(ValueError):
            lab.detect(self.field, 200)
        with self.assertRaises(CancelledError):
            lab.detect(self.field, 100, cancelled=lambda: True)


if __name__ == "__main__":
    unittest.main()
