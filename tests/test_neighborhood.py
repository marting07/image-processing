"""Compara las dos pasadas del filtro con ventanas bidimensionales directas."""

from concurrent.futures import CancelledError
from math import comb
import unittest

import numpy as np

from image_processing.operations.neighborhood import border_index, filter_image, weights


def _resolve(i, length, border):
    while not 0 <= i < length:
        if border == "zero":
            return None
        if border == "replicate" or length == 1:
            return max(0, min(i, length - 1))
        i = -i if i < 0 else 2 * (length - 1) - i
    return i


def _direct(image, kind, size, border):
    result = np.empty(image.shape, dtype=np.uint8)
    height, width = image.shape[:2]
    kernel = [1 if kind == "mean" else comb(size - 1, i) for i in range(size)]
    for y in range(height):
        for x in range(width):
            for channel in ((),) if image.ndim == 2 else ((0,), (1,), (2,)):
                total = divisor = 0
                for j, vertical in enumerate(kernel):
                    yy = _resolve(y + j - size // 2, height, border)
                    for i, horizontal in enumerate(kernel):
                        xx = _resolve(x + i - size // 2, width, border)
                        weight = vertical * horizontal
                        divisor += weight
                        if xx is not None and yy is not None:
                            total += weight * int(image[(yy, xx) + channel])
                result[(y, x) + channel] = int(total / divisor + 0.5)
    return result


class NeighborhoodTests(unittest.TestCase):
    def test_weights(self):
        for size in range(1, 16, 2):
            self.assertEqual(weights("mean", size), (1,) * size)
            expected = tuple(comb(size - 1, i) for i in range(size))
            self.assertEqual(weights("binomial", size), expected)

    def test_border_indices(self):
        for length in (1, 2, 5):
            for border in ("zero", "replicate", "reflect"):
                for i in range(-20, 21):
                    self.assertEqual(border_index(i, length, border), _resolve(i, length, border))

    def test_impulse_and_constant(self):
        image = np.zeros((5, 5), dtype=np.uint8)
        image[2, 2] = 180
        expected = np.zeros((5, 5), dtype=np.uint8)
        expected[1:4, 1:4] = 20
        np.testing.assert_array_equal(filter_image(image, "mean", 3, "zero"), expected)
        image.fill(90)
        self.assertEqual(filter_image(image, "mean", 3, "zero")[0, 0], 40)
        np.testing.assert_array_equal(filter_image(image, "mean", 3, "replicate"), image)

    def test_round_once_and_use_large_integers(self):
        # Con una muestra, el peso central binomial es 4/16.
        for value, expected in ((1, 0), (2, 1)):
            image = np.array([[value]], dtype=np.uint8)
            result = filter_image(image, "binomial", 3, "zero")
            self.assertEqual(result[0, 0], expected)
        white = np.array([[255]], dtype=np.uint8)
        np.testing.assert_array_equal(filter_image(white, "binomial", 15, "reflect"), white)

    def test_strided_read_only_views_and_sampled_centers(self):
        data = np.empty((5, 6, 3), dtype=np.uint8)
        for i in range(90):
            data.flat[i] = (29 * i) % 256
        for image in (data[::-2, ::2, ::-1], data[::-1, ::2, 1], data[:1], data[:, :1, 2]):
            before = image.copy()
            image.flags.writeable = False
            for kind in ("mean", "binomial"):
                for size in (1, 3, 5, 15):
                    for border in ("zero", "replicate", "reflect"):
                        with self.subTest(shape=image.shape, kind=kind, size=size, border=border):
                            expected = _direct(image, kind, size, border)
                            for step in (1, 2, 9):
                                result = filter_image(image, kind, size, border, stride=step)
                                self.assertEqual(result.dtype, np.uint8)
                                self.assertFalse(np.shares_memory(image, result))
                                np.testing.assert_array_equal(result, expected[::step, ::step])
            np.testing.assert_array_equal(image, before)

    def test_last_partial_block_and_cancellation(self):
        image = np.zeros((1, 1025), dtype=np.uint8)
        image[0, 1023] = 90
        result = filter_image(image, "mean", 3, "replicate", stride=2)
        np.testing.assert_array_equal(result[0, -2:], [30, 30])
        before = image.copy()
        checks = iter((False, False, True))
        with self.assertRaises(CancelledError):
            filter_image(image, "mean", 3, "reflect", cancelled=lambda: next(checks))
        np.testing.assert_array_equal(image, before)

    def test_invalid_arguments(self):
        image = np.zeros((2, 3), dtype=np.uint8)
        for size in (0, -1, 2, 17):
            with self.assertRaises(ValueError):
                weights("mean", size)
        for value in (True, 3.0, "3"):
            with self.assertRaises(TypeError):
                weights("binomial", value)
            with self.assertRaises(TypeError):
                filter_image(image, "mean", 3, "zero", stride=value)
        for step in (-1, 0):
            with self.assertRaises(ValueError):
                filter_image(image, "mean", 3, "zero", stride=step)
        with self.assertRaises(ValueError):
            filter_image(image, "other", 3, "zero")
        with self.assertRaises(ValueError):
            filter_image(image, "mean", 1, "other")
        with self.assertRaises(ValueError):
            border_index(0, 0, "reflect")
        with self.assertRaises(TypeError):
            border_index(False, 5, "zero")
        with self.assertRaises(TypeError):
            filter_image(np.zeros((1, 1)), "mean", 3, "zero")
        with self.assertRaises(ValueError):
            filter_image(np.zeros((1, 1, 4), dtype=np.uint8), "mean", 3, "zero")
