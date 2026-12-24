"""Controles del tensor de estructura, sus valores propios y los máximos locales."""

from concurrent.futures import CancelledError
from math import cos, radians, sin
from unittest import TestCase

import numpy as np

from image_processing.operations.structure_tensor import (
    corner_response, direction, eigenvalues, local_maxima, structure_tensor, support,
)


def mean_tensor(gradients):
    n = len(gradients)
    return (sum(x * x for x, _ in gradients) / n, sum(x * y for x, y in gradients) / n,
            sum(y * y for _, y in gradients) / n)


def square(low=20, high=120):
    """Cuadrante claro con vértice en (31.5, 31.5)."""
    plane = np.full((64, 64), low, dtype=np.uint8)
    plane[32:, 32:] = high
    return plane


class StructureTensorTests(TestCase):
    def test_hand_example_with_two_gradients(self):
        for gradients, expected, angle in (
            (((0, 0), (0, 0)), (0, 0), None),
            (((6, 8), (-6, -8)), (100, 0), 53.13010235415598),
            (((10, 0), (0, 10)), (50, 50), None),
            (((10, 0), (6, 8)), (80, 20), 26.56505117707799),
        ):
            with self.subTest(gradients=gradients):
                tensor = mean_tensor(gradients)
                np.testing.assert_allclose(eigenvalues(*tensor), expected, atol=1e-12)
                if angle is None:
                    self.assertIsNone(direction(*tensor))
                else:
                    self.assertAlmostEqual(direction(*tensor), angle, places=10)

    def test_eigenpairs_satisfy_their_definition(self):
        rng = np.random.default_rng(14)
        for _ in range(100):
            xx, xy, yy = mean_tensor([tuple(map(float, g)) for g in rng.normal(size=(5, 2))])
            major, minor = eigenvalues(xx, xy, yy)
            angle = radians(direction(xx, xy, yy))
            c, s = cos(angle), sin(angle)
            np.testing.assert_allclose((xx * c + xy * s, xy * c + yy * s), (major * c, major * s),
                                       atol=1e-12)
            np.testing.assert_allclose((major + minor, major * minor), (xx + yy, xx * yy - xy * xy),
                                       atol=1e-12)

    def test_direction_stays_below_180(self):
        self.assertEqual(direction(1.0, 0.0, 0.0), 0.0)
        self.assertEqual(direction(1.0, -1e-300, 0.0), 0.0)
        self.assertEqual(direction(0.0, 0.0, 1.0), 90.0)
        self.assertAlmostEqual(direction(1.0, -1.0, 1.0), 135.0)

    def test_ramp_has_a_known_tensor(self):
        y, x = np.mgrid[:48, :48]
        plane = (10 + 2 * x + y).astype(np.uint8)
        before = plane.copy()
        t = structure_tensor(plane, 1.0, 1.5)
        inner = slice(t.margin, -t.margin), slice(t.margin, -t.margin)
        for array, expected in ((t.dx, 2), (t.dy, 1), (t.xx, 4), (t.xy, 2), (t.yy, 1),
                                (t.major, 5), (t.minor, 0)):
            np.testing.assert_allclose(array[inner], expected, atol=1e-9)
        np.testing.assert_array_equal(plane, before)

    def test_flat_edge_and_corner(self):
        flat = structure_tensor(np.full((40, 40), 90, dtype=np.uint8), 1.0, 1.5)
        self.assertLess(flat.major.max(), 1e-20)
        t = structure_tensor(square(), 1.0, 1.5)
        # En el borde inferior solo cambia x. En el vértice cambian las dos direcciones.
        self.assertGreater(t.major[50, 32], 100)
        self.assertLess(t.minor[50, 32], 1e-9)
        self.assertGreater(t.minor[33, 33], 0.3 * t.major[33, 33])
        harris = corner_response(t, "harris", 0.05)
        self.assertLess(harris[50, 32], 0)
        self.assertGreater(harris[33, 33], 0)
        self.assertAlmostEqual(harris[50, 32] / t.major[50, 32] ** 2, -0.05, places=10)

    def test_quarter_turn_and_contrast(self):
        rng = np.random.default_rng(15)
        plane = rng.integers(0, 100, (30, 34), dtype=np.uint8)
        a = structure_tensor(plane, 1.0, 1.0)
        turned = structure_tensor(np.rot90(plane).copy(), 1.0, 1.0)
        doubled = structure_tensor(2 * plane, 1.0, 1.0)
        shifted = structure_tensor(plane + np.uint8(50), 1.0, 1.0)
        for name in ("major", "minor"):
            value = getattr(a, name)
            np.testing.assert_allclose(getattr(turned, name), np.rot90(value), atol=1e-9)
            np.testing.assert_allclose(getattr(doubled, name), 4 * value, atol=1e-9)
            np.testing.assert_allclose(getattr(shifted, name), value, atol=1e-9)

    def test_window_matches_the_double_sum(self):
        rng = np.random.default_rng(16)
        plane = rng.integers(0, 256, (24, 24), dtype=np.uint8)
        t = structure_tensor(plane, 0.6, 1.0)
        r = support(1.0)
        g = [np.exp(-k * k / 2) for k in range(-r, r + 1)]
        total = sum(a * b for a in g for b in g)
        for y, x in ((10, 12), (13, 9)):
            expected = sum(g[j + r] * g[i + r] * t.dx[y + j, x + i] * t.dy[y + j, x + i]
                           for j in range(-r, r + 1) for i in range(-r, r + 1)) / total
            self.assertAlmostEqual(t.xy[y, x], expected, places=9)

    def test_responses(self):
        t = structure_tensor(square(), 1.0, 1.5)
        minimum = corner_response(t, "minimum")
        np.testing.assert_array_equal(minimum, t.minor)
        self.assertFalse(np.shares_memory(minimum, t.minor))
        with self.assertRaises(ValueError):
            corner_response(t, "other")
        for k in (0, 0.25, -1):
            with self.assertRaises(ValueError):
                corner_response(t, "harris", k)

    def test_invalid_inputs_and_cancellation(self):
        plane = square()
        for sigma in (0.5, 2.6, float("nan")):
            with self.assertRaises(ValueError):
                structure_tensor(plane, sigma, 1.0)
        with self.assertRaises(TypeError):
            structure_tensor(plane, 1.0, "1")
        with self.assertRaises(ValueError):
            structure_tensor(np.zeros((4, 4, 3), dtype=np.uint8), 1.0, 1.0)
        with self.assertRaises(CancelledError):
            structure_tensor(plane, 1.0, 1.0, cancelled=lambda: True)
        self.assertEqual([support(s) for s in (0.6, 1.0, 1.5, 2.5)], [2, 3, 5, 8])


