"""Pruebas del contrato público de imágenes."""

import unittest

import numpy as np

from image_processing.core.image import validate_image


class ValidateImageTests(unittest.TestCase):
    def test_accepts_grayscale_and_rgb_without_mutation(self):
        for shape in ((1, 1), (2, 3), (1, 1, 3), (3, 2, 3)):
            with self.subTest(shape=shape):
                image = np.zeros(shape, dtype=np.uint8)
                image.flat[-1] = 255
                before = image.copy()
                self.assertIsNone(validate_image(image))
                self.assertEqual(image.shape, shape)
                self.assertEqual(image.dtype, np.uint8)
                self.assertTrue(image.flags.writeable)
                np.testing.assert_array_equal(image, before)

    def test_accepts_read_only_noncontiguous_views(self):
        for shape in ((2, 4), (2, 4, 3)):
            with self.subTest(shape=shape):
                source = np.zeros(shape, dtype=np.uint8)
                image = source[:, ::2]
                image.flags.writeable = False
                self.assertIsNone(validate_image(image))
                self.assertFalse(image.flags.writeable)
                self.assertTrue(np.shares_memory(source, image))

    def test_rejects_non_arrays_without_conversion(self):
        for value in (None, [[1, 2]], b"abc", np.uint8(1)):
            with self.subTest(value=value):
                with self.assertRaisesRegex(TypeError, "ndarray"):
                    validate_image(value)

    def test_rejects_other_pixel_types(self):
        for dtype in (bool, np.int8, np.uint16, np.float32, np.float64, object):
            with self.subTest(dtype=dtype):
                image = np.zeros((2, 3), dtype=dtype)
                with self.assertRaisesRegex(TypeError, "uint8"):
                    validate_image(image)

    def test_rejects_invalid_dimensions_and_channel_counts(self):
        for shape in ((), (3,), (2, 3, 0), (2, 3, 1), (2, 3, 2), (2, 3, 4), (1, 2, 3, 3)):
            with self.subTest(shape=shape):
                with self.assertRaisesRegex(ValueError, "forma"):
                    validate_image(np.zeros(shape, dtype=np.uint8))

    def test_rejects_empty_spatial_dimensions(self):
        for shape in ((0, 0), (0, 3), (2, 0), (0, 3, 3), (2, 0, 3)):
            with self.subTest(shape=shape):
                with self.assertRaisesRegex(ValueError, "altura.*ancho"):
                    validate_image(np.zeros(shape, dtype=np.uint8))
