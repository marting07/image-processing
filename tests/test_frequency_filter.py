"""Controles analíticos del filtrado en frecuencia."""

from concurrent.futures import CancelledError
from math import exp
import unittest

import numpy as np

from image_processing.operations.fourier import transform2d
from image_processing.operations.frequency_filter import apply_response, frequency_response


KINDS = ("ideal", "gaussian", "butterworth", "mean", "binomial")


class FrequencyFilterTests(unittest.TestCase):
    def test_dc_symmetry_and_complement(self):
        for kind in KINDS:
            for shape in ((1, 1), (3, 7), (4, 8)):
                with self.subTest(kind=kind, shape=shape):
                    low = frequency_response(shape, kind, False)
                    high = frequency_response(shape, kind, True)
                    self.assertEqual(low.dtype, np.float64)
                    self.assertEqual(low.shape, shape)
                    self.assertEqual(low[0, 0], 1)
                    self.assertEqual(high[0, 0], 0)
                    for y in range(shape[0]):
                        for x in range(shape[1]):
                            self.assertEqual(low[y, x], low[-y, -x])
                            self.assertAlmostEqual(low[y, x] + high[y, x], 1)

    def test_radial_cutoff_and_order(self):
        # La frecuencia (2/10, 1/5) cae fuera del disco de radio 0.2.
        ideal = frequency_response((5, 10), "ideal", False, cutoff=0.2)
        self.assertEqual(ideal[0, 2], 1)
        self.assertEqual(ideal[-1, 0], 1)
        self.assertEqual(ideal[1, 2], 0)
        gaussian = frequency_response((5, 10), "gaussian", False, cutoff=0.2)
        self.assertAlmostEqual(gaussian[1, 2], exp(-1))
        butter = frequency_response((5, 10), "butterworth", False, cutoff=0.2, order=3)
        self.assertAlmostEqual(butter[1, 0], 0.5)
        self.assertAlmostEqual(butter[0, 4], 1 / 65)

    def test_constant_on_odd_rectangle(self):
        image = np.full((3, 5), 67, dtype=np.uint8)
        coefficients = transform2d(image, "dft")
        for kind in KINDS:
            for high in (False, True):
                response = frequency_response(image.shape, kind, high)
                result = transform2d(apply_response(coefficients, response), "dft", inverse=True)
                np.testing.assert_allclose(result, 0 if high else image, atol=1e-9, rtol=0)

    def test_nyquist_and_signed_mean(self):
        signal = np.array([[10, 0, 10, 0]], dtype=np.uint8)
        coefficients = transform2d(signal)
        high = frequency_response(signal.shape, "ideal", True, cutoff=0.49)
        result = transform2d(apply_response(coefficients, high), inverse=True)
        np.testing.assert_allclose(result, [[5, -5, 5, -5]], atol=1e-9)
        mean = frequency_response(signal.shape, "mean", False, size=3)
        self.assertAlmostEqual(mean[0, 2], -1 / 3)
        binomial = frequency_response(signal.shape, "binomial", False, size=3)
        self.assertAlmostEqual(binomial[0, 2], 0)
        self.assertAlmostEqual(binomial[0, 1], 0.5)

    def test_circular_impulse_with_overlapping_weights(self):
        image = np.array([[36, 0, 0], [0, 0, 0]], dtype=np.uint8)
        coefficients = transform2d(image, "dft")
        for kind, expected in (
            ("mean", [[4, 4, 4], [8, 8, 8]]),
            ("binomial", [[9, 4.5, 4.5], [9, 4.5, 4.5]]),
        ):
            response = frequency_response(image.shape, kind, False, size=3)
            result = transform2d(apply_response(coefficients, response), "dft", inverse=True)
            np.testing.assert_allclose(result, expected, atol=1e-9, rtol=0)

    def test_complex_product_is_independent(self):
        coefficients = np.array([[1 + 2j, 3 - 4j]])
        response = np.array([[-2.0, 0.5]])
        result = apply_response(coefficients, response)
        self.assertEqual(result.dtype, np.complex128)
        np.testing.assert_array_equal(result, [[-2 - 4j, 1.5 - 2j]])
        np.testing.assert_array_equal(coefficients, [[1 + 2j, 3 - 4j]])
        np.testing.assert_array_equal(response, [[-2, 0.5]])

    def test_invalid_parameters(self):
        for argument, values, error in (
            ("shape", ([1, 2], (True, 1)), TypeError),
            ("shape", ((1,), (1, 0), (-1, 2), (1, 2, 3)), ValueError),
            ("kind", (None,), TypeError),
            ("kind", ("unknown",), ValueError),
            ("high", (1,), TypeError),
            ("cutoff", (True, "0.2"), TypeError),
            ("cutoff", (0, 0.0009, 0.711, float("nan"), float("inf")), ValueError),
            ("order", (True, 2.0), TypeError),
            ("order", (0, 9), ValueError),
            ("size", (False, 3.0), TypeError),
            ("size", (0, 4, 17), ValueError),
        ):
            for value in values:
                args = dict(shape=(1, 1), kind="ideal", high=False)
                args[argument] = value
                with self.subTest(args=args), self.assertRaises(error):
                    frequency_response(**args)

    def test_invalid_matrices(self):
        for shape in ((1,), (1, 1, 1), (0, 2)):
            with self.assertRaises(ValueError):
                apply_response(np.zeros(shape, dtype=np.complex128), np.zeros(shape))
        c = np.array([[1j]])
        r = np.array([[1.0]])
        for coefficients, response in ((r, r), (c, c), (None, r), (c, None)):
            with self.assertRaises(TypeError):
                apply_response(coefficients, response)
        with self.assertRaises(ValueError):
            apply_response(c, np.ones((2, 1)))
        with self.assertRaises(ValueError):
            apply_response(c, np.array([[float("inf")]]))
        with self.assertRaises(ValueError):
            apply_response(np.array([[complex("nan")]]), r)

    def test_cancellation_inside_a_long_row(self):
        shape = (1, 2048)
        with self.assertRaises(CancelledError):
            frequency_response(shape, "mean", False, cancelled=iter([False] * 6 + [True]).__next__)
        with self.assertRaises(CancelledError):
            apply_response(
                np.zeros(shape, dtype=np.complex128), np.ones(shape),
                cancelled=iter([False, False, True]).__next__,
            )
