"""Casos de triangulación y cuantización de profundidad."""

from concurrent.futures import CancelledError
import math
import unittest

import numpy as np

from image_processing.operations.depth import depth_map, distance


class DepthTests(unittest.TestCase):
    def test_metric_scale_and_linear_view(self):
        data = np.array([[1, 2, 4], [0, -1, 4]], dtype=np.int16)
        data.flags.writeable = False
        result = depth_map(data[:, ::-1], focal=800, baseline=50)
        self.assertEqual(result.meters.dtype, np.float64)
        self.assertEqual(result.view.dtype, np.uint8)
        self.assertEqual((result.count, result.near, result.far), (4, 10, 40))
        np.testing.assert_array_equal(
            result.meters, [[10, 20, 40], [10, math.nan, math.nan]]
        )
        np.testing.assert_array_equal(result.view, [[255, 170, 1], [255, 0, 0]])
        self.assertEqual(distance(data[0, 1], 800, 50), 20)

    def test_default_calibration_and_limits(self):
        result = depth_map(np.array([[1, 64]], dtype=np.int16))
        self.assertEqual(result.near, 42 / 64)
        self.assertEqual(result.far, 42)
        np.testing.assert_array_equal(result.view, [[1, 255]])

    def test_constant_depth(self):
        result = depth_map(np.array([[7, 0, 7]], dtype=np.int16))
        self.assertEqual((result.count, result.near, result.far), (2, 6, 6))
        np.testing.assert_array_equal(result.view, [[255, 0, 255]])

    def test_no_finite_depth(self):
        result = depth_map(np.array([[-1, 0]], dtype=np.int16))
        self.assertEqual((result.count, result.near, result.far), (0, None, None))
        np.testing.assert_array_equal(result.view, [[0, 0]])
        for x, d in enumerate((-1, 0)):
            self.assertTrue(math.isnan(result.meters[0, x]))
            self.assertTrue(math.isnan(distance(d, 700, 60)))

    def test_invalid_calibration_even_without_matches(self):
        data = np.zeros((1, 1), dtype=np.int16)
        for value in (0, -1, math.nan, math.inf, 10**400):
            with self.assertRaises(ValueError):
                depth_map(data, focal=value)
            with self.assertRaises(ValueError):
                distance(1, 700, value)
        with self.assertRaises(TypeError):
            depth_map(data, baseline=True)
        with self.assertRaises(ValueError):
            depth_map(data, focal=1e308, baseline=1e308)

    def test_invalid_disparities(self):
        for bad in (None, np.zeros((1, 1), dtype=np.uint8)):
            with self.assertRaises(TypeError):
                depth_map(bad)
        for shape in ((1,), (0, 1), (1, 2, 3)):
            with self.assertRaises(ValueError):
                depth_map(np.zeros(shape, dtype=np.int16))
        for d in (-2, 65):
            with self.assertRaises(ValueError):
                depth_map(np.array([[d]], dtype=np.int16))
        with self.assertRaises(TypeError):
            distance(1.5, 700, 60)

    def test_cancel_each_pass(self):
        for checks in ([True], [False, True]):
            with self.assertRaises(CancelledError):
                depth_map(np.ones((1, 1), dtype=np.int16), cancelled=iter(checks).__next__)
