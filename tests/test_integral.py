"""Comprobaciones de 4.7 y del ejemplo de 4.7.1."""

import unittest
from concurrent.futures import CancelledError

import numpy as np

from image_processing.operations.integral import (
    box_sums, clipped_box, direct_sum, integral_image, rectangle_sum, rectangle_terms,
)


class IntegralTests(unittest.TestCase):
    def test_example_471(self):
        plane = np.ones((5, 7), dtype=np.uint8)
        expected_prefix = [
            [1, 2, 3, 4, 5, 6, 7],
            [2, 4, 6, 8, 10, 12, 14],
            [3, 6, 9, 12, 15, 18, 21],
            [4, 8, 12, 16, 20, 24, 28],
            [5, 10, 15, 20, 25, 30, 35],
        ]
        expected_box = [
            [4, 6, 6, 6, 6, 6, 4],
            [6, 9, 9, 9, 9, 9, 6],
            [6, 9, 9, 9, 9, 9, 6],
            [6, 9, 9, 9, 9, 9, 6],
            [4, 6, 6, 6, 6, 6, 4],
        ]
        table = integral_image(plane)
        self.assertEqual(table.dtype, np.int64)
        self.assertEqual(table.shape, (6, 8))
        np.testing.assert_array_equal(table[0], [0] * 8)
        np.testing.assert_array_equal(table[:, 0], [0] * 6)
        np.testing.assert_array_equal(table[1:, 1:], expected_prefix)
        result = box_sums(table, 1, 1)
        self.assertEqual(result.dtype, np.int64)
        np.testing.assert_array_equal(result, expected_box)
        self.assertEqual(rectangle_terms(table, 2, 1, 4, 3), (20, 5, 8, 2))
        self.assertEqual(rectangle_terms(table, 0, 0, 1, 1), (4, 0, 0, 0))

    def test_all_rectangles(self):
        plane = np.array([[0, 1, 2, 3], [255, 9, 17, 88], [7, 4, 23, 11]], dtype=np.uint8)
        plane.flags.writeable = False
        for source in (plane, plane.T[::-1], plane[:1], plane[:, :1], plane[1:2, :1]):
            h, w = source.shape
            table = integral_image(source)
            table.flags.writeable = False
            for y0 in range(h):
                for y1 in range(y0, h):
                    for x0 in range(w):
                        for x1 in range(x0, w):
                            rect = x0, y0, x1, y1
                            value = rectangle_sum(table, *rect)
                            self.assertIs(type(value), int)
                            self.assertEqual(value, direct_sum(source, *rect), rect)

    def test_boxes_against_direct(self):
        plane = np.array([[1, 2, 3, 4], [10, 20, 30, 40], [7, 8, 9, 0]], dtype=np.uint8)
        table = integral_image(plane)
        for rx in (0, 1, 2, 3, 4, 10**50):
            for ry in (0, 1, 2, 3, 10**50):
                result = box_sums(table, rx, ry)
                for y in range(3):
                    for x in range(4):
                        rect = clipped_box(4, 3, x, y, rx, ry)
                        self.assertEqual(result[y, x], direct_sum(plane, *rect))
        self.assertEqual(clipped_box(4, 3, 3, 0, 2, 1), (1, 0, 3, 1))
        self.assertEqual(clipped_box(4, 3, 0, 2, 1, 2), (0, 0, 1, 2))
        np.testing.assert_array_equal(box_sums(table, 0, 0), plane)
        np.testing.assert_array_equal(box_sums(table, 10**50, 10**50), 134)

    def test_exact_sums(self):
        plane = np.full((32, 32), 255, dtype=np.uint8)
        self.assertEqual(direct_sum(plane, 0, 0, 31, 31), 261120)
        self.assertEqual(rectangle_sum(integral_image(plane), 0, 0, 31, 31), 261120)
        # Prefijos grandes contiguos que perderían su diferencia en float64.
        table = np.array([[0, 0, 0], [0, 2**62, 2**62 + 1]], dtype=np.int64)
        self.assertEqual(rectangle_sum(table, 1, 0, 1, 0), 1)
        self.assertEqual(box_sums(table, 0, 0)[0, 1], 1)

    def test_cancel_second_row(self):
        plane = np.ones((2, 3), dtype=np.uint8)
        table = integral_image(plane)
        for method, args in ((integral_image, (plane,)), (box_sums, (table, 1, 1)),
                             (direct_sum, (plane, 1, 0, 2, 1))):
            with self.assertRaises(CancelledError):
                method(*args, cancelled=iter([False, True]).__next__)

    def test_invalid_arrays(self):
        for value, error in (([], TypeError), (np.zeros((2, 2)), TypeError),
                             (np.zeros((2, 2, 3), dtype=np.uint8), ValueError),
                             (np.zeros((0, 2), dtype=np.uint8), ValueError)):
            self.assertRaises(error, integral_image, value)
            self.assertRaises(error, direct_sum, value, 0, 0, 0, 0)
        for table, error in ((None, TypeError), (np.zeros((2, 2)), TypeError),
                             (np.zeros((1, 2), dtype=np.int64), ValueError),
                             (np.zeros((2, 2, 2), dtype=np.int64), ValueError)):
            self.assertRaises(error, rectangle_sum, table, 0, 0, 0, 0)
            self.assertRaises(error, box_sums, table, 0, 0)

    def test_invalid_coordinates_and_radii(self):
        plane = np.ones((2, 3), dtype=np.uint8)
        table = integral_image(plane)
        for method, source in ((direct_sum, plane), (rectangle_sum, table)):
            for rect in ((-1, 0, 0, 0), (0, -1, 0, 0), (0, 0, 3, 1),
                         (0, 0, 2, 2), (2, 0, 1, 1), (0, 1, 2, 0)):
                self.assertRaises(ValueError, method, source, *rect)
            for invalid in (False, 0.0, "0"):
                self.assertRaises(TypeError, method, source, invalid, 0, 0, 0)
        for method, args in ((clipped_box, (3, 2, 0, 0)), (box_sums, (table,))):
            self.assertRaises(ValueError, method, *args, -1, 1)
            self.assertRaises(ValueError, method, *args, 1, -1)
            self.assertRaises(TypeError, method, *args, True, 1)
            self.assertRaises(TypeError, method, *args, 1, 2.5)
        self.assertRaises(TypeError, clipped_box, 3.0, 2, 0, 0, 1, 1)
        self.assertRaises(ValueError, clipped_box, 3, 2, 3, 0, 1, 1)
        self.assertRaises(ValueError, clipped_box, 3, 0, 0, 0, 1, 1)
