"""Casos sintéticos de promedio y separación de canales RGB."""

import unittest

import numpy as np

from image_processing.operations.color import extract_channel, to_grayscale


class ColorTests(unittest.TestCase):
    def test_grayscale_rounding_and_full_range(self):
        image = np.array(
            [
                [[255, 0, 0], [255, 255, 255], [255, 255, 0]],
                [[0, 0, 0], [0, 0, 1], [0, 0, 2]],
            ],
            dtype=np.uint8,
        )
        before = image.copy()
        image.flags.writeable = False
        gray = to_grayscale(image)
        self.assertEqual(gray.dtype, np.uint8)
        np.testing.assert_array_equal(gray, [[85, 255, 170], [0, 0, 1]])
        gray[0, 0] = 0
        np.testing.assert_array_equal(image, before)

    def test_gray_input_is_copied(self):
        image = np.array([[180]], dtype=np.uint8)
        gray = to_grayscale(image)
        np.testing.assert_array_equal(gray, image)
        gray[0, 0] = 0
        self.assertEqual(image[0, 0], 180)

    def test_channels_from_noncontiguous_read_only_rgb(self):
        image = np.array([[[1, 2, 3], [4, 5, 6]]], dtype=np.uint8)[:, ::-1]
        image.flags.writeable = False
        for channel, expected in enumerate(([4, 1], [5, 2], [6, 3])):
            with self.subTest(channel=channel):
                plane = extract_channel(image, channel)
                self.assertEqual(plane.dtype, np.uint8)
                np.testing.assert_array_equal(plane, [expected])
                plane[0, 0] = 0
                self.assertEqual(image[0, 0, channel], expected[0])

    def test_invalid_channel_or_grayscale_source(self):
        rgb = np.zeros((1, 1, 3), dtype=np.uint8)
        for channel in (-1, 3):
            with self.assertRaises(ValueError):
                extract_channel(rgb, channel)
        for channel in (False, 1.0, "R"):
            with self.assertRaises(TypeError):
                extract_channel(rgb, channel)
        with self.assertRaises(ValueError):
            extract_channel(np.zeros((1, 1), dtype=np.uint8), 0)

    def test_both_operations_enforce_image_contract(self):
        for operation, args in ((to_grayscale, ()), (extract_channel, (0,))):
            with self.subTest(operation=operation.__name__):
                with self.assertRaises(TypeError):
                    operation(np.zeros((1, 1, 3), dtype=np.float32), *args)
                with self.assertRaises(ValueError):
                    operation(np.zeros((1, 1, 4), dtype=np.uint8), *args)

    def test_cancel_at_row_boundary(self):
        from concurrent.futures import CancelledError

        image = np.full((2, 3, 3), 255, dtype=np.uint8)
        flags = iter([False, True])
        with self.assertRaises(CancelledError):
            to_grayscale(image, cancelled=lambda: next(flags))
        np.testing.assert_array_equal(image, 255)
