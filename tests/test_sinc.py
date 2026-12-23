"""Reconstrucción sinc y los tres ejemplos de §§5.10.4–5.10.5."""

from math import cos, pi, sin, sqrt, tau
import unittest

from image_processing.operations.fourier import transform1d
from image_processing.operations.sinc import (
    interpolate,
    printed_interpolate,
    sinc,
    squared_sine,
    squared_sine_samples,
)


class InterpolationTest(unittest.TestCase):
    def test_cardinal_kernel_and_periodic_nodes(self):
        x = (1.25, -2, 3.75)
        for n in range(-9, 10):
            self.assertEqual(sinc(n), float(n == 0))
            for radius in (1, 2, 10):
                self.assertEqual(interpolate(x, n, radius), x[n % len(x)])

    def test_signed_weights_and_wrap(self):
        x = (1, 2, 3, 4)
        # En −0.5 intervienen 4 y 1, luego se agregan 3 y 2 con signo opuesto.
        self.assertAlmostEqual(interpolate(x, -0.5, 1), 10 / pi)
        self.assertAlmostEqual(interpolate(x, -0.5, 2), 10 / pi - 10 / (3 * pi))
        self.assertAlmostEqual(interpolate((1,), 0.5, 1), 4 / pi)
        for u in (-0.25, 3.75, 7.75):
            self.assertAlmostEqual(interpolate(x, u, 1), (4 / 3 + 1) * sqrt(8) / pi)

    def test_invalid_inputs(self):
        for radius in (True, 1.5):
            with self.assertRaises(TypeError):
                interpolate((1,), 0, radius)
        for radius in (0, -1):
            with self.assertRaises(ValueError):
                interpolate((1,), 0, radius)
        for x, u in (((), 0), ((1,), float("inf")), ((float("nan"),), 0.5)):
            with self.assertRaises(ValueError):
                interpolate(x, u, 1)
        with self.assertRaises(TypeError):
            interpolate((1j,), 0, 1)
        with self.assertRaises(ValueError):
            squared_sine_samples(0)


class SamplingExamplesTest(unittest.TestCase):
    def test_example_1_nyquist(self):
        def signal(t):
            return 1 + cos(2000 * pi * t) + sin(4000 * pi * t)

        # Un milisegundo a 8 kHz separa las líneas en pasos de 1 kHz.
        spectrum = transform1d(tuple(signal(n / 8000) for n in range(8)))
        for z, expected in zip(spectrum, (8, 4, -4j, 0, 0, 0, 4j, 4), strict=True):
            self.assertAlmostEqual(z, expected, delta=1e-9)
        for n in range(8):
            self.assertAlmostEqual(signal(n / 4000), 1 + cos(pi * n / 2), delta=1e-9)

        self.assertEqual(200 * sinc(0), 200)
        for n in range(1, 5):
            self.assertEqual(200 * sinc(200 * (n / 200)), 0)
            t = (n - 0.5) / 200
            self.assertAlmostEqual(200 * sinc(200 * t), sin(200 * pi * t) / (pi * t))

    def test_example_2_spectra(self):
        for period, k in ((5 / 256, 25), (5 / 128, 50)):
            samples = squared_sine_samples(period)
            self.assertEqual(len(samples), 128)
            predicted = {0: 64, k: -32, 128 - k: -32}
            for i, z in enumerate(transform1d(samples)):
                self.assertLess(abs(z - predicted.get(i, 0)), 1e-9)

    def test_midpoint_rmse(self):
        for period, expected in (
            (5 / 256, (0.040277384, 0.003287560)),
            (5 / 128, (0.070880706, 0.005776912)),
        ):
            samples = squared_sine_samples(period)
            for radius, target in zip((4, 64), expected, strict=True):
                total = 0.0
                for n, value in enumerate(samples):
                    self.assertEqual(interpolate(samples, n, radius), value)
                    u = n + 0.5
                    reference = (1 - cos(tau * 10 * u * period)) / 2
                    total += (interpolate(samples, u, radius) - reference) ** 2
                self.assertAlmostEqual(sqrt(total / len(samples)), target, delta=1e-9)

    def test_example_3_fixed_window(self):
        period = 5 / 128
        x = squared_sine_samples(period)
        for u, printed in ((1, 0.886505), (1.5, 0.928864), (2, 0.402455)):
            self.assertEqual(round(printed_interpolate(x, u), 6), printed)
            self.assertEqual(round(squared_sine(u * period), 6), printed)
        self.assertAlmostEqual(printed_interpolate(x, 1.5), 0.928864337927, delta=1e-12)
        self.assertAlmostEqual(interpolate(x, 1.5, 384), 0.927394630343, delta=1e-12)
        # Los límites fijos incluyen −3N y excluyen +3N.
        self.assertEqual(printed_interpolate((2,), -3), 2)
        self.assertEqual(printed_interpolate((2,), 3), 0)
