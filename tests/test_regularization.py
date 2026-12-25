"""Pasos a mano, bordes, parada y acuerdo entre los tres métodos."""

from concurrent.futures import CancelledError
import unittest

import numpy as np

from image_processing.lab import regularization as lab
from image_processing.operations.membrane import solve
from image_processing.operations.regularization import (
    build_system, conjugate_gradient, energy, fourier_solution, gauss_seidel, product, residual,
)


ROW = np.array([[8, 0, 0]], dtype=np.uint8)
PLANE = np.array([[31, 37, 63, 4], [41, 55, 25, 90], [7, 200, 13, 8], [60, 61, 0, 255]],
                 dtype=np.uint8)


class MethodTests(unittest.TestCase):
    def assertClose(self, first, second, places=9):
        self.assertEqual(len(first), len(second))
        for a, b in zip(first, second, strict=True):
            self.assertAlmostEqual(a, b, places=places)

    def test_hand_example_step_by_step(self):
        s = build_system(ROW, 1, False)
        self.assertEqual(s.near, ((1,), (0, 2), (1,)))
        self.assertEqual(product(s, (5, 2, 1)), [8, 0, 0])
        zero = (0, 0, 0)
        for limit, expected in ((1, (4, 4 / 3, 2 / 3)), (2, (14 / 3, 16 / 9, 8 / 9))):
            run = gauss_seidel(s, zero, 1e-12, limit)
            self.assertClose(run.values, expected)
            self.assertEqual((len(run.history), run.converged), (limit + 1, False))
        for limit, expected in ((1, (4, 0, 0)), (2, (4.8, 1.6, 0)), (3, (5, 2, 1))):
            run = conjugate_gradient(s, zero, 1e-12, limit)
            self.assertClose(run.values, expected)
        self.assertTrue(run.converged)
        self.assertClose(run.history, (1, 0.5, 0.2, 0))
        self.assertClose(gauss_seidel(s, zero, 1e-12, 200).values, (5, 2, 1))
        self.assertEqual(energy(s, s.data), (0, 64, 64))
        self.assertEqual(energy(s, (5, 2, 1)), (14, 10, 24))

    def test_known_boundaries_from_9e(self):
        for level, periodic, expected in ((21, False, (13, 5, 2, 1)), (15, True, (7, 3, 2, 3))):
            plane = np.array([[level, 0, 0, 0]], dtype=np.uint8)
            self.assertClose(fourier_solution(plane, 1, periodic), expected)
            s = build_system(plane, 1, periodic)
            for method in (gauss_seidel, conjugate_gradient):
                self.assertClose(method(s, s.data, 1e-12, 200).values, expected)

    def test_methods_agree_in_two_dimensions(self):
        for periodic in (False, True):
            for weight in (0, 0.3, 7.5):
                s = build_system(PLANE, weight, periodic)
                direct = fourier_solution(PLANE, weight, periodic)
                self.assertLess(max(map(abs, residual(s, direct))), 1e-9)
                for method in (gauss_seidel, conjugate_gradient):
                    run = method(s, [0] * 16, 1e-13, 2000)
                    self.assertTrue(run.converged)
                    self.assertClose(run.values, direct, 7)
                self.assertLessEqual(energy(s, direct).total, energy(s, s.data).total + 1e-9)
        # Misma energía que la membrana periódica de 9E.
        final = solve(PLANE, 7.5).final
        self.assertClose(energy(s, direct), final, 6)

    def test_short_axes_count_two_connections(self):
        # Con dos columnas el vecino izquierdo y el derecho son el mismo píxel.
        s = build_system(np.array([[9, 0]], dtype=np.uint8), 1, True)
        self.assertEqual(s.near, ((1, 1), (0, 0)))
        self.assertEqual(product(s, fourier_solution(np.array([[5, 0]], dtype=np.uint8), 1, True)),
                         [5, 0])

    def test_start_at_the_solution_black_image_and_errors(self):
        s = build_system(ROW, 1, False)
        for method in (gauss_seidel, conjugate_gradient):
            run = method(s, (5, 2, 1), 1e-4, 10)
            self.assertEqual((run.values, run.history, run.converged), ((5, 2, 1), (0,), True))
            black = build_system(np.zeros((2, 2), dtype=np.uint8), 3, False)
            self.assertTrue(method(black, [0] * 4, 1e-4, 10).converged)
            for start, tolerance, limit in (((0, 0), 1e-4, 5), ((0, 0, 0), 0, 5), ((0, 0, 0), 1, 5),
                                            ((0, 0, 0), 1e-4, 0), ((0, 0, 0), 1e-4, 6000)):
                with self.assertRaises(ValueError):
                    method(s, start, tolerance, limit)
            with self.assertRaises(CancelledError):
                method(s, (0, 0, 0), 1e-4, 5, cancelled=lambda: True)
        with self.assertRaises(ValueError):
            build_system(ROW, -1, False)
        with self.assertRaises(ValueError):
            build_system(np.zeros((2, 2, 3), dtype=np.uint8), 1, False)


class LabTests(unittest.TestCase):
    image = np.full((8, 8), 90, dtype=np.uint8)

    def test_region_uses_powers_of_two(self):
        self.assertEqual(lab.region((40, 520)), (32, 256))
        self.assertEqual(lab.region((1, 256)), (1, 256))

    def test_scene_convergence_and_reconstruction(self):
        field = lab.prepare(self.image, "gray", "figures", 20, 2, True)
        d = lab.detect(field, "zero", 1e-4, 200)
        seidel, conjugate, fourier = (d.estimates[name] for name in lab.METHODS)
        self.assertTrue(seidel.converged and conjugate.converged)
        self.assertEqual((len(seidel.history), len(conjugate.history)), (43, 19))
        self.assertLess(max(seidel.gap, conjugate.gap), 0.01)
        self.assertLess(fourier.history[-1], 1e-10)
        self.assertFalse(fourier.gap_view.any())
        self.assertLess(fourier.rmse, d.noisy / 2)
        for e in (seidel, conjugate):
            self.assertGreaterEqual(e.energy.total, fourier.energy.total)
            self.assertEqual(int(e.gap_view.max()), 255)
        # A cinco pasos el gradiente conjugado va por delante.
        d = lab.detect(field, "zero", 1e-4, 5)
        self.assertFalse(d.estimates["seidel"].converged)
        self.assertLess(d.estimates["conjugate"].history[-1], d.estimates["seidel"].history[-1] / 5)

    def test_constant_image_and_unknown_options(self):
        field = lab.prepare(self.image, "gray", "image", 20, 2, False)
        self.assertIsNone(field.clean)
        d = lab.detect(field, "data", 1e-4, 9)
        self.assertIsNone(d.noisy)
        for e in d.estimates.values():
            self.assertEqual(len(e.history), 1)
            self.assertIsNone(e.rmse)
            np.testing.assert_array_equal(e.image, self.image)
        with self.assertRaises(ValueError):
            lab.detect(field, "otro", 1e-4, 9)
        with self.assertRaises(ValueError):
            lab.prepare(self.image, "gray", "otra", 0, 2, False)


if __name__ == "__main__":
    unittest.main()
