"""Apartados 5.6 a 5.8 sobre planos sintéticos."""

import unittest
from cmath import exp
from math import tau

import numpy as np

from image_processing.operations.fourier import transform1d, transform2d, fft_stages
from image_processing.operations.fourier_planes import (
    compare_convolution, cosine_plane, row_pass, shifted_rows,
)


class FourierPlaneTests(unittest.TestCase):
    def test_rectangular_definition(self):
        plane = np.array([[1j, -2, 1+1j], [2-1j, 0, 4]], dtype=np.complex128)
        result = transform2d(plane, "dft")
        for v in range(2):
            for u in range(3):
                expected = sum(complex(plane[y, x]) * exp(-1j*tau*(u*x/3 + v*y/2))
                               for y in range(2) for x in range(3))
                self.assertLess(abs(result[v, u] - expected), 1e-12)
        np.testing.assert_allclose(transform2d(result, "dft", inverse=True), plane,
                                   rtol=0, atol=1e-12)

    def test_example_561(self):
        plane = np.array([[1, 2, 3, 4], [4, 3, 2, 1]], dtype=np.complex128)
        rows = row_pass(plane)
        expected = [[10, -2+2j, -2, -2-2j], [10, 2-2j, 2, 2+2j]]
        np.testing.assert_allclose(rows, expected, rtol=0, atol=1e-12)
        result = row_pass(rows.T).T
        np.testing.assert_allclose(result, [[20, 0, 0, 0], [0, -4+4j, -4, -4-4j]],
                                   rtol=0, atol=1e-12)
        np.testing.assert_allclose(result, transform2d(plane), rtol=0, atol=1e-12)

    def test_complex_reconstruction(self):
        plane = np.array([[complex(x + y, 3*y - x) for x in range(8)]
                          for y in range(4)], dtype=np.complex128)
        plane.flags.writeable = False
        fast = transform2d(plane)
        np.testing.assert_allclose(fast, transform2d(plane, "dft"), rtol=0, atol=1e-10)
        for method in ("fft", "dft"):
            restored = transform2d(fast, method, inverse=True)
            np.testing.assert_allclose(restored, plane, rtol=0, atol=1e-12)

    def test_cosine_peaks(self):
        spectrum = transform2d(cosine_plane())
        for v, row in enumerate(spectrum):
            for u, value in enumerate(row):
                target = 8192 if (v, u) in ((10, 20), (118, 108)) else 0
                self.assertLess(abs(value - target), 1e-9)

    def test_diagonal(self):
        plane = shifted_rows()
        np.testing.assert_array_equal(plane, shifted_rows())
        self.assertNotEqual(plane[0, 0], shifted_rows(1)[0, 0])
        row = transform1d(plane[0])
        for v, line in enumerate(transform2d(plane)):
            for u, value in enumerate(line):
                target = 0 if (v+u) % 64 else 64 * row[u]
                self.assertLess(abs(value - target), 1e-9)

    def test_convolution_support(self):
        plane = np.array([[1, 2, 3], [4, 5, 6]], dtype=np.complex128)
        kernel = np.array([[1, 2], [3, 4]], dtype=np.complex128)
        linear = compare_convolution(plane, kernel, linear=True)
        circular = compare_convolution(plane, kernel, linear=False)
        np.testing.assert_array_equal(linear.direct, [[1, 4, 7, 6], [7, 23, 33, 24], [12, 31, 38, 24]])
        np.testing.assert_array_equal(circular.direct, [[43, 35, 45], [31, 23, 33]])
        self.assertLess(max(linear.error, circular.error), 1e-12)
        one = compare_convolution(plane[:1, :1], kernel, linear=False)
        self.assertEqual(one.spectral[0, 0], 10)

    def test_shifted_impulse(self):
        plane = np.array([[1j, 2, 3, 4], [5, 6, 7, 8]], dtype=np.complex128)
        impulse = np.array([[0, 0], [0, 1]], dtype=np.complex128)
        result = compare_convolution(plane, impulse, linear=False)
        self.assertLess(result.error, 1e-12)
        reference = transform2d(plane)
        for v, line in enumerate(transform2d(result.direct)):
            for u, value in enumerate(line):
                self.assertAlmostEqual(value, reference[v, u]*exp(-1j*tau*(u/4+v/2)))
                self.assertEqual(result.direct[v, u], plane[v-1, u-1])

    def test_invalid_inputs(self):
        for data in ((), (float("nan"),), (complex(0, float("inf")),)):
            for fn in (transform1d, fft_stages):
                with self.assertRaises(ValueError):
                    fn(data)
        with self.assertRaises(TypeError):
            transform1d([True, 0])
        kernel = np.array([[1]], dtype=np.complex128)
        with self.assertRaises(ValueError):
            compare_convolution(kernel, cosine_plane(), linear=True)
        with self.assertRaises(TypeError):
            compare_convolution(kernel, kernel, linear=1)
