"""Casos sintéticos de promedio y separación de canales RGB."""

import unittest

import numpy as np

from image_processing.adapters import jobs
from image_processing.operations.color import compose_rgb, extract_channel, to_grayscale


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


class ComposeRGBTests(unittest.TestCase):
    def test_single_pixel_channel_order(self):
        planes = [np.array([[value]], dtype=np.uint8) for value in (217, 238, 174)]
        result = compose_rgb(*planes)
        self.assertEqual(result.dtype, np.uint8)
        np.testing.assert_array_equal(result, [[[217, 238, 174]]])
        for plane in planes:
            self.assertFalse(np.shares_memory(plane, result))

    def test_read_only_strided_planes(self):
        image = np.array(
            [[[0, 255, 1], [255, 0, 255]], [[0, 0, 0], [255, 255, 255]]],
            dtype=np.uint8,
        )
        image.flags.writeable = False
        red, green, blue = (image[::-1, :, i] for i in range(3))
        result = compose_rgb(red, green, blue)
        np.testing.assert_array_equal(result, image[::-1])
        result[0, 0, 0] = 255
        self.assertEqual(red[0, 0], 0)

    def test_rejects_invalid_planes_in_any_position(self):
        valid = np.zeros((2, 3), dtype=np.uint8)
        for invalid, error in (
            (None, TypeError),
            (np.zeros((2, 3), dtype=np.float32), TypeError),
            (np.zeros((0, 3), dtype=np.uint8), ValueError),
            (np.zeros((2, 3, 3), dtype=np.uint8), ValueError),
            (np.zeros((1, 3), dtype=np.uint8), ValueError),
            (np.zeros((2, 1), dtype=np.uint8), ValueError),
        ):
            for index in range(3):
                with self.subTest(index=index, invalid=invalid):
                    planes = [valid, valid, valid]
                    planes[index] = invalid
                    with self.assertRaises(error):
                        compose_rgb(*planes)

    def test_compare_round_trip_and_individual_modes(self):
        image = np.array([[[217, 238, 174], [255, 0, 0], [0, 0, 255]]], dtype=np.uint8)
        image.flags.writeable = False
        result = jobs.convert(image, "compare")
        np.testing.assert_array_equal(result, image)
        self.assertFalse(np.shares_memory(image, result))
        for channel, mode in enumerate(("r", "g", "b")):
            np.testing.assert_array_equal(jobs.convert(image, mode), result[:, :, channel])
        np.testing.assert_array_equal(jobs.convert(image, "gray"), [[210, 85, 85]])
        with self.assertRaises(ValueError):
            jobs.convert(image[:, :, 0], "compare")
