"""Controles analíticos de representación y reconstrucción de Fourier."""

from concurrent.futures import CancelledError
import math
import unittest

import numpy as np

from image_processing.operations.spectrum import (
    frequency_index,
    reconstruction,
    signed_frequency,
    spectrum_views,
)


class SpectrumTests(unittest.TestCase):
    def test_visible_to_signed(self):
        for length, expected in [(1, [0]), (4, [-2, -1, 0, 1]), (5, [-2, -1, 0, 1, 2])]:
            indices = [frequency_index(i, length, True) for i in range(length)]
            self.assertEqual([signed_frequency(i, length) for i in indices], expected)
            for i in indices:
                self.assertEqual(frequency_index(i, length, False), i)

    def test_invalid_index(self):
        for args in [(-1, 2), (2, 2), (0, 0), (0, -1)]:
            with self.assertRaises(ValueError):
                frequency_index(*args, True)
            with self.assertRaises(ValueError):
                signed_frequency(*args)
        with self.assertRaises(TypeError):
            signed_frequency(False, 2)
        with self.assertRaises(TypeError):
            frequency_index(0, 1, 1)

    def test_shift_both_views_on_odd_rectangle(self):
        data = np.zeros((3, 5), dtype=np.complex128)
        data[0, 0] = 2j
        data[2, 3] = -1j
        data.flags.writeable = False
        magnitude, phase = spectrum_views(data, logarithmic=False)
        np.testing.assert_array_equal(
            magnitude, [[128, 0, 0, 0, 0], [0, 0, 255, 0, 0], [0, 0, 0, 0, 0]]
        )
        np.testing.assert_array_equal(
            phase, [[64, 128, 128, 128, 128], [128, 128, 191, 128, 128], [128] * 5]
        )
        self.assertEqual(magnitude.dtype, np.uint8)
        self.assertEqual(phase.dtype, np.uint8)

    def test_logarithmic_and_phase_endpoints(self):
        data = np.array([[0, 1, -3, complex(-3, -0.0)]], dtype=np.complex128)
        magnitude, phase = spectrum_views(data, centered=False)
        np.testing.assert_array_equal(magnitude, [[0, 128, 255, 255]])
        np.testing.assert_array_equal(phase, [[128, 128, 255, 0]])

    def test_zero_and_relative_phase_threshold(self):
        for logarithmic in (True, False):
            magnitude, phase = spectrum_views(
                np.zeros((1, 1), dtype=np.complex128), logarithmic=logarithmic
            )
            np.testing.assert_array_equal(magnitude, [[0]])
            np.testing.assert_array_equal(phase, [[128]])
        data = np.array([[1e12, -1j, -2j]], dtype=np.complex128)
        _, phase = spectrum_views(data, centered=False)
        np.testing.assert_array_equal(phase, [[128, 128, 64]])

    def test_error_before_rounding_and_clipping(self):
        source = np.array([[0, 255, 7, 2]], dtype=np.uint8)
        inverse = np.array([[-1, 258 + 4j, 7.5, 2.25]], dtype=np.complex128)
        output, maximum, rmse = reconstruction(inverse, source)
        np.testing.assert_array_equal(output, [[0, 255, 8, 2]])
        self.assertEqual(output.dtype, np.uint8)
        self.assertEqual(maximum, 5.0)
        self.assertAlmostEqual(rmse, math.sqrt((1 + 25 + 0.25 + 0.0625) / 4))

    def test_exact_and_extreme_errors(self):
        source = np.array([[0]], dtype=np.uint8)
        for value in [0.0, 1e250, 1e-250]:
            inverse = np.array([[value]], dtype=np.complex128)
            output, maximum, rmse = reconstruction(inverse, source)
            self.assertIsNot(output, source)
            self.assertEqual((maximum, rmse), (value, value))

    def test_invalid_inputs(self):
        valid = np.zeros((1, 1), dtype=np.complex128)
        source = np.zeros((1, 1), dtype=np.uint8)
        for invalid, error in [
            (None, TypeError),
            (source, TypeError),
            (np.zeros((1, 1), dtype=np.complex64), TypeError),
            (np.empty((0, 1), dtype=np.complex128), ValueError),
            (np.empty((1,), dtype=np.complex128), ValueError),
            (np.array([[complex(math.nan, 0)]]), ValueError),
            (np.array([[complex(0, math.inf)]]), ValueError),
        ]:
            with self.assertRaises(error):
                spectrum_views(invalid)
            with self.assertRaises(error):
                reconstruction(invalid, source)
        for shape in [(1, 1, 3), (1, 2)]:
            with self.assertRaises(ValueError):
                reconstruction(valid, np.zeros(shape, dtype=np.uint8))
        with self.assertRaises(TypeError):
            reconstruction(valid, valid)
        with self.assertRaises(TypeError):
            spectrum_views(valid, logarithmic=1)
        with self.assertRaises(TypeError):
            spectrum_views(valid, centered=0)

    def test_cancel_during_each_pass(self):
        data = np.zeros((2, 1), dtype=np.complex128)
        source = np.zeros((2, 1), dtype=np.uint8)
        for previous_rows in (1, 3):
            checks = iter([False] * previous_rows + [True])
            with self.assertRaises(CancelledError):
                spectrum_views(data, cancelled=checks.__next__)
        checks = iter([False, True])
        with self.assertRaises(CancelledError):
            reconstruction(data, source, cancelled=checks.__next__)
