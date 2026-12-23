"""Controles de las sumas reales de Calderón, 6.1 a 6.2.2."""

from cmath import exp
from math import cos, pi, sqrt
import unittest

import numpy as np

from image_processing.operations.dct import (
    basis, dct, dct_ii_from_dft, even_extension, odd_cosine,
)
from image_processing.operations.fourier import transform1d


class CosineTests(unittest.TestCase):
    def assertClose(self, actual, expected):
        np.testing.assert_allclose(actual, expected, atol=1e-9, rtol=0)

    def test_odd_extension(self):
        for x in ((-3,), (3, -2), (1, -3, 5, 0, 8)):
            extended = even_extension(x)
            self.assertEqual(len(extended), 2 * len(x) - 1)
            self.assertEqual(extended[:len(x)], x)
            for n in range(1, len(x)):
                self.assertEqual(extended[-n], x[n])
            self.assertClose(transform1d(extended), even_extension(odd_cosine(x)))

    def test_odd_inverse_endpoints(self):
        for x in ((7,), (9, 0, 0, 0), (0, 0, 0, -3), (2, -4, 6, 8, 1)):
            coefficients = odd_cosine(x)
            recovered = odd_cosine(coefficients, inverse=True)
            self.assertClose(recovered, x)
            full = transform1d(even_extension(coefficients), inverse=True)
            self.assertClose(full, even_extension(recovered))

    def test_example_612(self):
        x = (1, 2, 3, 4)
        self.assertEqual(even_extension(x), (1, 2, 3, 4, 4, 3, 2))
        coefficients = odd_cosine(x)
        self.assertClose(coefficients, (19, -5.04891733952, -0.30797852837, -0.64310413211))
        self.assertClose(transform1d(even_extension(x))[:4], coefficients)
        self.assertClose(odd_cosine(coefficients, inverse=True), x)

    def test_phase_and_scale_631(self):
        for x in ((4,), (1, 2, 3, 4), (1, -3, 5, 0, 8)):
            size = len(x)
            spectrum = transform1d(x + x[::-1])
            self.assertClose(spectrum[size], 0)
            normalized = dct(x)
            for k, coefficient in enumerate(normalized):
                raw = 2 * sum(v * cos(pi * (n + 0.5) * k / size) for n, v in enumerate(x))
                self.assertClose(spectrum[k] * exp(-1j * pi * k / (2 * size)), raw)
                self.assertClose(coefficient * sqrt((4 if k == 0 else 2) * size), raw)
            self.assertClose(dct_ii_from_dft(x), normalized)

    def test_inverse_ii(self):
        self.assertClose(dct([3] * 4), (6, 0, 0, 0))
        for x in ((3,) * 4, (1, -3, 5, 0, 8)):
            size = len(x)
            coefficients = dct(x)
            raw = [v * sqrt((4 if k == 0 else 2) * size) for k, v in enumerate(coefficients)]
            for n, value in enumerate(x):
                recovered = raw[0] / 2
                for k in range(1, size):
                    recovered += raw[k] * cos(pi * (n + 0.5) * k / size)
                self.assertClose(recovered / size, value)
            self.assertClose(dct(coefficients, inverse=True), x)

    def test_four_bases(self):
        for size in (1, 2, 5, 8):
            for kind, partner in enumerate((1, 3, 2, 4), 1):
                if kind == 1 and size == 1:
                    continue
                matrix = basis(size, kind)
                self.assertIs(matrix, basis(size, kind))
                self.assertIsInstance(matrix, tuple)
                self.assertClose(tuple(zip(*matrix)), basis(size, partner))
                for k, row in enumerate(matrix):
                    self.assertIsInstance(row, tuple)
                    for j, other in enumerate(matrix):
                        self.assertClose(sum(a * b for a, b in zip(row, other)), int(k == j))
                for x in ((3,) * size, tuple(n * n - 2 for n in range(size))):
                    coefficients = dct(x, kind)
                    self.assertClose(sum(v * v for v in coefficients), sum(v * v for v in x))
                    self.assertClose(dct(coefficients, partner), x)
                    self.assertClose(dct(coefficients, kind, inverse=True), x)

    def test_known_weights(self):
        a, b = 0.5, 1 / sqrt(2)
        self.assertClose(basis(3, 1), ((a, b, a), (b, 0, -b), (a, -b, a)))
        self.assertClose(basis(3, 2)[0], (1 / sqrt(3),) * 3)
        self.assertClose(basis(3, 3)[0], (1 / sqrt(3), b, 1 / sqrt(6)))
        c, d = cos(pi / 8), cos(3 * pi / 8)
        self.assertClose(basis(2, 4), ((c, d), (d, -c)))

    def test_numeric_rows(self):
        for dtype in (np.uint8, np.float64):
            data = np.array([[250, 0, 240]], dtype=dtype)
            original = data.copy()
            result = dct(data[0])
            self.assertTrue(all(type(value) is float for value in result))
            self.assertClose(dct(result, inverse=True), original[0])
            np.testing.assert_array_equal(data, original)

    def test_invalid_inputs(self):
        for operation in (dct, dct_ii_from_dft, even_extension, odd_cosine):
            for x in ((), (float("inf"),), (float("nan"),)):
                with self.assertRaises(ValueError):
                    operation(x)
            for x in ((True,), (1j,), ("1",), ((1,),)):
                with self.assertRaises(TypeError):
                    operation(x)
        for operation in (dct, odd_cosine):
            with self.assertRaises(TypeError):
                operation([1], inverse=1)
            with self.assertRaises(ValueError):
                operation([1.7e308] * 4)
        for size, kind in ((0, 2), (1, 1), (3, 0), (4, 5)):
            with self.assertRaises(ValueError):
                basis(size, kind)
            with self.assertRaises(ValueError):
                dct([1] * size, kind, inverse=True)
        for size, kind in ((True, 2), (3.0, 2), (2, True), (2, 2.0)):
            with self.assertRaises(TypeError):
                basis(size, kind)
