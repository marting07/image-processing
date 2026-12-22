"""Controles analíticos y comparación de transformadas separables."""

from concurrent.futures import CancelledError
import unittest

import numpy as np

from image_processing.operations.fourier import transform2d


class FourierTests(unittest.TestCase):
    def assertClose(self, actual, expected):
        np.testing.assert_allclose(actual, expected, atol=1e-9, rtol=0)

    def test_constant(self):
        for method, shape in (("fft", (4, 8)), ("dft", (3, 5))):
            data = np.full(shape, 17, dtype=np.uint8)
            expected = np.zeros(shape, dtype=np.complex128)
            expected[0, 0] = 17 * data.size
            self.assertClose(transform2d(data, method), expected)
            self.assertClose(transform2d(expected, method, inverse=True), data)

    def test_shifted_impulse_sign_and_axes(self):
        data = np.zeros((2, 4), dtype=np.uint8)
        data[1, 1] = 1
        expected = np.array([[1, -1j, -1, 1j], [-1, 1j, 1, -1j]])
        for method in ("dft", "fft"):
            self.assertClose(transform2d(data, method), expected)
            self.assertClose(transform2d(expected, method, inverse=True), data)

    def test_singletons(self):
        for method in ("dft", "fft"):
            for shape in ((1, 1), (1, 8), (4, 1)):
                data = np.zeros(shape, dtype=np.complex128)
                data[0, 0] = 2 - 3j
                spectrum = transform2d(data, method)
                self.assertClose(spectrum, np.full(shape, 2 - 3j))
                self.assertClose(transform2d(spectrum, method, inverse=True), data)

    def test_equivalence_parseval_and_read_only_views(self):
        samples = np.empty((8, 32), dtype=np.complex128)
        for i in range(samples.size):
            samples.flat[i] = complex(i % 19 - 9, i % 7)
        data = samples[::-1, ::2]
        data.flags.writeable = False
        direct = transform2d(data, "dft")
        fast = transform2d(data)
        self.assertClose(fast, direct)
        energy = sum(abs(complex(x)) ** 2 for x in data.flat)
        for method, spectrum in (("dft", direct), ("fft", fast)):
            self.assertEqual(spectrum.dtype, np.complex128)
            self.assertFalse(np.shares_memory(data, spectrum))
            spectral = sum(abs(complex(x)) ** 2 for x in spectrum.flat)
            self.assertAlmostEqual(energy, spectral / data.size, delta=1e-9)
            self.assertClose(transform2d(spectrum, method, inverse=True), data)

    def test_validation(self):
        for invalid in ([[1]], np.zeros((2, 2)), np.zeros((2, 2), dtype=np.complex64)):
            with self.assertRaises(TypeError):
                transform2d(invalid)
        for shape in ((), (4,), (0, 4), (4, 0), (2, 2, 3)):
            with self.assertRaises(ValueError):
                transform2d(np.zeros(shape, dtype=np.uint8), "dft")
        for shape in ((3, 4), (4, 6)):
            with self.assertRaises(ValueError):
                transform2d(np.zeros(shape, dtype=np.uint8))
        data = np.zeros((2, 2), dtype=np.uint8)
        with self.assertRaises(TypeError):
            transform2d(data, None)
        with self.assertRaises(ValueError):
            transform2d(data, "otro")
        with self.assertRaises(TypeError):
            transform2d(data, inverse=1)

    def test_reject_nonfinite_samples(self):
        for value in (complex(float("nan"), 1), complex(0, float("inf"))):
            with self.assertRaises(ValueError):
                transform2d(np.array([[value]], dtype=np.complex128))

    def test_cancellation(self):
        data = np.full((1, 512), 5, dtype=np.uint8)
        original = data.copy()
        for method in ("fft", "dft"):
            for after in (0, 5):
                checks = iter([False] * after + [True])
                with self.assertRaises(CancelledError):
                    transform2d(data, method, cancelled=lambda: next(checks))
                np.testing.assert_array_equal(data, original)
