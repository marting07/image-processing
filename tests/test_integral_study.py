"""Ejemplo 4.7.1, escalas e inspección de rectángulos en la práctica 7E."""

from concurrent.futures import CancelledError
import unittest
from unittest.mock import patch

import numpy as np

from image_processing.lab.integral_study import inspect_region, study


class IntegralStudyTests(unittest.TestCase):
    def test_example_matches_all_prefixes_and_clipped_boxes(self):
        result = study(None, "example", 1, 1)
        self.assertEqual(result.table.dtype, np.int64)
        self.assertEqual(result.sums.dtype, np.int64)
        self.assertEqual(result.table.shape, (6, 8))
        for y in range(6):
            for x in range(8):
                self.assertEqual(result.table[y, x], y * x)
        edge = [4, 6, 6, 6, 6, 6, 4]
        middle = [6, 9, 9, 9, 9, 9, 6]
        np.testing.assert_array_equal(result.sums, [edge, middle, middle, middle, edge])
        self.assertEqual(result.peak, 9)
        np.testing.assert_array_equal(result.mean_view, np.ones((5, 7), dtype=np.uint8))
        for view in (result.plane, result.prefix_view, result.sum_view, result.mean_view):
            self.assertEqual(view.dtype, np.uint8)
            self.assertEqual(view.shape, (5, 7))

    def test_reversed_read_only_input_and_independent_scales(self):
        image = np.array([[6, 5, 4], [3, 2, 1]], dtype=np.uint8)[::-1, ::-1]
        image.flags.writeable = False
        result = study(image, "image", 1, 0)
        self.assertIs(type(result.peak), int)
        self.assertEqual(result.peak, 15)
        np.testing.assert_array_equal(result.prefix_view, [[12, 36, 73], [61, 146, 255]])
        np.testing.assert_array_equal(result.sum_view, [[51, 102, 85], [153, 255, 187]])
        np.testing.assert_array_equal(result.mean_view, [[2, 2, 3], [5, 5, 6]])
        result.mean_view[1, 1] = 0
        self.assertEqual(result.plane[1, 1], 5)
        self.assertEqual(image[1, 1], 5)

    def test_inclusive_inspection_uses_unscaled_values(self):
        image = np.array([[1, 2, 3], [4, 5, 6]], dtype=np.uint8)
        result = study(image, "image", 0, 0)
        region = inspect_region(result, 1, 1, 2, 1)
        self.assertEqual(region.terms, (21, 6, 5, 1))
        self.assertEqual(region.total, 11)
        self.assertEqual(region.direct, 11)
        self.assertEqual(region.area, 2)
        self.assertEqual(region.mean, 5.5)
        self.assertEqual(inspect_region(result, 0, 0, 2, 1).terms, (21, 0, 0, 0))
        for y in (0, 1):
            for x in (0, 2):
                pixel = inspect_region(result, x, y, x, y)
                self.assertEqual(pixel.area, 1)
                self.assertEqual(pixel.direct, image[y, x])
                self.assertEqual(pixel.total, pixel.direct)

    def test_rgb_and_half_up_display(self):
        image = np.array([[[255, 0, 0], [170, 170, 170]]], dtype=np.uint8)
        result = study(image, "image", 0, 0)
        np.testing.assert_array_equal(result.plane, [[85, 170]])
        np.testing.assert_array_equal(result.mean_view, result.plane)
        np.testing.assert_array_equal(result.sum_view, [[128, 255]])
        result = study(np.array([[2], [2]], dtype=np.uint8), "image", 0, 1)
        np.testing.assert_array_equal(result.prefix_view, [[128], [255]])
        np.testing.assert_array_equal(result.mean_view, [[2], [2]])

    def test_zero_scales_and_oversized_window(self):
        image = np.zeros((1, 1), dtype=np.uint8)
        result = study(image, "image", 3, 7)
        self.assertEqual(result.peak, 0)
        for view in (result.prefix_view, result.sum_view, result.mean_view):
            np.testing.assert_array_equal(view, image)
        image = np.array([[255, 254], [200, 253]], dtype=np.uint8)
        result = study(image, "image", 3, 7)
        self.assertEqual(result.peak, 962)
        np.testing.assert_array_equal(result.mean_view, [[241, 241], [241, 241]])

    def test_unknown_scene_and_cancellation_during_calculation_and_views(self):
        with self.assertRaises(ValueError):
            study(None, "unknown", 1, 1)
        with self.assertRaises(CancelledError):
            study(None, "example", 1, 1, cancelled=lambda: True)
        result = study(None, "example", 1, 1)
        with (
            patch("image_processing.lab.integral_study.integral_image", return_value=result.table),
            patch("image_processing.lab.integral_study.box_sums", return_value=result.sums),
        ):
            for row in (1, 6):
                checks = iter([False] * row + [True])
                with self.assertRaises(CancelledError):
                    study(None, "example", 1, 1, cancelled=lambda: next(checks))
