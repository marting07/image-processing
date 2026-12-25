"""Derivadas, caso a mano y solución del campo denso de Horn."""

from concurrent.futures import CancelledError
import unittest

import numpy as np

from image_processing.lab import horn_flow as lab
from image_processing.operations.horn_flow import (
    Derivatives, build_system, conjugate, derivatives, energy, horn, product,
)


PAIR = Derivatives((10., 0.), (0., 0.), (-10., 0.), (1, 2))


def sample(height=5, width=4):
    generator = np.random.default_rng(3)
    planes = generator.integers(0, 256, (2, height, width), dtype=np.uint8)
    return derivatives(*planes)


def dense(system):
    """Matriz completa para contrastar con el producto."""
    count = len(system.data)
    return np.array([product(system, row) for row in np.eye(count).tolist()]).T


class DerivativeTests(unittest.TestCase):
    def test_moving_ramp(self):
        first = np.array([[10 * x + 20 * y for x in range(5)] for y in range(4)], dtype=np.uint8)
        second = first - 10
        for passes in (0, 1):
            d = derivatives(first, second, passes)
            i = 1 * 5 + 2
            self.assertEqual((d.t[i], d.shape), (-10, (4, 5)))
            if passes == 0:
                self.assertEqual((d.x[i], d.y[i], d.x[5]), (10, 20, 5))

    def test_smoothing_is_binomial_in_both_axes(self):
        first = np.zeros((5, 5), dtype=np.uint8)
        second = first.copy()
        second[2, 2] = 160
        d = derivatives(first, second, 1)
        self.assertEqual((d.t[12], d.t[11], d.t[6], d.t[0]), (40, 20, 10, 0))

    def test_errors_and_cancel(self):
        plane = np.zeros((3, 3), dtype=np.uint8)
        for other, passes in ((np.zeros((3, 4), dtype=np.uint8), 0), (plane, -1), (plane, 21),
                              (np.zeros((3, 3, 3), dtype=np.uint8), 0)):
            with self.assertRaises(ValueError):
                derivatives(plane, other, passes)
        with self.assertRaises(CancelledError):
            derivatives(plane, plane, cancelled=lambda: True)


class SolverTests(unittest.TestCase):
    def test_hand_example(self):
        s = build_system(PAIR, 10)
        self.assertEqual(energy(s, [0] * 4).total, 100)
        for limit, expected in ((1, (.5, 0)), (2, (.5, .5)), (3, (.75, .5))):
            values = horn(s, [0] * 4, 1e-9, limit).values
            np.testing.assert_allclose(values, (*expected, 0, 0))
        np.testing.assert_allclose(energy(s, (.5, 0, 0, 0)), (25, .25, 50))
        # v queda libre con una sola dirección de gradiente. El inicio nulo la conserva.
        for method in (horn, conjugate):
            run = method(s, [0] * 4, 1e-8, 200)
            self.assertTrue(run.converged)
            np.testing.assert_allclose(run.values, (1, 1, 0, 0), atol=1e-6)

    def test_matrix_and_both_methods(self):
        s = build_system(sample(), 30)
        matrix = dense(s)
        np.testing.assert_allclose(matrix, matrix.T)
        self.assertGreater(np.linalg.eigvalsh(matrix)[0], 0)
        exact = np.linalg.solve(matrix, s.data)
        for method in (horn, conjugate):
            run = method(s, [0] * 40, 1e-10, 5000)
            self.assertTrue(run.converged)
            np.testing.assert_allclose(run.values, exact, atol=1e-7)
        self.assertLess(energy(s, exact.tolist()).total, energy(s, (exact + .01).tolist()).total)

    def test_history_is_the_real_residual_and_energy_falls(self):
        s = build_system(sample(), 20)
        previous = energy(s, [0] * 40).total
        for limit in (1, 5, 20):
            run = horn(s, [0] * 40, 1e-12, limit)
            gap = np.subtract(s.data, product(s, run.values))
            self.assertAlmostEqual(run.history[-1],
                                   np.linalg.norm(gap) / np.linalg.norm(s.data), places=10)
            self.assertEqual(len(run.history), limit + 1)
            current = energy(s, run.values).total
            self.assertLess(current, previous)
            previous = current

    def test_still_pair_and_errors(self):
        still = build_system(Derivatives((3., 1.), (2., 5.), (0., 0.), (2, 1)), 1)
        self.assertEqual(horn(still, [0] * 4, 1e-3, 5).values, (0, 0, 0, 0))
        for alpha in (0, -1, float("nan")):
            with self.assertRaises(ValueError):
                build_system(PAIR, alpha)
        with self.assertRaises(ValueError):
            build_system(Derivatives((0.,), (0.,), (0.,), (1, 1)), 1)
        for start, tolerance, limit in (([0] * 3, 1e-3, 5), ([0] * 4, 0, 5), ([0] * 4, 1e-3, 0)):
            with self.assertRaises(ValueError):
                horn(still, start, tolerance, limit)
        with self.assertRaises(CancelledError):
            horn(still, [0] * 4, 1e-3, 5, cancelled=lambda: True)


class LabTests(unittest.TestCase):
    def test_color_directions(self):
        self.assertEqual([lab.color(u, v, 2) for u, v in ((2, 0), (-2, 0), (0, 0), (1, 0))],
                         [(255, 0, 0), (0, 255, 255), (0, 0, 0), (128, 0, 0)])
        self.assertEqual(lab.color(0, 1, 1)[1], 255)
        self.assertEqual(lab.color(0, -1, 1)[2], 255)
        self.assertEqual(lab.color(0, 0, 0), (0, 0, 0))

    def test_known_translation_fills_flat_zones(self):
        image = np.zeros((8, 8), dtype=np.uint8)
        field = lab.prepare(image, "figures", (), 0, (1, -.5, 0), 2)
        self.assertEqual(field.plane.shape, (224, 224))
        self.assertEqual(field.truth[0], (1, -.5))
        # La fila superior y la columna derecha salen del cuadro.
        self.assertEqual(field.visible.count(True), 223 * 223)
        d = lab.detect(field, "conjugate", 10, 1e-3, 400)
        self.assertTrue(d.converged)
        self.assertLess(d.errors.total, .15 * d.errors.still)
        self.assertLess(d.errors.textured, .15)
        # Con pocas iteraciones de Horn el fondo todavía no recibe el movimiento.
        slow = lab.detect(field, "horn", 10, 1e-3, 30)
        self.assertGreater(slow.errors.total, 5 * d.errors.total)

    def test_real_pair_has_no_error(self):
        frame = np.full((6, 7), 50, dtype=np.uint8)
        field = lab.prepare(frame, "frames", (frame, frame), 0, (1, 1, 0), 0)
        d = lab.detect(field, "horn", 10, 1e-3, 5)
        self.assertIsNone(d.errors)
        self.assertEqual((d.peak, d.energy.total), (0, 0))
        np.testing.assert_array_equal(d.other_view, frame)
        with self.assertRaises(ValueError):
            lab.detect(field, "otro", 10, 1e-3, 5)

    def test_noise_differs_between_frames(self):
        base = np.full((32, 32), 100, dtype=np.uint8)
        first, second, truth = lab.simulate(base, 0, 0, 0, 10)
        self.assertEqual((first.shape, len(truth)), ((24, 24), 576))
        self.assertFalse(np.array_equal(first, second))


if __name__ == "__main__":
    unittest.main()
