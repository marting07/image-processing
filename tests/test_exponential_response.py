"""Ejemplos de los apartados 4.3.2, 4.3.3 y 4.8."""

import math
import unittest

from image_processing.operations.exponential_response import (
    causal_response, geometric_sums, periodic_response,
)
from image_processing.operations.sequence_filter import convolve, correlate


class ExponentialResponseTests(unittest.TestCase):
    def test_geometric_sums(self):
        for ratio, last, expected in (
            (1, 4, 5), (0.5, 3, 1.875), (-1, 3, 0), (-1, 4, 1),
            (2, 3, 15), (0, 0, 1), (0.5, 50, 2),
        ):
            direct, closed = geometric_sums(ratio, last)
            self.assertAlmostEqual(direct, expected, delta=1e-12)
            self.assertAlmostEqual(closed, expected, delta=1e-12)
        direct, closed = geometric_sums(1 + 1e-10, 20)
        self.assertAlmostEqual(direct, closed, delta=1e-12)

    def test_causal_bases(self):
        for a, b, expected in (
            (0.5, 0.25, (1, 0.75, 0.4375, 0.234375)),
            (0.5, 0.5, (1, 1, 0.75, 0.5)),
            (-1, 1, (1, 0, 1, 0)),
            (2, 0, (1, 2, 4, 8)),
            (0, 0, (1, 0, 0, 0)),
        ):
            result = causal_response(a, b, 4)
            self.assertEqual(result.measured, expected)
            self.assertEqual(result.predicted, expected)
        self.assertLess(causal_response(0.9, 0.90000000001, 32).residual, 1e-12)

    def test_fixed_window(self):
        # Mantener los tres términos para cada índice inspeccionado.
        x = (1, 0.5, 0.25)
        h = tuple(0.25 ** k for k in range(5))
        convolution = convolve(x, h)
        correlation = correlate(h, x, mode="same")
        for n in range(2, 5):
            self.assertEqual(convolution[n], h[n] * geometric_sums(2, 2)[1])
        for n in range(3):
            self.assertEqual(correlation[n], h[n] * geometric_sums(0.125, 2)[1])

    def test_impulse_and_difference(self):
        x, h = (2, -1), (1, 3, -2)
        self.assertEqual(convolve((1,), h), h)
        difference = (1, -1)
        dy = convolve(convolve(x, h), difference)
        self.assertEqual(dy, (2, 3, -12, 9, -2))
        self.assertEqual(dy, convolve(x, convolve(h, difference)))

    def test_gain_and_phase(self):
        tone = periodic_response((0.5, 0.5), 8, 2)
        self.assertAlmostEqual(tone.transfer, 0.5 - 0.5j, delta=1e-12)
        self.assertAlmostEqual(tone.gain, math.sqrt(0.5), delta=1e-12)
        self.assertAlmostEqual(tone.phase, -math.pi / 4, delta=1e-12)
        self.assertLess(tone.residual, 1e-12)
        for n, value in enumerate(tone.measured):
            self.assertAlmostEqual(value, (0.5 - 0.5j) * 1j ** n, delta=1e-12)
        self.assertEqual(convolve(tone.x, (0.5, 0.5))[0], 0.5)

    def test_null_response(self):
        for harmonic, h in ((4, (0.5, 0.5)), (0, (1, -1)), (1, (0,))):
            tone = periodic_response(h, 8, harmonic)
            self.assertIsNone(tone.phase)
            self.assertLess(tone.gain, 1e-12)
            self.assertLess(max(abs(v) for v in tone.measured), 1e-12)
        self.assertEqual(periodic_response((1e-15,), 8, 1).phase, 0)

    def test_superposition(self):
        h = (1, -2, 0.5)
        a = periodic_response(h, 8, 1)
        b = periodic_response(h, 8, -2)
        x = tuple(2 * a.x[n] - 1j * b.x[n] for n in range(8))
        for n, y in enumerate(convolve(x, h, mode="periodic")):
            self.assertAlmostEqual(y, 2 * a.predicted[n] - 1j * b.predicted[n], delta=1e-12)

    def test_invalid_parameters(self):
        with self.assertRaises(ValueError):
            geometric_sums(1, -1)
        with self.assertRaises(ValueError):
            causal_response(1, 1, 0)
        with self.assertRaises(ValueError):
            periodic_response((), 8, 1)
        with self.assertRaises(TypeError):
            periodic_response((1,), 8, 1.5)
        with self.assertRaises(ValueError):
            periodic_response((math.nan,), 8, 1)
