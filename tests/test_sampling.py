"""Controles del muestreo discreto de Calderón, apartados 5.9 a 5.9.2."""

import cmath
from math import cos, exp, pi, tau
import unittest

import numpy as np

from image_processing.operations.fourier import transform1d
from image_processing.operations.sampling import decimate, pulse_train, tone


class SamplingTests(unittest.TestCase):
    def assertClose(self, actual, expected):
        np.testing.assert_allclose(actual, expected, atol=1e-9, rtol=0)

    def test_table_5_4(self):
        for interval in (pi / 9, 0.01):
            expected = [cos(15 * pi * interval * n) for n in range(100)]
            self.assertClose(tone(7.5, 1 / interval, 0, 100), expected)
        for step in (2, 4, 6, 8, 10, 12):
            values = tone(7.5, 150 / step, 0, 100)
            expected = [0] * 100
            expected[5 * step] += 50
            expected[-5 * step] += 50
            self.assertClose(transform1d(values), expected)

    def test_prefilter_before_folding(self):
        low = tone(5, 128, 0, 128)
        high = tone(27, 128, 0, 128)
        result = decimate([a + b for a, b in zip(low, high)], 4)
        expected = [0] * 128
        for k in (5, 27, 101, 123):
            expected[k] = 64
        self.assertClose(result.original, expected)
        pair = [0] * 32
        pair[5] = pair[27] = 16
        self.assertClose(result.filtered, low[::4])
        self.assertClose(result.filtered_spectrum, pair)
        self.assertClose(result.raw, [2 * x for x in low[::4]])
        self.assertClose(result.raw_spectrum, [2 * z for z in pair])

    def test_folding_with_offset(self):
        values = tuple((n * n + 5 * n) % 19 for n in range(128))
        for factor in (2, 4, 8):
            length = len(values) // factor
            for offset in range(factor):
                result = decimate(values, factor, offset)
                self.assertEqual(result.raw, values[offset::factor])
                for k in range(length):
                    raw = filtered = 0j
                    for r in range(k, 128, length):
                        term = result.original[r] * cmath.exp(1j * tau * r * offset / 128)
                        raw += term
                        if r < length / 2 or r > 128 - length / 2:
                            filtered += term
                    self.assertClose(result.raw_spectrum[k], raw / factor)
                    self.assertClose(result.filtered_spectrum[k], filtered / factor)

    def test_strict_cutoff_and_odd_length(self):
        self.assertClose(decimate((4, 3, 2, 3) * 2, 2).filtered, (3,) * 4)
        self.assertClose(decimate(tone(2, 15, 0, 15), 3).filtered, tone(2, 5, 0, 5))
        self.assertClose(decimate((2, 4, 9), 3, 2).filtered, (5,))

    def test_nyquist_phase(self):
        for phase in (0, pi / 3, pi / 2):
            # Por encima del doble, las dos proyecciones conservan sus fases.
            spectrum = transform1d(tone(7.5, 30, phase, 100))
            self.assertClose(spectrum[25], 50 * cmath.exp(1j * phase))
            self.assertClose(spectrum[75], 50 * cmath.exp(-1j * phase))
            boundary = tone(7.5, 15, phase, 100)
            self.assertClose(boundary, [(-1) ** n * cos(phase) for n in range(100)])
            self.assertClose(transform1d(boundary)[50], 100 * cos(phase))
            self.assertClose(tone(7.5, 12.5, phase, 100), tone(5, 12.5, -phase, 100))

    def test_pulse_spacing_scale_and_shift(self):
        for offset in (0, 1, 5):
            pulses = pulse_train(150, 6, offset)
            self.assertEqual([n for n, p in enumerate(pulses) if p], list(range(offset, 150, 6)))
            expected = [0j] * 150
            for k in range(0, 150, 25):
                expected[k] = 25 * cmath.exp(-1j * tau * k * offset / 150)
            self.assertClose(transform1d(pulses), expected)

    def test_gaussian_replicas(self):
        values = [exp(-0.5 * (min(n, 150 - n) / 10) ** 2) for n in range(150)]
        spectrum = transform1d(values)
        masked = transform1d([x * p for x, p in zip(values, pulse_train(150, 6))])
        expected = []
        for k in range(150):
            total = 0j
            for shift in range(0, 150, 25):
                total += spectrum[(k - shift) % 150]
            expected.append(total / 6)
        self.assertClose(masked, expected)
        self.assertClose(masked, decimate(values, 6).raw_spectrum * 6)

    def test_invalid_parameters(self):
        for period, offset in ((0, 0), (3, 0), (2, -1), (2, 2)):
            with self.assertRaises(ValueError):
                pulse_train(8, period, offset)
            with self.assertRaises(ValueError):
                decimate([1] * 8, period, offset)
        for values in ((), (float("nan"),), (float("inf"),)):
            with self.assertRaises(ValueError):
                decimate(values, 1)
        with self.assertRaises(TypeError):
            decimate([1j], 1)
        with self.assertRaises(TypeError):
            pulse_train(8, True)
        for args in ((1, 0, 0, 2), (1, 2, 0, 0), (1, 2, float("inf"), 2)):
            with self.assertRaises(ValueError):
                tone(*args)
