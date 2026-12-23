"""Correspondencias sintéticas y controles independientes de la estimación."""

import math
import unittest

from image_processing.operations.homography import estimate_homography, reprojection_rmse
from image_processing.operations.matrix import IDENTITY
from image_processing.operations.nullspace import smallest_right_vector

CORNERS = [(0, 0), (60, 0), (60, 40), (0, 40)]
RESERVED = [(7, 12), (34, 19), (51, 33)]


def transform(points):
    result = []
    for x, y in points:
        w = 1 + x / 80 - y / 120
        result.append(((2 * x + y + 7) / w, (y - x / 4 - 3) / w))
    return result


class NullspaceTests(unittest.TestCase):
    def test_rectangular_system_across_scales(self):
        for k in (1e-120, 1, 1e120):
            vector, values = smallest_right_vector([(k, 0, k), (0, k, k)])
            x, y, z = vector
            self.assertAlmostEqual(math.hypot(*vector), 1)
            self.assertAlmostEqual(x + z, 0)
            self.assertAlmostEqual(y + z, 0)
            for actual, expected in zip(values, (math.sqrt(3), 1, 0), strict=True):
                self.assertAlmostEqual(actual / k, expected)

    def test_rejects_invalid_matrices(self):
        for rows in ([], [[]], [[1], [2, 3]], [[math.inf]], [[False]]):
            with self.subTest(rows=rows), self.assertRaises(ValueError):
                smallest_right_vector(rows)


class HomographyTests(unittest.TestCase):
    def test_four_exact_pairs_predict_other_points(self):
        fit = estimate_homography(CORNERS, transform(CORNERS))
        self.assertEqual(len(fit.singular_values), 9)
        self.assertLess(fit.singular_values[-1], 1e-13)
        self.assertLess(fit.rmse, 1e-11)
        self.assertLess(reprojection_rmse(fit.matrix, RESERVED, transform(RESERVED)), 1e-11)

    def test_overdetermined_noisy_pairs(self):
        src = CORNERS + [(10, 30), (17, 9), (23, 21), (43, 37)]
        dst = [(u + (-1)**i * 0.04, v + (i % 3 - 1) * 0.03)
               for i, (u, v) in enumerate(transform(src))]
        fit = estimate_homography(src, dst)
        self.assertGreater(fit.singular_values[-1], 0)
        self.assertGreater(fit.rmse, 0.01)
        self.assertLess(fit.rmse, 0.06)
        self.assertLess(reprojection_rmse(fit.matrix, RESERVED, transform(RESERVED)), 0.08)

    def test_different_coordinate_scales_and_offset(self):
        def shifted(points):
            return [(1e8 + x / 8, -1e8 + y / 8) for x, y in points]

        src = shifted(CORNERS)
        dst = [(2 * x + 9, y - 4) for x, y in CORNERS]
        fit = estimate_homography(src, dst)
        expected = [(2 * x + 9, y - 4) for x, y in RESERVED]
        self.assertLess(reprojection_rmse(fit.matrix, shifted(RESERVED), expected), 1e-5)

    def test_zero_bottom_right_coefficient(self):
        src = [(x + 10, y) for x, y in CORNERS]
        fit = estimate_homography(src, [(1 / x, y / x) for x, y in src])
        self.assertLess(reprojection_rmse(fit.matrix, [(20, 10)], [(0.05, 0.5)]), 1e-12)

    def test_degenerate_configurations_in_either_plane(self):
        for bad in (CORNERS[:3] + CORNERS[:1], [(i, i) for i in range(4)],
                    [(0, 0), (1, 1), (2, 2), (0, 1)],
                    [(0, 0), (1, 0), (1, 1e-13), (0, 1e-13)]):
            for src, dst in ((bad, CORNERS), (CORNERS, bad)):
                with self.subTest(src=src, dst=dst), self.assertRaises(ValueError):
                    estimate_homography(src, dst)

    def test_invalid_correspondences(self):
        for bad in (CORNERS[:3], CORNERS + RESERVED, [(1, 2, 3)] * 4,
                    [(1, math.nan)] * 4, [(False, 1)] * 4, [None] * 4):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                estimate_homography(CORNERS, bad)
        with self.assertRaises(ValueError):
            estimate_homography(RESERVED, RESERVED)

    def test_rmse_per_point_and_horizon(self):
        error = reprojection_rmse(IDENTITY, [(0, 0), (1, 1)], [(3, 4), (1, 1)])
        self.assertAlmostEqual(error, 5 / math.sqrt(2))
        with self.assertRaises(ValueError):
            reprojection_rmse(((1, 0, 0), (0, 1, 0), (1, 0, -1)), [(1, 0)], [(0, 0)])
