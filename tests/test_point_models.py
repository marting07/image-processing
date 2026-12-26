"""Modelos ajustados a parejas de puntos e inicio del registro con esas parejas."""

from concurrent.futures import CancelledError
import unittest

import numpy as np

from image_processing.lab import parametric_registration as lab
from image_processing.lab.point_links import describe_corners, link
from image_processing.operations.matrix import project
from image_processing.operations.point_models import fit_affine, fit_translation


BLANK = np.zeros((8, 8), dtype=np.uint8)


class FitTests(unittest.TestCase):
    def test_hand_example(self):
        source = ((0, 0), (2, 0), (0, 2), (2, 2))
        target = ((3, 1), (7, 1), (3, 3), (7, 3))
        self.assertEqual(fit_translation(source, target), ((1, 0, 4), (0, 1, 1), (0, 0, 1)))
        # u = 2x + 3, v = y + 1.
        np.testing.assert_allclose(fit_affine(source, target), ((2, 0, 3), (0, 1, 1), (0, 0, 1)),
                                   atol=1e-9)

    def test_affine_splits_the_error(self):
        # u = 0, 0, 0, 4 en las esquinas de un cuadrado de lado 2: a = b = 1 y c = −1.
        fit = fit_affine(((0, 0), (2, 0), (0, 2), (2, 2)), ((0, 0), (0, 0), (0, 0), (4, 0)))
        np.testing.assert_allclose(fit[0], (1, 1, -1), atol=1e-9)

    def test_errors(self):
        with self.assertRaises(ValueError):
            fit_translation((), ())
        with self.assertRaises(ValueError):
            fit_affine(((0, 0), (1, 0)), ((0, 0), (1, 0)))
        with self.assertRaises(ValueError):
            fit_affine(((0, 0), (1, 1), (2, 2)), ((0, 0), (1, 1), (2, 2)))


class StartTests(unittest.TestCase):
    def test_points_reach_a_large_movement(self):
        field = lab.prepare(BLANK, "texture", (), 0, (30, 20, 10, 1.1, .1, 0))
        near = lab.detect(field, 3, 30, "points")
        far = lab.detect(field, 3, 30)
        self.assertGreater(far.estimates["projective"].mean, 10)
        self.assertLess(near.estimates["projective"].mean, .01)
        # Las parejas ya acercan y el brillo afina.
        self.assertLess(near.estimates["projective"].mean, near.points.mean)
        self.assertLess(near.points.mean, 1)
        self.assertLess(near.estimates["projective"].shared, .8)
        self.assertIsNone(far.links)
        self.assertEqual(far.initial.shared, 1)

    def test_few_pairs_start_from_the_identity(self):
        field = lab.prepare(BLANK, "texture", (), 0, (0, 0, 25, 1, 0, 0))
        points, still = (lab.detect(field, 2, 5, start) for start in ("points", "identity"))
        self.assertIsNone(points.links.fit)
        self.assertIsNone(points.points)
        self.assertEqual(points.estimates["projective"].fit, still.estimates["projective"].fit)

    def test_flat_image_unknown_start_and_cancel(self):
        flat = describe_corners(np.full((80, 80), 90, dtype=np.uint8))
        self.assertIsNone(link(flat, flat).fit)
        field = lab.prepare(BLANK, "texture", (), 0, (2, 0, 0, 1, 0, 0))
        with self.assertRaises(ValueError):
            lab.detect(field, 1, 5, "center")
        with self.assertRaises(CancelledError):
            lab.detect(field, 1, 5, "points", cancelled=lambda: True)

    def test_pairs_follow_the_movement(self):
        field = lab.prepare(BLANK, "texture", (), 0, (20, 0, 0, 1, 0, 0))
        found = link(*(describe_corners(p) for p in (field.plane, field.second)))
        for i in found.fit.inliers:
            x, y = project(field.truth, *found.source[i])
            self.assertLess(abs(x - found.target[i][0]) + abs(y - found.target[i][1]), 3)


if __name__ == "__main__":
    unittest.main()
