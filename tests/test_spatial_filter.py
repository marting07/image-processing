"""Convolución circular separable frente a una suma bidimensional directa."""

from concurrent.futures import CancelledError
from math import comb
import unittest

import numpy as np

from image_processing.operations.spatial_filter import spatial_filter


def direct(plane, kind, size, high):
    height, width = plane.shape
    coefficients = [1 if kind == "mean" else comb(size - 1, i) for i in range(size)]
    divisor = size ** 2 if kind == "mean" else 4 ** (size - 1)
    result = np.empty(plane.shape, dtype=np.float64)
    for y in range(height):
        for x in range(width):
            total = 0
            for i, a in enumerate(coefficients):
                for j, b in enumerate(coefficients):
                    yy = (y + i - size // 2) % height
                    xx = (x + j - size // 2) % width
                    total += int(plane[yy, xx]) * a * b
            low = total / divisor
            result[y, x] = int(plane[y, x]) - low if high else low
    return result


class SpatialFilterTests(unittest.TestCase):
    def test_corner_wrap_and_signed_residual(self):
        plane = np.zeros((4, 5), dtype=np.uint8)
        plane[0, 0] = 180
        expected = np.array([[20, 20, 0, 0, 20], [20, 20, 0, 0, 20],
                             [0, 0, 0, 0, 0], [20, 20, 0, 0, 20]])
        np.testing.assert_array_equal(spatial_filter(plane, "mean", False, size=3), expected)
        high = spatial_filter(plane, "mean", True, size=3)
        self.assertEqual(high[0, 0], 160)
        self.assertEqual(high[-1, -1], -20)

    def test_direct_sum_including_repeated_neighbors(self):
        source = np.array([[255, 27, 189], [213, 41, 3]], dtype=np.uint8)
        source.flags.writeable = False
        for plane in (source[:, ::-1], source[:1], source[:, :1], source[:1, :1]):
            for kind in ("mean", "binomial"):
                for size in (1, 3, 5, 15):
                    for high in (False, True):
                        with self.subTest(shape=plane.shape, kind=kind, size=size, high=high):
                            output = spatial_filter(plane, kind, high, size=size)
                            self.assertEqual(output.dtype, np.float64)
                            np.testing.assert_array_equal(output, direct(plane, kind, size, high))

    def test_default_preserves_fraction(self):
        plane = np.zeros((5, 5), dtype=np.uint8)
        plane[2, 2] = 1
        self.assertEqual(spatial_filter(plane, "mean", False)[0, 0], 1 / 25)

    def test_invalid_parameters(self):
        plane = np.zeros((2, 3), dtype=np.uint8)
        for invalid in (plane[:0], np.zeros((2, 3, 3), dtype=np.uint8)):
            with self.assertRaises(ValueError):
                spatial_filter(invalid, "mean", False)
        with self.assertRaises(TypeError):
            spatial_filter(plane.astype(float), "mean", False)
        with self.assertRaises(TypeError):
            spatial_filter(plane, "mean", 1)
        with self.assertRaises(ValueError):
            spatial_filter(plane, "unknown", True)
        for size in (-1, 2, 17):
            with self.assertRaises(ValueError):
                spatial_filter(plane, "mean", True, size=size)
        with self.assertRaises(TypeError):
            spatial_filter(plane, "mean", False, size=True)

    def test_cancel_during_work(self):
        plane = np.zeros((16, 512), dtype=np.uint8)
        checks = iter([False] * 10 + [True])
        with self.assertRaises(CancelledError):
            spatial_filter(plane, "binomial", True, cancelled=lambda: next(checks))
