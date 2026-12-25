"""Datos perdidos en el sistema, máscaras y reconstrucción."""

from math import sqrt
import unittest

import numpy as np

from image_processing.lab import incomplete as lab
from image_processing.operations.regularization import (
    build_system, conjugate_gradient, energy, fourier_solution, gauss_seidel, product,
)


ROW = np.array([[8, 99, 2]], dtype=np.uint8)
MASK = np.array([[255, 0, 255]], dtype=np.uint8)


class SystemTests(unittest.TestCase):
    def solve(self, system, start=(0, 0, 0)):
        for method in (gauss_seidel, conjugate_gradient):
            run = method(system, start, 1e-13, 5000)
            self.assertTrue(run.converged)
            yield run.values

    def test_hand_example_ignores_the_lost_value(self):
        s = build_system(ROW, 1, False, MASK)
        self.assertEqual((s.data, s.present), ((8, 0, 2), (1, 0, 1)))
        self.assertEqual(product(s, (6.5, 5, 3.5)), [8, 0, 2])
        self.assertEqual(energy(s, (6.5, 5, 3.5)), (4.5, 4.5, 9))
        for values in self.solve(s):
            np.testing.assert_allclose(values, (6.5, 5, 3.5), atol=1e-9)

    def test_small_weight_interpolates(self):
        for values in self.solve(build_system(ROW, 1e-6, False, MASK), (5, 5, 5)):
            np.testing.assert_allclose(values, (8, 5, 2), atol=1e-5)

    def test_zero_filled_fourier_solves_another_problem(self):
        filled = build_system(np.array([[8, 0, 2]], dtype=np.uint8), 1, False)
        for values in self.solve(filled):
            np.testing.assert_allclose(values, (5.25, 2.5, 2.25), atol=1e-9)

    def test_full_mask_matches_the_complete_system(self):
        plane = np.array([[31, 37], [41, 55]], dtype=np.uint8)
        full = np.full((2, 2), 255, dtype=np.uint8)
        self.assertEqual(build_system(plane, 2, True, full), build_system(plane, 2, True))
        run = conjugate_gradient(build_system(plane, 2, False, full), [0] * 4, 1e-13, 50)
        np.testing.assert_allclose(run.values, fourier_solution(plane, 2, False), atol=1e-9)

    def test_systems_without_a_unique_solution(self):
        with self.assertRaises(ValueError):
            build_system(ROW, 1, False, np.zeros((1, 3), dtype=np.uint8))
        with self.assertRaises(ValueError):
            build_system(ROW, 0, False, MASK)
        with self.assertRaises(ValueError):
            build_system(ROW, 1, False, MASK.T.copy())


class LabTests(unittest.TestCase):
    image = np.full((8, 8), 90, dtype=np.uint8)

    def test_masks(self):
        mask = lab.loss_mask((128, 128), "blocks", 0.25)
        self.assertEqual(int((mask == 0).sum()), 4 * 32 * 32)
        self.assertEqual([int(mask[y, x]) for y, x in ((15, 20), (16, 16), (47, 47), (48, 47))],
                         [255, 0, 0, 255])
        mask = lab.loss_mask((64, 64), "random", 0.3)
        self.assertAlmostEqual(int((mask == 0).sum()) / 4096, 0.3, delta=3 * sqrt(0.21 / 4096))
        np.testing.assert_array_equal(mask, lab.loss_mask((64, 64), "random", 0.3))
        self.assertTrue(lab.loss_mask((8, 8), "random", 0).all())
        for kind, fraction in (("otra", 0.5), ("random", 1), ("random", -0.1)):
            with self.assertRaises(ValueError):
                lab.loss_mask((8, 8), kind, fraction)

    def test_random_loss_beats_the_mean(self):
        field = lab.prepare(self.image, "gray", "figures", 10, "random", 0.5, 0.5)
        self.assertEqual(field.lost, int((field.mask == 0).sum()))
        d = lab.detect(field, "mean", 1e-4, 300)
        for name in ("seidel", "conjugate"):
            self.assertTrue(d.estimates[name].converged)
            self.assertLess(d.estimates[name].rmse_lost, d.mean_error / 4)
        self.assertGreater(d.estimates["fourier"].rmse_lost, d.mean_error)
        # En un píxel perdido el valor es la media de sus vecinos.
        values, i = d.estimates["conjugate"].values, field.system.present.index(0)
        near = field.system.near[i]
        self.assertAlmostEqual(values[i], sum(values[j] for j in near) / len(near), delta=0.05)

    def test_blocks_favour_conjugate_gradient(self):
        field = lab.prepare(self.image, "gray", "figures", 10, "blocks", 0.25, 0.5)
        d = lab.detect(field, "mean", 1e-4, 300)
        self.assertTrue(d.estimates["conjugate"].converged)
        self.assertLess(2 * len(d.estimates["conjugate"].history), len(d.estimates["seidel"].history))

    def test_constant_image_recovers_exactly(self):
        field = lab.prepare(self.image, "gray", "image", 0, "random", 0.5, 0.5)
        d = lab.detect(field, "zero", 1e-6, 500)
        self.assertEqual((d.mean, d.mean_error), (90, 0))
        np.testing.assert_array_equal(d.estimates["conjugate"].image, self.image)
        complete = lab.detect(lab.prepare(self.image, "gray", "image", 0, "random", 0, 1),
                              "mean", 1e-4, 9)
        self.assertIsNone(complete.mean_error)
        self.assertAlmostEqual(complete.estimates["fourier"].rmse_kept, 0)
        with self.assertRaises(ValueError):
            lab.detect(field, "data", 1e-4, 9)


if __name__ == "__main__":
    unittest.main()
