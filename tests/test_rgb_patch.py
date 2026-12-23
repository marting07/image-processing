"""Inspección de tripletas RGB en coordenadas del original."""

from dataclasses import FrozenInstanceError
import unittest

import numpy as np

from image_processing.lab.representation import EXAMPLE_P3, sample_p3


class RGBPatchTests(unittest.TestCase):
    def test_example_and_canonical_text(self):
        rgb = np.array([
            [[255, 0, 0], [0, 255, 0], [0, 0, 255]],
            [[0, 0, 0], [128, 128, 128], [255, 255, 255]],
        ], dtype=np.uint8)
        text = sample_p3(rgb, 1, 1).text
        self.assertEqual(text, "P3\n3 2\n255\n255 0 0 0 255 0 0 0 255\n"
                               "0 0 0 128 128 128 255 255 255\n")
        self.assertTrue(EXAMPLE_P3.isascii())
        self.assertIn("#", EXAMPLE_P3)
        data = [line for line in EXAMPLE_P3.splitlines() if not line.startswith("#")]
        self.assertEqual(data, text.splitlines())

    def test_center_and_corners_in_reversed_read_only_view(self):
        image = np.arange(4 * 6 * 3, dtype=np.uint8).reshape(4, 6, 3)[::-1, ::-1]
        image.flags.writeable = False
        for x, y, left, top in [
            (3, 2, 2, 1), (0, 0, 0, 0), (5, 0, 3, 0),
            (0, 3, 0, 2), (5, 3, 3, 2),
        ]:
            with self.subTest(x=x, y=y):
                patch = sample_p3(image, x, y)
                self.assertEqual((patch.x, patch.y), (left, top))
                np.testing.assert_array_equal(
                    patch.pixels, image[top:top + 2, left:left + 3]
                )

    def test_small_dimensions(self):
        for width, height, columns, rows in [
            (1, 1, 1, 1), (1, 4, 1, 2), (2, 2, 2, 2), (5, 1, 3, 1),
        ]:
            with self.subTest(width=width, height=height):
                image = np.zeros((height, width, 3), dtype=np.uint8)
                patch = sample_p3(image, width - 1, height - 1)
                self.assertEqual((patch.x, patch.y), (width - columns, height - rows))
                self.assertEqual(patch.pixels.shape, (rows, columns, 3))
                self.assertEqual(patch.text.splitlines()[1], f"{columns} {rows}")

    def test_independent_read_only_copy(self):
        image = np.array([[[3, 42, 254]]], dtype=np.uint8)
        patch = sample_p3(image, 0, 0)
        image[0, 0] = 0
        self.assertEqual(patch.pixels.dtype, np.uint8)
        np.testing.assert_array_equal(patch.pixels, [[[3, 42, 254]]])
        self.assertEqual(patch.text, "P3\n1 1\n255\n3 42 254\n")
        with self.assertRaises(ValueError):
            patch.pixels[0, 0] = 1
        with self.assertRaises(FrozenInstanceError):
            patch.x = 2

    def test_invalid_images_and_coordinates(self):
        image = np.zeros((2, 3, 3), dtype=np.uint8)
        with self.assertRaises(ValueError):
            sample_p3(image[:, :, 0], 0, 0)
        with self.assertRaises(TypeError):
            sample_p3(image.astype(float), 0, 0)
        for x, y in [(-1, 0), (3, 0), (0, -1), (0, 2)]:
            with self.subTest(x=x, y=y), self.assertRaises(ValueError):
                sample_p3(image, x, y)
        for value in (False, 1.0, np.int64(0), np.bool_(True), "1", None):
            for x, y in [(value, 0), (0, value)]:
                with self.subTest(x=x, y=y), self.assertRaises(TypeError):
                    sample_p3(image, x, y)
