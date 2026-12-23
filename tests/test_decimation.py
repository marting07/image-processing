"""Prefiltro rectangular, rejilla e inspección antes de cuantizar."""

from concurrent.futures import CancelledError
import unittest

import numpy as np

from image_processing.lab.sampling_study import compare, profile_charts, region
from image_processing.operations.decimation import reduce_plane
from image_processing.operations.sampling import decimate


class DecimationTests(unittest.TestCase):
    def test_checkerboard_alias(self):
        plane = np.array([[(x+y) % 2 * 200 for x in range(16)] for y in range(16)], dtype=np.uint8)
        plane.flags.writeable = False
        data = compare(plane, 4, 1)
        np.testing.assert_array_equal(data.values.raw, np.zeros((4, 4)))
        np.testing.assert_allclose(data.values.filtered, 100, atol=1e-9, rtol=0)
        np.testing.assert_array_equal(data.smooth, 100)
        np.testing.assert_array_equal(data.difference, 255)
        self.assertAlmostEqual(data.values.peak, 100)
        self.assertAlmostEqual(data.values.rms, 100)

    def test_rectangular_separable_reference(self):
        horizontal = tuple((x*13+5) % 31 for x in range(32))
        vertical = tuple((y*y+3) % 23 for y in range(16))
        plane = np.array([[x+y for x in horizontal] for y in vertical], dtype=np.uint8)
        for factor in (2, 4, 8):
            for d in range(factor):
                reduced = reduce_plane(plane, factor, d)
                a = decimate(horizontal, factor, d)
                b = decimate(vertical, factor, d)
                expected = [[x+y for x in a.filtered] for y in b.filtered]
                np.testing.assert_allclose(reduced.filtered, expected, rtol=0, atol=1e-9)
                np.testing.assert_array_equal(reduced.raw, plane[d::factor, d::factor])
                self.assertFalse(np.shares_memory(plane, reduced.raw))

    def test_boundary_and_precision(self):
        # El tono de periodo cuatro queda exactamente en el nuevo Nyquist para M = 2.
        plane = np.array([[200, 100, 0, 100]*4]*16, dtype=np.uint8)
        np.testing.assert_allclose(reduce_plane(plane, 2).filtered, 100, atol=1e-9, rtol=0)
        plane = np.array([[0, 1]*8]*16, dtype=np.uint8)
        result = compare(plane, 2, 0)
        self.assertAlmostEqual(result.values.rms, 0.5)
        np.testing.assert_array_equal(result.smooth, 1)
        np.testing.assert_array_equal(result.difference, 2)

    def test_profile_normalization(self):
        row = (4, 3, 2, 3)*32
        graphs = profile_charts(row, 2, 0, 8, spectrum=True)
        self.assertAlmostEqual(graphs.first.series[0][31], 0.5)
        self.assertAlmostEqual(graphs.second.series[0][31], 1)
        self.assertLess(max(graphs.second.series[1]), 1e-9)
        self.assertEqual(graphs.second.axis[-1], 32)
        graphs = profile_charts(row, 4, 3, 8, spectrum=False)
        self.assertEqual(graphs.marks, tuple(range(3, 128, 4)))
        self.assertEqual(graphs.first.series[1][3::4], row[3::4])

    def test_bounds_and_cancel(self):
        plane = np.zeros((16, 32), dtype=np.uint8)
        self.assertEqual(region(plane, 31, 0, 16)[:2], (16, 0))
        with self.assertRaises(ValueError):
            region(plane, 0, 0, 32)
        for factor, phase in ((1, 0), (2, -1), (4, 4)):
            with self.assertRaises(ValueError):
                reduce_plane(plane, factor, phase)
        with self.assertRaises(TypeError):
            reduce_plane(plane, 2, True)
        for bad in (plane[1:], plane[:1], np.zeros((16, 16, 3), dtype=np.uint8)):
            with self.assertRaises(ValueError):
                reduce_plane(bad, 2)
        with self.assertRaises(CancelledError):
            reduce_plane(plane, 2, cancelled=lambda: True)
