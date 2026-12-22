"""Pruebas sintéticas de contraste, umbral e histogramas."""

from concurrent.futures import CancelledError
import unittest
from unittest.mock import patch

import numpy as np

from image_processing.adapters import jobs
from image_processing.operations.histogram import histogram
from image_processing.operations.point import contrast, linear_range, sigmoid, threshold


class IntensityTests(unittest.TestCase):
    def test_contrast_midpoint_rounding_and_saturation(self):
        image = np.array([[0, 125, 127, 128, 129, 255]], dtype=np.uint8)
        for percent, expected in (
            (0, [128] * 6),
            (50, [64, 127, 128, 128, 129, 192]),
            (100, [0, 125, 127, 128, 129, 255]),
            (300, [0, 119, 125, 128, 131, 255]),
        ):
            with self.subTest(percent=percent):
                result = jobs.transform(image, "contrast", percent)
                self.assertFalse(np.shares_memory(image, result))
                self.assertEqual(result.dtype, np.uint8)
                np.testing.assert_array_equal(result, [expected])

    def test_threshold_per_channel_and_endpoints(self):
        image = np.array([[[0, 127, 128], [129, 254, 255]]], dtype=np.uint8)
        image.flags.writeable = False
        result = jobs.transform(image, "threshold", 128)
        self.assertFalse(np.shares_memory(image, result))
        self.assertEqual(result.dtype, np.uint8)
        np.testing.assert_array_equal(result, [[[0, 0, 255], [255, 255, 255]]])
        np.testing.assert_array_equal(threshold(image, 0), 255)
        np.testing.assert_array_equal(threshold(image, 255), [[[0, 0, 0], [0, 0, 255]]])
        np.testing.assert_array_equal(contrast(result, 100), result)

    def test_gray_histograms_before_and_after_saturation(self):
        image = np.full((1, 16_385), 250, dtype=np.uint8)
        before = [0] * 250 + [16_385] + [0] * 5
        after = [0] * 255 + [16_385]
        self.assertEqual(jobs.histograms(image, None), ((tuple(before),), None))
        result = jobs.transform(image, "brightness", 20)
        self.assertEqual(jobs.histograms(image, result), ((tuple(before),), (tuple(after),)))

    def test_read_only_strided_rgb_histogram(self):
        image = np.array(
            [[[0, 1, 2], [0, 1, 255]], [[0, 2, 255], [1, 2, 255]]], dtype=np.uint8
        )[:, ::-1]
        image.flags.writeable = False
        counts = histogram(image)
        self.assertIsInstance(counts, tuple)
        red, green, blue = counts
        for channel in counts:
            self.assertIsInstance(channel, tuple)
            self.assertEqual(len(channel), 256)
            self.assertTrue(all(type(value) is int for value in channel))
            self.assertEqual(sum(channel), 4)
        self.assertEqual(red[:2], (3, 1))
        self.assertEqual(green[1:3], (2, 2))
        self.assertEqual((blue[2], blue[255]), (1, 3))

    def test_invalid_parameters(self):
        image = np.zeros((1, 1), dtype=np.uint8)
        for operation, maximum in ((contrast, 300), (threshold, 255), (sigmoid, 100)):
            for value in (True, 1.0, None, "0"):
                with self.subTest(operation=operation, value=value), self.assertRaises(TypeError):
                    operation(image, value)
            for value in (-1, maximum + 1):
                with self.subTest(operation=operation, value=value), self.assertRaises(ValueError):
                    operation(image, value)

    def test_invalid_images_and_cancellation(self):
        for operation, args in (
            (contrast, (0,)), (threshold, (100,)), (sigmoid, (100,)),
            (linear_range, ()), (histogram, ()),
        ):
            with self.subTest(operation=operation):
                with self.assertRaises(TypeError):
                    operation(np.zeros((1, 1), dtype=np.float32), *args)
                with self.assertRaises(ValueError):
                    operation(np.zeros((1, 1, 4), dtype=np.uint8), *args)
                for shape in ((2, 1), (1, 16_385, 3)):
                    image = np.full(shape, 100, dtype=np.uint8)
                    flags = iter((False, True))
                    with self.assertRaises(CancelledError):
                        operation(image, *args, cancelled=lambda: next(flags))
                    np.testing.assert_array_equal(image, 100)

    def test_cancel_second_histogram(self):
        image = np.array([[1]], dtype=np.uint8)
        with patch.object(jobs, "_cancel") as event:
            event.is_set.side_effect = (False, True)
            with self.assertRaises(CancelledError):
                jobs.histograms(image, image)

    def test_sigmoid_endpoints_and_center(self):
        image = np.array([[0, 64, 127, 128, 191, 255]], dtype=np.uint8)
        for beta, expected in (
            (0, [128] * 6),
            (1, [69, 96, 127, 128, 159, 186]),
            (100, [0, 0, 103, 152, 255, 255]),
        ):
            with self.subTest(beta=beta):
                result = jobs.transform(image, "sigmoid", beta)
                self.assertFalse(np.shares_memory(image, result))
                self.assertEqual(result.dtype, np.uint8)
                np.testing.assert_array_equal(result, [expected])

    def test_linear_range_rounding_per_channel(self):
        image = np.array([[[0, 3, 4], [251, 252, 255]]], dtype=np.uint8)
        result = jobs.transform(image, "range", 0)
        self.assertFalse(np.shares_memory(image, result))
        self.assertEqual(result.dtype, np.uint8)
        np.testing.assert_array_equal(result, [[[10, 10, 11], [49, 50, 50]]])
