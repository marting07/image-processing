"""Empuje de los demonios, cambio de área y registro de una deformación conocida."""

from concurrent.futures import CancelledError
import unittest

import numpy as np

from image_processing.lab import deformable_registration as lab
from image_processing.operations.demons import demons, determinants, force


BLANK = np.zeros((8, 8), dtype=np.uint8)


class StepTests(unittest.TestCase):
    def test_force_hand_example(self):
        self.assertEqual(force(20, 10, 0), (.4, 0))
        self.assertAlmostEqual(force(16, 10, 0)[0], 160 / 356)
        self.assertEqual(force(10, 0, 10), (0, .5))
        self.assertEqual(force(-20, 10, 0), (-.4, 0))
        self.assertEqual((force(5, 0, 0), force(0, 0, 0)), ((0, 0), (0, 0)))

    def test_area_hand_example(self):
        def field(factor):
            return [factor * x for _ in range(3) for x in range(4)] + [0] * 12

        np.testing.assert_allclose(determinants(field(.5), (3, 4)), 1.5)
        np.testing.assert_allclose(determinants(field(-2), (3, 4)), -1)
        # Un giro de 90° conserva el área: u = −y − x y v = x − y.
        turn = [-y - x for y in range(3) for x in range(4)] + [x - y for y in range(3) for x in range(4)]
        np.testing.assert_allclose(determinants(turn, (3, 4)), 1)
        self.assertEqual(determinants([5, 7], (1, 1)), [1])

    def test_equal_images_do_not_move(self):
        plane = lab.texture()[:40, :36].copy()
        fit = demons(plane, plane)
        self.assertFalse(any(fit.flow))
        self.assertEqual({s.rmse for s in fit.history}, {0})
        self.assertEqual([s.level for s in fit.history if s.iteration == 0], [1, 0])

    def test_errors_and_cancel(self):
        for second, options in ((BLANK[1:], {}), (BLANK, {"levels": 0}), (BLANK, {"levels": 5}),
                                (BLANK, {"limit": 0}), (BLANK, {"passes": -1}),
                                (np.zeros((8, 8, 3), dtype=np.uint8), {})):
            with self.assertRaises(ValueError):
                demons(BLANK, second, **options)
        with self.assertRaises(CancelledError):
            demons(BLANK, BLANK, cancelled=lambda: True)


class LabTests(unittest.TestCase):
    def test_pair_follows_the_known_field(self):
        field = lab.prepare(BLANK, "texture", (), 0, 3, 1)
        self.assertEqual((field.plane.shape, len(field.controls)), ((192, 192), 25))
        self.assertEqual(int(field.second.min()) < 60 and int(field.second.max()) > 190, True)
        gaps, rmse = lab._brightness(field, field.truth, None)
        self.assertEqual(len(gaps), 192 * 192)
        # Queda solo el redondeo de la referencia.
        self.assertLess(rmse, .5)
        still = lab.prepare(BLANK, "texture", (), 0, 0, 1)
        np.testing.assert_array_equal(still.plane, still.second)

    def test_texture_recovers_the_deformation(self):
        field = lab.prepare(BLANK, "texture", (), 0, 4, 1)
        d = lab.detect(field, 3, 30, 4, 10)
        self.assertLess(d.estimates["demons"].mean, .1)
        self.assertLess(d.estimates["horn"].mean, .2)
        self.assertGreater(d.estimates["affine"].mean, 1)
        self.assertEqual(d.estimates["demons"].folded, 0)

    def test_flat_scene_matches_brightness_but_not_points(self):
        field = lab.prepare(BLANK, "figures", (), 0, 6, 2)
        fit = demons(field.plane, field.second)
        e = lab._measure(field, fit.flow, 0, None)
        still = lab._measure(field, [0.0] * len(fit.flow), 0, None)
        self.assertLess(e.rmse, .3 * still.rmse)
        self.assertGreater(e.mean, .3 * still.mean)

    def test_without_smoothing_the_field_folds(self):
        field = lab.prepare(BLANK, "texture", (), 0, 4, 1)
        rough = demons(field.plane, field.second, levels=1, limit=10, passes=0)
        self.assertGreater(lab._measure(field, rough.flow, 0, None).folded, 100)
        self.assertEqual(lab.area_color(-1), (255, 60, 90))
        self.assertEqual(lab.area_color(1), (24, 24, 24))

    def test_unknown_scene(self):
        with self.assertRaises(ValueError):
            lab.prepare(BLANK, "otra", (), 0, 1, 1)


if __name__ == "__main__":
    unittest.main()
