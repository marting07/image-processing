"""Puentes entre las sumas de secuencias, el inspector y el filtrado de imágenes."""

import unittest

import numpy as np

from image_processing.operations.convolution import Kernel, apply_kernel, pixel_terms
from image_processing.operations.neighborhood import filter_image
from image_processing.operations.sequence_filter import convolve, correlate


class PlaneSumsTests(unittest.TestCase):
    def test_template_lags(self):
        image = np.zeros((5, 5), dtype=np.uint8)
        image[2, 2] = 180
        kernel = Kernel(((1, 2, 3), (4, 5, 6), (7, 8, 9)), 45)
        for operation, expected in (
            ("correlation", ((36, 32, 28), (24, 20, 16), (12, 8, 4))),
            ("convolution", ((4, 8, 12), (16, 20, 24), (28, 32, 36))),
        ):
            with self.subTest(operation=operation):
                output = apply_kernel(image, kernel, operation, "zero")
                np.testing.assert_array_equal(output[1:4, 1:4], expected)
                terms = pixel_terms(image, 1, 1, kernel, operation, "zero")
                self.assertEqual(terms[2][2].product, 45 * expected[0][0])

    def test_full_rows_and_centered_plane(self):
        rows = ((0, 200, 10, 0), (7, 0, 0, 3))
        image = np.array(rows, dtype=np.uint8)
        h = (2, 1, -1)
        kernel = Kernel(((0, 0, 0), h, (0, 0, 0)))
        for operation, function, first in (
            ("convolution", convolve, (0, 400, 220, -190, -10, 0)),
            ("correlation", correlate, (0, -200, 190, 410, 20, 0)),
        ):
            output = apply_kernel(image, kernel, operation, "zero")
            for y, row in enumerate(rows):
                with self.subTest(operation=operation, y=y):
                    full = function(row, h, mode="full")
                    if y == 0:
                        self.assertEqual(full, first)
                    totals = []
                    for x in range(len(row)):
                        terms = pixel_terms(image, x, y, kernel, operation, "zero")
                        totals.append(sum(t.product for line in terms for t in line))
                    self.assertEqual(tuple(totals), full[1:-1])
                    np.testing.assert_array_equal(output[y], [kernel.quantize(s) for s in totals])

    def test_nine_signed_products(self):
        image = np.array(((1, 2, 3), (4, 5, 6), (7, 8, 9)), dtype=np.uint8)
        kernel = Kernel(((-1, 2, -3), (4, -5, 6), (-7, 8, -9)), 2, 128)
        terms = pixel_terms(image, 1, 1, kernel, "convolution", "zero")
        products = tuple(t.product for line in terms for t in line)
        self.assertEqual(products, (-9, 16, -21, 24, -25, 24, -21, 16, -9))
        self.assertEqual(sum(products), -5)
        self.assertEqual(apply_kernel(image, kernel, "convolution", "zero")[1, 1], 126)

    def test_separable_corner_sums(self):
        image = np.array(((10, 20, 30), (40, 50, 60)), dtype=np.uint8)
        for kind, kernel, corners in (
            ("mean", Kernel(((1, 1, 1),) * 3, 9), (120, 210, 330)),
            ("binomial", Kernel(((1, 2, 1), (2, 4, 2), (1, 2, 1)), 16), (210, 320, 480)),
        ):
            for border, expected in zip(("zero", "replicate", "reflect"), corners):
                with self.subTest(kind=kind, border=border):
                    terms = pixel_terms(image, 0, 0, kernel, "convolution", border)
                    self.assertEqual(sum(t.product for line in terms for t in line), expected)
                    direct = apply_kernel(image, kernel, "convolution", border)
                    self.assertEqual(direct[0, 0], kernel.quantize(expected))
                    np.testing.assert_array_equal(direct, filter_image(image, kind, 3, border))
