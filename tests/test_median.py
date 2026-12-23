"""Casos de control del filtro de mediana de 7.9."""

from concurrent.futures import CancelledError
import unittest

import numpy as np

from image_processing.operations.median import compare_filters, impulse_noise, window_values


class ImpulseNoiseTests(unittest.TestCase):
    def test_two_draws_per_pixel_in_row_order(self):
        plane = np.array([[11, 12, 13, 14], [15, 16, 17, 18]], dtype=np.uint8)
        original = plane.copy()
        result = impulse_noise(plane, 0.5, seed=42)
        self.assertEqual(result.image.dtype, np.uint8)
        self.assertEqual((result.salt, result.pepper), (1, 3))
        np.testing.assert_array_equal(result.image, [[11, 0, 13, 14], [0, 255, 0, 18]])
        np.testing.assert_array_equal(plane, original)
        repeat = impulse_noise(plane, 0.5, seed=42)
        np.testing.assert_array_equal(repeat.image, result.image)

    def test_endpoints_count_assignments_even_when_pixels_match(self):
        plane = np.array([[0, 0, 255, 0]], dtype=np.uint8)
        clean = impulse_noise(plane, 0)
        self.assertEqual((clean.salt, clean.pepper), (0, 0))
        np.testing.assert_array_equal(clean.image, plane)
        clean.image[0, 0] = 80
        self.assertEqual(plane[0, 0], 0)
        full = impulse_noise(plane, 1, seed=42)
        self.assertEqual((full.salt, full.pepper), (1, 3))
        np.testing.assert_array_equal(full.image, plane)

    def test_invalid_parameters(self):
        plane = np.array([[50]], dtype=np.uint8)
        for probability in (-0.1, 1.1, float("nan"), float("inf")):
            with self.assertRaises(ValueError):
                impulse_noise(plane, probability)
        for invalid in (True, None, "1"):
            with self.assertRaises(TypeError):
                impulse_noise(plane, invalid)
            with self.assertRaises(TypeError):
                impulse_noise(plane, 0.01, seed=invalid)


class MedianTests(unittest.TestCase):
    def test_descending_order_and_lower_median_on_clipped_edges(self):
        plane = np.array([[9, 1, 4], [2, 8, 3], [7, 5, 6]], dtype=np.uint8)
        result = compare_filters(plane, 3)
        self.assertEqual(result.median.dtype, np.uint8)
        self.assertEqual(result.mean.dtype, np.float64)
        for x, y, expected, median, mean in (
            (1, 1, (9, 8, 7, 6, 5, 4, 3, 2, 1), 5, 5),
            (0, 0, (9, 8, 2, 1), 2, 5),
            (1, 0, (9, 8, 4, 3, 2, 1), 3, 27 / 6),
            (2, 1, (8, 6, 5, 4, 3, 1), 4, 27 / 6),
        ):
            self.assertEqual(window_values(plane, x, y, 3), expected)
            self.assertEqual(result.median[y, x], median)
            self.assertEqual(result.mean[y, x], mean)

    def test_isolated_impulse_and_step_edge(self):
        plane = np.array([[20, 20, 20, 200, 200]] * 3, dtype=np.uint8)
        plane[1, 1] = 255
        result = compare_filters(plane, 3)
        np.testing.assert_array_equal(result.median[1], [20, 20, 20, 200, 200])
        self.assertEqual(result.mean[1, 1], (8 * 20 + 255) / 9)
        self.assertEqual(result.mean[1, 3], 140)
        self.assertEqual(plane[1, 1], 255)

    def test_single_row_read_only_view(self):
        plane = np.array([[255, 0, 10, 10]], dtype=np.uint8)[:, ::-1]
        plane.flags.writeable = False
        identity = compare_filters(plane, 1)
        np.testing.assert_array_equal(identity.median, plane)
        np.testing.assert_array_equal(identity.mean, plane)
        identity.median[0, 0] = 22
        self.assertEqual(plane[0, 0], 10)
        for size in (5, 7):
            result = compare_filters(plane, size)
            self.assertEqual(window_values(plane, 1, 0, size), (255, 10, 10, 0))
            self.assertEqual(result.median[0, 1], 10)
            self.assertEqual(result.mean[0, 1], 275 / 4)

    def test_full_window_with_49_samples(self):
        plane = np.array([[7 * y + x for x in range(7)] for y in range(7)], dtype=np.uint8)
        self.assertEqual(window_values(plane, 3, 3, 7), tuple(range(48, -1, -1)))
        self.assertEqual(compare_filters(plane, 7).median[3, 3], 24)

    def test_invalid_windows(self):
        plane = np.array([[7]], dtype=np.uint8)
        for size, error in ((0, ValueError), (2, ValueError), (9, ValueError),
                            (True, TypeError), (3.0, TypeError)):
            with self.assertRaises(error):
                compare_filters(plane, size)
            with self.assertRaises(error):
                window_values(plane, 0, 0, size)
        for x, y in ((-1, 0), (0, 1)):
            with self.assertRaises(ValueError):
                window_values(plane, x, y, 3)
        with self.assertRaises(TypeError):
            window_values(plane, False, 0, 3)

    def test_only_nonempty_uint8_planes(self):
        for operation, parameter in ((impulse_noise, 0.5), (compare_filters, 3)):
            with self.assertRaises(TypeError):
                operation(np.empty((1, 1), dtype=np.float64), parameter)
            for shape in ((0, 1), (1, 1, 3)):
                with self.assertRaises(ValueError):
                    operation(np.empty(shape, dtype=np.uint8), parameter)

    def test_cancel_during_long_row(self):
        plane = np.array([[40] * 513], dtype=np.uint8)
        for operation, parameter in ((impulse_noise, 1), (compare_filters, 3)):
            checks = iter((False, True))
            with self.assertRaises(CancelledError):
                operation(plane, parameter, cancelled=lambda: next(checks))
            np.testing.assert_array_equal(plane, [[40] * 513])
