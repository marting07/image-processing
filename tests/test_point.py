"""Pruebas sintéticas de brillo, negativo y cancelación de tareas."""

from concurrent.futures import CancelledError
from threading import Event
import unittest
from unittest.mock import patch

import numpy as np

from image_processing.adapters import jobs
from image_processing.operations.point import brightness, negative


class PointTests(unittest.TestCase):
    def test_chained_and_independent_results(self):
        source = np.array([[100]], dtype=np.uint8)
        bright = jobs.transform(source, "brightness", 20)
        np.testing.assert_array_equal(bright, [[120]])
        np.testing.assert_array_equal(jobs.transform(bright, "negative", 0), [[135]])
        np.testing.assert_array_equal(jobs.transform(source, "negative", 0), [[155]])
        np.testing.assert_array_equal(source, [[100]])

    def test_gray_saturation_and_limits(self):
        image = np.array([[0, 5, 20, 235, 250, 255]], dtype=np.uint8)
        for delta, expected in (
            (-255, [0] * 6),
            (-20, [0, 0, 0, 215, 230, 235]),
            (0, [0, 5, 20, 235, 250, 255]),
            (20, [20, 25, 40, 255, 255, 255]),
            (255, [255] * 6),
        ):
            with self.subTest(delta=delta):
                result = brightness(image, delta)
                self.assertEqual(result.dtype, np.uint8)
                self.assertFalse(np.shares_memory(result, image))
                np.testing.assert_array_equal(result, [expected])

    def test_negative_all_samples_and_double_negative(self):
        image = np.array([list(range(256))], dtype=np.uint8)
        result = negative(image)
        np.testing.assert_array_equal(result, [list(range(255, -1, -1))])
        np.testing.assert_array_equal(negative(result), image)

    def test_read_only_strided_rgb(self):
        image = np.array([[[0, 100, 255]], [[217, 238, 174]]], dtype=np.uint8)[::-1]
        before = image.copy()
        image.flags.writeable = False
        bright = brightness(image, 20)
        inverted = negative(image)
        np.testing.assert_array_equal(bright, [[[237, 255, 194]], [[20, 120, 255]]])
        np.testing.assert_array_equal(inverted, [[[38, 17, 81]], [[255, 155, 0]]])
        for result in (bright, inverted):
            self.assertEqual(result.dtype, np.uint8)
            self.assertFalse(np.shares_memory(result, image))
            result[0, 0, 0] = 42
        np.testing.assert_array_equal(image, before)

    def test_invalid_delta(self):
        image = np.zeros((1, 1), dtype=np.uint8)
        for delta in (True, False, 1.0, "20", None):
            with self.subTest(delta=delta), self.assertRaises(TypeError):
                brightness(image, delta)
        for delta in (-256, 256):
            with self.subTest(delta=delta), self.assertRaises(ValueError):
                brightness(image, delta)

    def test_invalid_image_and_unknown_operation(self):
        for operation, args in ((brightness, (0,)), (negative, ())):
            with self.subTest(operation=operation.__name__):
                with self.assertRaises(TypeError):
                    operation(np.zeros((1, 2), dtype=np.float32), *args)
                for shape in ((1, 0), (1, 2, 4)):
                    with self.assertRaises(ValueError):
                        operation(np.zeros(shape, dtype=np.uint8), *args)
        with self.assertRaises(ValueError):
            jobs.transform(np.zeros((1, 1), dtype=np.uint8), "unknown", 0)

    def test_cancel_during_processing_keeps_source(self):
        for shape in ((2, 1), (1, 16_385, 3)):
            image = np.full(shape, 100, dtype=np.uint8)
            for operation, args in ((brightness, (20,)), (negative, ())):
                with self.subTest(shape=shape, operation=operation.__name__):
                    flags = iter((False, True))
                    with self.assertRaises(CancelledError):
                        operation(image, *args, cancelled=lambda: next(flags))
                    np.testing.assert_array_equal(image, 100)

    def test_worker_cancellation_and_last_partial_block(self):
        image = np.full((1, 16_385), 250, dtype=np.uint8)
        event = Event()
        with patch.object(jobs, "_cancel", event):
            for operation, expected in (("brightness", 255), ("negative", 5)):
                with self.subTest(operation=operation):
                    event.set()
                    with self.assertRaises(CancelledError):
                        jobs.transform(image, operation, 20)
                    event.clear()
                    np.testing.assert_array_equal(jobs.transform(image, operation, 20), expected)