class LocalMaximaTests(TestCase):
    def test_order_threshold_and_separation(self):
        response = np.zeros((7, 9))
        response[1, 1], response[1, 3], response[5, 7], response[5, 1] = 10, 8, 6, 1
        self.assertEqual(local_maxima(response, 0.5, 1), ((1, 1, 10), (3, 1, 8), (7, 5, 6)))
        self.assertEqual(local_maxima(response, 0.5, 2), ((1, 1, 10), (7, 5, 6)))
        self.assertEqual(len(local_maxima(response, 0.1, 1)), 4)

    def test_plateau_keeps_the_first_pixel(self):
        response = np.zeros((6, 6))
        response[2:4, 2:4] = 5
        self.assertEqual(local_maxima(response, 0.5, 1), ((2, 2, 5),))

    def test_margin_ignores_outer_values(self):
        response = np.zeros((7, 7))
        response[0, 3], response[2, 3] = 100, 4
        self.assertEqual(local_maxima(response, 0.5, 3, margin=1), ((3, 2, 4),))
        self.assertEqual(local_maxima(response, 0.5, 3, margin=4), ())

    def test_no_points_without_positive_response(self):
        self.assertEqual(local_maxima(np.zeros((5, 5)), 0.5, 1), ())
        self.assertEqual(local_maxima(np.full((5, 5), -3.0), 0.5, 1), ())
        self.assertEqual(local_maxima(np.full((5, 5), 1e-12), 0.5, 1), ())
        # Un borde recto deja solo redondeo en λ₂.
        plane = np.full((48, 48), 20, dtype=np.uint8)
        plane[:, 24:] = 220
        self.assertEqual(local_maxima(structure_tensor(plane, 1.0, 1.5).minor, 0.1, 3), ())

    def test_invalid_parameters(self):
        for args in ((0, 1), (1.1, 1), (0.5, 0), (float("nan"), 1), (0.5, 1, -1)):
            with self.assertRaises(ValueError):
                local_maxima(np.zeros((3, 3)), *args)
        with self.assertRaises(TypeError):
            local_maxima(np.zeros((3, 3)), 0.5, 1.5)
        with self.assertRaises(CancelledError):
            local_maxima(np.ones((3, 3)), 0.5, 1, cancelled=lambda: True)
