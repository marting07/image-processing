"""Modelos paramétricos, composición inversa y puntos de control."""

from concurrent.futures import CancelledError
import unittest

import numpy as np

from image_processing.adapters.waves import waves
from image_processing.lab import parametric_registration as lab
from image_processing.operations.color import to_grayscale
from image_processing.operations.geometry import warp
from image_processing.operations.matrix import IDENTITY, inverse, project
from image_processing.operations.normal_equations import solve
from image_processing.operations.parametric_registration import MODELS, increment, register


BLANK = np.zeros((8, 8), dtype=np.uint8)


class StepTests(unittest.TestCase):
    def test_ramp_hand_example(self):
        # J = 10 y r = −20. solve recibe −Jr.
        change = solve([[100]], [200])
        self.assertAlmostEqual(change[0], -2)
        back = inverse(increment((change[0], 0), MODELS["translation"]))
        self.assertEqual(project(back, 0, 0), (2, 0))

    def test_perspective_hand_example(self):
        w = increment((0, 0, 0, 0, 0, 0, .5, 0), MODELS["projective"])
        self.assertAlmostEqual(project(w, 1, 0)[0], 2 / 3)
        self.assertAlmostEqual(project(w, -1, 0)[0], -2)

    def test_jacobian_columns(self):
        x, y, gx, gy, step = .3, -.6, 2, 5, 1e-6
        along = gx * x + gy * y
        expected = (gx * x, gx * y, gx, gy * x, gy * y, gy, -along * x, -along * y)
        for i, value in enumerate(expected):
            change = [0] * 8
            change[i] = step
            u, v = project(increment(change, MODELS["projective"]), x, y)
            self.assertAlmostEqual((gx * (u - x) + gy * (v - y)) / step, value, places=4)

    def test_solver_accepts_other_sizes(self):
        np.testing.assert_allclose(solve([[4, 1], [1, 3]], [-1, -2]), (1 / 11, 7 / 11))
        for hessian, gradient in (([[1, 0]], [1]), ([], []), ([[0]], [1])):
            with self.assertRaises(ValueError):
                solve(hessian, gradient)


class RegisterTests(unittest.TestCase):
    def test_same_image_and_whole_translation(self):
        plane = to_grayscale(waves(48, 40))
        for model in MODELS:
            fit = register(plane, plane, model)
            self.assertTrue(fit.converged)
            np.testing.assert_allclose(fit.matrix, IDENTITY, atol=1e-9)
        moved = warp(plane, ((1, 0, 2), (0, 1, 1), (0, 0, 1)))
        fit = register(plane[4:-4, 4:-4].copy(), moved[4:-4, 4:-4].copy(), "translation")
        np.testing.assert_allclose(fit.matrix, ((1, 0, 2), (0, 1, 1), (0, 0, 1)), atol=.01)

    def test_error_falls_inside_each_level(self):
        plane = to_grayscale(waves(80, 70))
        truth = lab.homography(80, 70, lab.Motion(1, -1, 1, 1, .02, 0))
        fit = register(plane, warp(plane, truth), "projective", levels=2)
        self.assertEqual({s.level for s in fit.history}, {0, 1})
        for before, after in zip(fit.history, fit.history[1:]):
            if after.iteration:
                self.assertEqual(before.level, after.level)
                self.assertLess(after.rmse, before.rmse)

    def test_errors_and_cancel(self):
        plane = to_grayscale(waves(20, 20))
        flat = np.full((20, 20), 9, dtype=np.uint8)
        for first, second, model, options in (
                (plane, plane[1:], "affine", {}), (plane, plane, "otro", {}),
                (plane, plane, "affine", {"levels": 5}), (plane, plane, "affine", {"limit": 0}),
                (BLANK, BLANK, "affine", {}), (flat, flat, "affine", {})):
            with self.assertRaises(ValueError):
                register(first, second, model, **options)
        with self.assertRaises(CancelledError):
            register(plane, plane, "affine", cancelled=lambda: True)


class LabTests(unittest.TestCase):
    def test_homography_uses_the_center_and_the_sides(self):
        h = lab.homography(101, 51, lab.Motion(0, 0, 0, 1, .1, 0))
        self.assertAlmostEqual(project(h, 50, 25)[0], 50)
        self.assertAlmostEqual(project(h, 100, 25)[0], 50 + 50 / 1.1)
        self.assertAlmostEqual(project(h, 0, 25)[0], 50 - 50 / .9)

    def test_only_the_homography_explains_perspective(self):
        field = lab.prepare(BLANK, "figures", (), 0, (6, -4, 3, 1, .1, .05))
        self.assertEqual((field.plane.shape, len(field.controls), field.filled),
                         ((192, 192), 25, False))
        d = lab.detect(field, 3, 30)
        errors = {name: e.mean for name, e in d.estimates.items()}
        self.assertLess(errors["projective"], .05)
        self.assertGreater(errors["affine"], 2)
        self.assertGreater(errors["translation"], errors["affine"])
        self.assertGreater(d.initial.mean, errors["translation"])

    def test_more_parameters_can_fit_noise(self):
        field = lab.prepare(BLANK, "figures", (), 20, (6, -4, 0, 1, 0, 0))
        d = lab.detect(field, 3, 30)
        simple, larger = d.estimates["translation"], d.estimates["affine"]
        self.assertLess(larger.rmse, simple.rmse)
        self.assertGreater(larger.mean, simple.mean)

    def test_real_pair_and_outside(self):
        plane = to_grayscale(waves(40, 40))
        d = lab.detect(lab.prepare(plane, "frames", (plane, plane), 0, (0,) * 6), 2, 10)
        self.assertIsNone(d.estimates["affine"].mean)
        self.assertEqual(d.estimates["affine"].rmse, 0)
        self.assertTrue(lab.prepare(BLANK, "figures", (), 0, (12, 12, 8, .9, .2, .2)).filled)
        with self.assertRaises(ValueError):
            lab.prepare(plane, "otra", (), 0, (0,) * 6)


if __name__ == "__main__":
    unittest.main()
