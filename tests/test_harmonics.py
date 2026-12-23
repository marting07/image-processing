"""Comprobaciones escalares de los ejemplos 5.1 a 5.3.3."""

from cmath import exp
from math import cos, sqrt, tau
import unittest

import numpy as np

from image_processing.operations.fourier import fft_stages, transform1d, transform2d
from image_processing.operations.harmonics import (
    EIGHT, FOUR, PULSE, harmonic_sum, operation_counts,
)


class HarmonicTests(unittest.TestCase):
    def assertClose(self, actual, expected):
        np.testing.assert_allclose(actual, expected, atol=1e-9, rtol=0)

    def test_orthogonality_and_period(self):
        n = 5
        for k in range(n):
            tone = tuple(exp(1j * tau * k * t / n) for t in range(n))
            # Cada proyección compara el tono con otra columna de la base.
            self.assertClose(transform1d(tone), [n if r == k else 0 for r in range(n)])
            self.assertClose(harmonic_sum(tone, k), (0,) * n)
            self.assertClose(harmonic_sum(tone, k + 1), tone)
        samples = (1, 2j, -3, 4 - 1j, 0)
        self.assertClose(harmonic_sum(samples, n), samples)

    def test_direct_row(self):
        samples = (2 + 3j, -1, 4j)
        row = np.array([samples], dtype=np.complex128)
        expected = []
        for k in range(3):
            total = 0j
            for t, value in enumerate(samples):
                total += value * exp(-1j * tau * k * t / 3)
            expected.append(total)
        self.assertClose(transform2d(row, "dft"), [expected])
        self.assertClose(transform1d(samples), expected)

    def test_roots_and_scale(self):
        unit = (0, 1, 0, 0)
        self.assertClose(transform1d(unit), (1, -1j, -1, 1j))
        self.assertClose(transform1d(unit, inverse=True), (.25, .25j, -.25, -.25j))

    def test_four_samples(self):
        expected = (7, -3j, -3, 3j)
        self.assertClose(transform1d(FOUR), expected)
        self.assertClose(transform1d(expected, inverse=True), (1, 4, 1, 1))

    def test_pulse_prefixes(self):
        spectrum = []
        for k in range(9):
            angle = tau * k / 9
            spectrum.append(1 + 2 * cos(angle) + 2 * cos(2 * angle))
        self.assertClose(transform1d(PULSE), spectrum)
        partial = [0j] * 9
        self.assertClose(harmonic_sum(PULSE, 0), partial)
        for k, coefficient in enumerate(spectrum):
            for t in range(9):
                partial[t] += coefficient * exp(1j * tau * k * t / 9) / 9
            self.assertClose(harmonic_sum(PULSE, k + 1), partial)
        self.assertClose(partial, (1, 1, 1, 0, 0, 0, 0, 1, 1))

    def test_radix_two_matches_direct(self):
        for n in (2, 4, 8, 16, 32, 64):
            samples = tuple(complex(t % 5, t % 3 - 1) for t in range(n))
            fast = transform1d(samples, "fft")
            self.assertClose(fast, transform1d(samples))
            self.assertClose(transform1d(fast, "fft", inverse=True), samples)

    def test_eight_butterflies(self):
        a = 1 / sqrt(2)
        first = -6 - a + (6 + 3 * a) * 1j
        third = -6 + a + (-6 + 3 * a) * 1j
        expected = (
            (3, 9, 1, 7, 2, 4, 5, 6),
            (12, -6, 8, -6, 6, -2, 11, -1),
            (20, -6 + 6j, 4, -6 - 6j, 17, -2 + 1j, -5, -2 - 1j),
            (37, first, 4 + 5j, third, 3, third.conjugate(), 4 - 5j, first.conjugate()),
        )
        stages = fft_stages(EIGHT)
        self.assertClose(stages, expected)
        self.assertClose(stages[-1], transform1d(EIGHT))

    def test_doubling_cost(self):
        self.assertEqual(operation_counts(1), (1, 0))
        self.assertEqual(operation_counts(32), (1024, 80))
        for n in (1, 2, 4, 8, 16, 32):
            products, butterflies = operation_counts(n)
            self.assertEqual(operation_counts(2 * n), (4 * products, 2 * butterflies + n))
            self.assertEqual(butterflies, (len(fft_stages((0,) * n)) - 1) * (n // 2))

    def test_base_split_and_sizes(self):
        self.assertEqual(fft_stages((2j,)), ((2j,),))
        self.assertEqual(transform1d((2j,), "fft"), (2j,))
        even = transform1d(EIGHT[::2])
        odd = transform1d(EIGHT[1::2])
        fast = transform1d(EIGHT, "fft")
        for k in range(4):
            rotated = odd[k] * exp(-1j * tau * k / 8)
            self.assertClose(fast[k], even[k] + rotated)
            self.assertClose(fast[k + 4], even[k] - rotated)
        for samples in ((), (1, 2, 3), PULSE):
            with self.assertRaises(ValueError):
                transform1d(samples, "fft")
            with self.assertRaises(ValueError):
                fft_stages(samples)

    def test_parameters(self):
        for invalid in (True, 1.5, "2"):
            with self.assertRaises(TypeError):
                operation_counts(invalid)
            with self.assertRaises(TypeError):
                harmonic_sum(FOUR, invalid)
        for n in (-1, 0, 6):
            with self.assertRaises(ValueError):
                operation_counts(n)
        for count in (-1, 5):
            with self.assertRaises(ValueError):
                harmonic_sum(FOUR, count)
        with self.assertRaises(ValueError):
            harmonic_sum((), 0)
