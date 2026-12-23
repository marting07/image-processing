"""Casos calculables a mano para los dos lados de cada igualdad."""

import unittest

from image_processing.operations.fourier import transform1d
from image_processing.operations.fourier_identities import IDENTITIES, identity


class FourierIdentitiesTest(unittest.TestCase):
    x = (1, 2, 3, 4)
    spectrum = (10, -2 + 2j, -2, -2 - 2j)

    def check_pair(self, key, expected, samples=None, tolerance=1e-9, **options):
        sides = identity(key, self.x if samples is None else samples, **options)
        for values in sides:
            self.assertEqual(len(values), len(expected))
            for actual, reference in zip(values, expected):
                self.assertAlmostEqual(actual, reference, delta=tolerance)

    def test_convention(self):
        self.assertEqual(transform1d((1, 0, 0, 0)), (1, 1, 1, 1))
        self.assertEqual(transform1d((1, 0, 0, 0), inverse=True), (0.25,) * 4)
        for actual, reference in zip(transform1d(self.x), self.spectrum, strict=True):
            self.assertAlmostEqual(actual, reference, delta=1e-9)
        for invalid in ((), (1, float("inf"))):
            with self.assertRaises(ValueError):
                identity("5.5.1", invalid)
        with self.assertRaises(ValueError):
            identity("5.5.14", self.x)

    def test_periodicity(self):
        self.check_pair("5.5.1", self.spectrum)

    def test_linearity(self):
        self.check_pair("5.5.2", (12 + 20j, -6 - 6j, -4 - 4j, 2 - 6j))

    def test_delay(self):
        expected = (10, -2 - 2j, 2, -2 + 2j)
        self.check_pair("5.5.3", expected)
        for delay in (-1, 7, 4 * 10**18 + 3):
            self.check_pair("5.5.3", expected, delay=delay)
        self.check_pair("5.5.3", self.spectrum, delay=0)
        self.check_pair("5.5.3", (10, 2 - 2j, -2, 2 + 2j), delay=2)
        with self.assertRaises(TypeError):
            identity("5.5.3", self.x, delay=1.5)

    def test_modulation(self):
        self.check_pair("5.5.4", (-2, -2 - 2j, 10, -2 + 2j))

    def test_conjugation(self):
        self.check_pair("5.5.5", (-1j, -1, 1j, 1), (0, 1j, 0, 0))

    def test_time_reversal(self):
        self.check_pair("5.5.6", (10, -2 - 2j, -2, -2 + 2j))
        self.check_pair("5.5.6", (1j,) * 4, (1j, 0, 0, 0))

    def test_coprime_scale(self):
        # En módulo 8 el inverso de 3 es 3. En módulo 5 el de 2 es 3.
        x = (1, 2, 3, 4, 5)
        spectrum = transform1d(x)
        self.check_pair("5.5.7", tuple(spectrum[k] for k in (0, 3, 1, 4, 2)), x)

    def test_folded_scale(self):
        self.check_pair("5.5.7b", (8, 0, -4, 0))
        self.check_pair("5.5.7b", (8, 0, -4, 0), (1, 99, 3, -5))

    def test_zero_insertion(self):
        expanded = transform1d((1, 0, 2, 0, 3, 0, 4, 0))
        for actual, reference in zip(expanded, self.spectrum * 2, strict=True):
            self.assertAlmostEqual(actual, reference, delta=1e-9)

    def test_convolution(self):
        self.check_pair("5.5.8", (20j, -8 + 8j, 4j, 0))

    def test_product(self):
        self.check_pair("5.5.9", (-2 + 4j, 8, -2 - 4j, 0))

    def test_time_difference(self):
        self.check_pair("5.5.10", (0, -4, -4, -4))
        self.check_pair("5.5.10", (0,) * 5, (42,) * 5)

    def test_frequency_difference(self):
        self.check_pair("5.5.11", (12 + 2j, -12 + 2j, -2j, -2j))

    def test_frequency_derivative(self):
        self.check_pair("5.5.11b", (-20j, 10 + 6j, 8j, -10 + 6j), tolerance=1e-8)
        self.check_pair("5.5.11b", (0,) * 4, (1, 0, 0, 0))

    def test_hermitian(self):
        self.check_pair("5.5.12", self.spectrum)
        self.check_pair("5.5.12", self.spectrum, (1 + 2j, 2, 3, 4))
        for x in (self.x, (1, 2, 3, 4, 5)):
            spectrum = transform1d(x)
            self.assertAlmostEqual(spectrum[0].imag, 0, delta=1e-9)
            if len(x) % 2 == 0:
                self.assertAlmostEqual(spectrum[len(x) // 2].imag, 0, delta=1e-9)
            for k, z in enumerate(spectrum):
                self.assertAlmostEqual(z, spectrum[-k].conjugate(), delta=1e-9)
        self.check_pair("5.5.12", (2, 0, -2, 0), (0, 1, 0, 1))
        self.check_pair("5.5.12", (0, -2j, 0, 2j), (0, 1, 0, -1))

    def test_parseval(self):
        self.check_pair("5.5.13", (30,))
        self.check_pair("5.5.13", (26,), (3 + 4j, 1j))

    def test_summary(self):
        keys = {f"5.5.{i}" for i in range(1, 14)} | {"5.5.7b", "5.5.11b"}
        self.assertEqual(set(IDENTITIES), keys)
        for key in keys:
            for samples in ((2j,), (2j, 3, -1j, 4, 2), tuple(range(0, 256, 17))):
                with self.subTest(key=key, length=len(samples)):
                    left, right = identity(key, samples)
                    self.assertEqual(len(left), 1 if key == "5.5.13" else len(samples))
                    for a, b in zip(left, right, strict=True):
                        tolerance = 1e-4 if key == "5.5.11b" else 1e-9
                        self.assertAlmostEqual(a, b, delta=tolerance)
