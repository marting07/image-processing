"""Potenciales, factores, caso a mano y descenso de la energía."""

from concurrent.futures import CancelledError
import unittest

import numpy as np

from image_processing.lab import edge_preserving as lab
from image_processing.operations.edge_preserving import (
    POTENTIALS, differences, link, potential, reweighted, robust_energy, weighted_product,
)
from image_processing.operations.regularization import (
    build_system, conjugate_gradient, energy, product,
)


def pair(level):
    return np.array([[0, level]], dtype=np.uint8)


PLANE = np.array([[31, 37, 63], [41, 55, 25], [7, 200, 13], [60, 61, 0]], dtype=np.uint8)


class PotentialTests(unittest.TestCase):
    def test_hand_values_and_limits(self):
        self.assertAlmostEqual(potential("convex", 3, 4), 8)
        self.assertAlmostEqual(link("convex", 3, 4), 0.8)
        self.assertAlmostEqual(potential("redescending", 3, 4), 5.76)
        self.assertAlmostEqual(link("redescending", 3, 4), 0.4096)
        self.assertEqual((potential("quadratic", 3, 4), link("quadratic", 3, 4)), (9, 1))
        for kind in POTENTIALS:
            self.assertEqual((potential(kind, 0, 4), link(kind, 0, 4)), (0, 1))
            self.assertAlmostEqual(potential(kind, 1e-4, 4) / 1e-8, 1, places=6)
        self.assertLess(potential("redescending", 1e6, 4), 16)
        for function in (potential, link):
            with self.assertRaises(ValueError):
                function("otro", 1, 1)

    def test_link_is_half_the_slope(self):
        for kind in POTENTIALS:
            for d in (0.5, 3, 20):
                slope = (potential(kind, d + 1e-5, 4) - potential(kind, d - 1e-5, 4)) / 2e-5
                self.assertAlmostEqual(link(kind, d, 4), slope / (2 * d), places=6)


class SolverTests(unittest.TestCase):
    def test_hand_example(self):
        s = build_system(pair(15), 2.5, False)
        r = reweighted(s, s.data, "convex", 4, 1e-6, 200)
        self.assertTrue(r.converged)
        np.testing.assert_allclose(r.values, (6, 9), atol=1e-3)
        np.testing.assert_allclose(robust_energy(s, (6, 9), "convex", 4), (72, 8, 92))
        np.testing.assert_allclose(reweighted(s, s.data, "quadratic", 4, 1e-6, 9).values,
                                   (6.25, 8.75), atol=1e-3)

    def test_large_jump_survives_and_small_one_does_not(self):
        big, small = (reweighted(s, s.data, "redescending", 5, 1e-6, 200).values
                      for s in (build_system(pair(50), 2.5, False), build_system(pair(2), 2.5, False)))
        self.assertGreater(big[1] - big[0], 49.9)
        self.assertLess(small[1] - small[0], 0.4)

    def test_operator_matches_the_membrane(self):
        s = build_system(PLANE, 1.5, False)
        values = [float(v) for v in range(3, 27, 2)]
        right, down = differences(s, values)
        self.assertEqual((right[2], right[11], down[8], down[9]), (0, 0, -6, 0))
        np.testing.assert_allclose(weighted_product([1.0] * 12, [1.0] * 12)(s, values),
                                   product(s, values))
        np.testing.assert_allclose(robust_energy(s, values, "quadratic", 3), energy(s, values))
        # Una conexión cortada separa las dos filas superiores de las inferiores.
        cut = [1.0] * 3 + [0.0] * 3 + [1.0] * 6
        output = weighted_product([1.0] * 12, cut)(s, [0.0] * 6 + [9.0] * 6)
        self.assertEqual(output, [0.0] * 6 + [9.0] * 6)

    def test_energy_never_rises_and_missing_data(self):
        mask = np.full(PLANE.shape, 255, dtype=np.uint8)
        mask[1, 1] = 0
        for s in (build_system(PLANE, 2, False), build_system(PLANE, 2, False, mask)):
            membrane = conjugate_gradient(s, s.data, 1e-10, 500).values
            for kind in POTENTIALS:
                r = reweighted(s, membrane, kind, 10, 1e-5, 100)
                self.assertEqual(len(r.energies), len(r.changes) + 1)
                for before, after in zip(r.energies, r.energies[1:]):
                    self.assertLessEqual(after.total, before.total * (1 + 1e-6))

    def test_convex_result_does_not_depend_on_the_start(self):
        s = build_system(PLANE, 2, False)
        first, second = (reweighted(s, start, "convex", 6, 1e-7, 500).energies[-1].total
                         for start in (s.data, [0.0] * 12))
        self.assertAlmostEqual(first / second, 1, places=6)

    def test_errors_black_image_and_cancel(self):
        s = build_system(pair(15), 1, False)
        for start, scale, tolerance, limit in (((0,), 1, 1e-3, 5), ((0, 0), 0, 1e-3, 5),
                                               ((0, 0), 1, 0, 5), ((0, 0), 1, 1e-3, 0)):
            with self.assertRaises(ValueError):
                reweighted(s, start, "convex", scale, tolerance, limit)
        with self.assertRaises(CancelledError):
            reweighted(s, (0, 0), "convex", 1, 1e-3, 5, cancelled=lambda: True)
        black = build_system(pair(0), 1, False)
        self.assertEqual(reweighted(black, black.data, "convex", 1, 1e-3, 5).changes, (0,))


class LabTests(unittest.TestCase):
    def test_contours_and_flat_zones_improve(self):
        field = lab.prepare(PLANE, "gray", "figures", 20, 5)
        d = lab.detect(field, "convex", 5, "membrane", 30)
        self.assertTrue(d.result.converged)
        self.assertLess(d.errors.edge, 0.6 * field.membrane_errors.edge)
        self.assertLess(d.errors.flat, field.membrane_errors.flat)
        self.assertLess(d.errors.total, 0.25 * field.noisy_errors.total)
        # El borde superior del rectángulo queda entre las filas 39 y 40.
        self.assertLess(int(d.link_view[39, 60]), 60)
        self.assertGreater(int(d.link_view[60, 60]), 150)

    def test_image_without_reference(self):
        field = lab.prepare(np.full((6, 9), 70, dtype=np.uint8), "gray", "image", 20, 5)
        d = lab.detect(field, "redescending", 5, "data", 9)
        self.assertIsNone(d.errors)
        np.testing.assert_array_equal(d.image, field.plane)
        self.assertTrue((d.link_view == 255).all())
        with self.assertRaises(ValueError):
            lab.detect(field, "convex", 5, "zero", 9)


if __name__ == "__main__":
    unittest.main()
