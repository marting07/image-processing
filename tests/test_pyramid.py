import unittest
from concurrent.futures import CancelledError

import numpy as np

from image_processing.operations.pyramid import pyramid, sample


class PyramidTests(unittest.TestCase):
    def test_odd_dimensions_replicated_corner_and_even_centers(self):
        plane = np.zeros((33, 35), dtype=np.uint8)
        plane[0, 0] = 128
        plane[16, 20] = 64
        plane.flags.writeable = False
        first, reduced = pyramid(plane)
        self.assertIs(first, plane)
        self.assertEqual(reduced.shape, (17, 18))
        self.assertEqual(reduced.dtype, np.float64)
        self.assertEqual(reduced[0, 0], 128 * (11 / 16) ** 2)
        self.assertEqual(reduced[8, 10], 64 * (6 / 16) ** 2)
        self.assertEqual(reduced[9, 11], 64 / 256)

    def test_limits_include_original_and_stop_on_short_axis(self):
        plane = np.full((64, 97), 255, dtype=np.uint8)
        self.assertEqual(len(pyramid(plane, levels=1)), 1)
        self.assertEqual(len(pyramid(plane, levels=2)), 2)
        planes = pyramid(plane)
        self.assertEqual([p.shape for p in planes], [(64, 97), (32, 49), (16, 25)])
        np.testing.assert_array_equal(planes[-1], 255)
        self.assertEqual(len(pyramid(plane[:31])), 1)

    def test_invalid_levels_and_channels(self):
        plane = np.zeros((32, 32), dtype=np.uint8)
        for levels in (True, 1.5):
            with self.assertRaises(TypeError):
                pyramid(plane, levels=levels)
        for levels in (0, 6):
            with self.assertRaises(ValueError):
                pyramid(plane, levels=levels)
        with self.assertRaises(ValueError):
            pyramid(np.zeros((32, 32, 3), dtype=np.uint8))

    def test_cancel_during_second_pass(self):
        checks = iter([False] * 32 + [True])
        with self.assertRaises(CancelledError):
            pyramid(np.zeros((32, 32), dtype=np.uint8), lambda: next(checks))

    def test_bilinear_preserves_fractions(self):
        for dtype in (np.uint8, np.float64):
            source = memoryview(np.array([[0, 10], [20, 30]], dtype=dtype))
            self.assertEqual(sample(source, 0.25, 0.5), 12.5)
