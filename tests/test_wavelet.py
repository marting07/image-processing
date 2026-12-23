"""Controles de los cuadros 6.5 y 6.6 y de la compresión 1D."""

import math
import unittest

from image_processing.operations.wavelet import (
    TABLE_65_SIGNAL,
    count_nonzero,
    haar_analysis,
    haar_synthesis,
    signal_rmse,
    threshold_details,
)


X = (56, 40, 8, 24, 48, 48, 40, 16)
X1 = (48, 16, 48, 28, 8, -8, 0, 12)
X2 = (32, 38, 16, 10, 8, -8, 0, 12)
X3 = (35, -3, 16, 10, 8, -8, 0, 12)


class HaarTests(unittest.TestCase):
    def test_filter_phase(self):
        self.assertEqual(haar_analysis([1, 0], 1), ((0.5, 0.5),))
        self.assertEqual(haar_analysis([0, 1], 1), ((0.5, -0.5),))
        self.assertEqual(haar_analysis([7] * 6, 1), ((7, 7, 7, 0, 0, 0),))

    def test_table_65(self):
        self.assertEqual(TABLE_65_SIGNAL, X)
        samples = list(X)
        self.assertEqual(haar_analysis(samples, 3), (X1, X2, X3))
        self.assertEqual(tuple(samples), X)

    def test_text_ending_in_ten(self):
        samples = X[:-1] + (10,)
        expected = (34.25, -2.25, 16, 11.5, 8, -8, 0, 15)
        self.assertEqual(haar_analysis(samples, 3)[-1], expected)
        self.assertEqual(haar_synthesis(expected, 3)[-1], samples)

    def test_table_66(self):
        self.assertEqual(haar_synthesis(X3, 3), (X2, X1, X))
        self.assertEqual(haar_synthesis(X2, 2), (X1, X))
        self.assertEqual(haar_synthesis(X1, 1), (X,))

    def test_end_impulse(self):
        samples = (0,) * 7 + (1,)
        expected = (0.125, -0.125, 0, -0.25, 0, 0, 0, -0.5)
        self.assertEqual(haar_analysis(samples, 3)[-1], expected)
        self.assertEqual(haar_synthesis(expected, 3)[-1], samples)

    def test_block_means_and_roundtrip(self):
        samples = tuple(math.sin(i) for i in range(24))
        for level in (1, 2, 3):
            size = 2 ** level
            row = haar_analysis(samples, level)[-1]
            for i in range(24 // size):
                block = samples[i * size:(i + 1) * size]
                self.assertAlmostEqual(row[i], sum(block) / size, delta=1e-12)
            restored = haar_synthesis(row, level)[-1]
            for x, y in zip(samples, restored, strict=True):
                self.assertAlmostEqual(x, y, delta=1e-12)

    def test_compression(self):
        self.assertEqual(count_nonzero(X3), 7)
        self.assertEqual(threshold_details(X3, 3, 0), X3)
        for threshold, expected, restored, count, error in (
            (4, (35, 0, 16, 10, 8, -8, 0, 12),
             (59, 43, 11, 27, 45, 45, 37, 13), 6, 3),
            (9, (35, 0, 16, 10, 0, 0, 0, 12),
             (51, 51, 19, 19, 45, 45, 37, 13), 4, math.sqrt(41)),
        ):
            with self.subTest(threshold=threshold):
                row = threshold_details(X3, 3, threshold)
                self.assertEqual(row, expected)
                self.assertEqual(count_nonzero(row), count)
                result = haar_synthesis(row, 3)[-1]
                self.assertEqual(result, restored)
                self.assertAlmostEqual(signal_rmse(X, result), error, delta=1e-12)

    def test_inclusive_threshold_preserves_all_approximations(self):
        self.assertEqual(threshold_details((1, -2, 4, -4), 1, 4), (1, -2, 0, 0))
        self.assertEqual(threshold_details(X2, 2, 100), (32, 38, 0, 0, 0, 0, 0, 0))

    def test_invalid_levels_and_samples(self):
        for operation in (haar_analysis, haar_synthesis, threshold_details):
            args = (0,) if operation is threshold_details else ()
            for samples, levels in (((), 1), ((1,), 1), (X, 0), (X, 4),
                                    (X, 10**9), (X[:6], 2), ((0, math.nan), 1)):
                with self.assertRaises(ValueError):
                    operation(samples, levels, *args)
            for samples, levels in ((X, True), (X, 2.0), ((1, 1j), 1), ((True, 2), 1)):
                with self.assertRaises(TypeError):
                    operation(samples, levels, *args)

    def test_invalid_threshold_and_metrics(self):
        for threshold in (-1, math.inf, math.nan):
            with self.assertRaises(ValueError):
                threshold_details(X3, 3, threshold)
        with self.assertRaises(TypeError):
            threshold_details(X3, 3, False)
        with self.assertRaises(ValueError):
            signal_rmse(X, X[:4])
        with self.assertRaises(ValueError):
            count_nonzero([math.inf])

    def test_large_values(self):
        self.assertEqual(haar_analysis((1e308, 1e308), 1), ((1e308, 0),))
        self.assertEqual(signal_rmse((1e308, 1e308), (0, 0)), 1e308)
        self.assertEqual(signal_rmse(X, X), 0)
        with self.assertRaises(ValueError):
            haar_synthesis((1e308, 1e308), 1)
