"""Comprobaciones de §5.4 con las muestras originales y la directa sin escalar."""

from cmath import phase
from math import pi, sin, tau
import unittest

from image_processing.operations.fourier import transform1d
from image_processing.operations.fourier_pairs import PAIRS, analytic_pair


TOL = 1e-9


class FourierPairsTest(unittest.TestCase):
    def measure(self, key):
        x, prediction = analytic_pair(key)
        self.assertEqual(len(x), 128)
        self.assertEqual(len(prediction), 128)
        actual = transform1d(x)
        for k, (value, expected) in enumerate(zip(actual, prediction, strict=True)):
            self.assertLess(abs(value - expected), TOL, (key, k))
        return x, actual

    def support(self, spectrum):
        return [k for k, value in enumerate(spectrum) if abs(value) > TOL]

    def test_catalog(self):
        self.assertEqual(len(PAIRS), 12)
        for key in PAIRS:
            with self.subTest(key=key):
                self.measure(key)
        with self.assertRaises(ValueError):
            analytic_pair("unknown")

    def test_exponential(self):
        _, y = self.measure("exponential")
        self.assertEqual(self.support(y), [5])
        self.assertAlmostEqual(y[5], 128, delta=TOL)

    def test_sine(self):
        _, y = self.measure("sine")
        self.assertEqual(self.support(y), [5, 123])
        self.assertAlmostEqual(y[5], -64j, delta=TOL)
        self.assertAlmostEqual(y[123], 64j, delta=TOL)

    def test_cosine(self):
        _, y = self.measure("cosine")
        self.assertEqual(self.support(y), [5, 123])
        for k in (5, 123):
            self.assertAlmostEqual(y[k], 64, delta=TOL)

    def test_impulse(self):
        x, y = self.measure("impulse")
        self.assertEqual(self.support(x), [3])
        for k, value in enumerate(y):
            self.assertAlmostEqual(abs(value), 1, delta=TOL)
            self.assertAlmostEqual(phase(value / y[k - 1]), -3 * tau / 128, delta=TOL)

    def test_constant(self):
        _, y = self.measure("constant")
        self.assertEqual(self.support(y), [0])
        self.assertEqual(y[0], 256)

    def test_step(self):
        x, y = self.measure("step")
        self.assertEqual(x, (0j,) * 32 + (1.0,) * 96)
        self.assertEqual(y[0], 96)
        self.assertEqual(self.support(y), [0] + [k for k in range(128) if k % 4])

    def test_box(self):
        x, y = self.measure("box")
        self.assertEqual(self.support(x), list(range(11)) + list(range(118, 128)))
        self.assertEqual(y[0], 21)
        self.assertEqual(len(self.support(y)), 128)
        for k in range(1, 128):
            angle = pi * k / 128
            self.assertAlmostEqual(y[k], sin(21 * angle) / sin(angle), delta=TOL)
        _, y = self.measure("box_zeros")
        self.assertEqual(y[0], 16)
        self.assertEqual([k for k, z in enumerate(y) if abs(z) < TOL], list(range(8, 128, 8)))

    def test_examples(self):
        _, y = self.measure("example1")
        self.assertEqual(self.support(y), [1, 5, 123, 127])
        for k, value in ((1, 64), (5, -64j), (123, 64j), (127, 64)):
            self.assertAlmostEqual(y[k], value, delta=TOL)
        x, y = self.measure("example2")
        self.assertEqual(self.support(x), [0, 3])
        self.assertEqual(y[0], 2)
        self.assertAlmostEqual(y[32], 1 + 1j, delta=TOL)
        self.assertAlmostEqual(y[64], 0, delta=TOL)
        x, y = self.measure("example3")
        self.assertAlmostEqual(x[32], 1 - 1j, delta=TOL)
        self.assertAlmostEqual(y[0], 129, delta=TOL)
        self.assertAlmostEqual(y[32], 1j, delta=TOL)
        for k, amplitude in ((3, 64), (125, 64), (127, 128)):
            self.assertAlmostEqual(abs(y[k] - amplitude), 1, delta=TOL)

    def test_leakage(self):
        _, y = self.measure("leakage")
        self.assertEqual(len(self.support(y)), 128)
        peak = 1 / sin(pi / 256)
        for k, value in enumerate(y):
            if k in (5, 6):
                self.assertAlmostEqual(abs(value), peak, delta=TOL)
            else:
                self.assertLess(abs(value), peak - TOL)
