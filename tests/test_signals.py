"""Controles analíticos del capítulo 2 con ventanas sintéticas."""

from fractions import Fraction
from math import cos, inf, nan, pi, sin, sqrt, tau
import unittest

from image_processing.operations.signals import (
    delta, discrete_period, exponential, harmonic_period, parity, pulse, sample,
    sinusoid, step,
)


class SignalTests(unittest.TestCase):
    def test_sampling_units(self):
        self.assertEqual(sample(lambda t: 4 * t, range(-2, 3), 0.25), (-2, -1, 0, 1, 2))

    def test_common_axis(self):
        indices = range(-1, 2)
        for signal, expected in (
            (lambda t: sinusoid(t, 1, 1, 0), (0, 1, 0)),
            (lambda t: exponential(t, 1), (-1j, 1, 1j)),
            (lambda t: pulse(t, 0.5), (2, 2, 0)),
            (step, (0, 1, 1)),
        ):
            for actual, target in zip(sample(signal, indices, 0.25), expected, strict=True):
                self.assertAlmostEqual(actual, target, delta=1e-12)

    def test_phase_and_amplitude(self):
        for t, expected in ((0, 0), (0.125, 3), (0.375, -3), (0.625, 3)):
            self.assertAlmostEqual(sinusoid(t, 3, 2, -pi / 2), expected, delta=1e-12)

    def test_euler(self):
        for t, expected in ((0, 1), (pi / 2, 1j), (pi, -1), (-pi / 2, -1j)):
            value = exponential(t, 1 / tau)
            self.assertAlmostEqual(value.real, expected.real, delta=1e-12)
            self.assertAlmostEqual(value.imag, expected.imag, delta=1e-12)
            self.assertAlmostEqual(abs(value), 1, delta=1e-12)

    def test_unit_mass(self):
        for width in (1, 0.5, 0.25):
            dt = width / 8
            values = sample(lambda t: pulse(t, width), range(-8, 9), dt)
            self.assertEqual(sum(values) * dt, 1)
        shifted = tuple(delta(n - 2) for n in range(5))
        self.assertEqual(shifted, (0, 0, 1, 0, 0))
        self.assertEqual(sum(shifted), 1)

    def test_step_difference(self):
        self.assertEqual(tuple(step(n - 3) for n in range(2, 5)), (0, 1, 1))
        for n in range(-5, 6):
            self.assertEqual(step(n) - step(n - 1), delta(n))

    def test_period_and_counterexample(self):
        for t in (-0.1, 0, 0.375):
            self.assertAlmostEqual(exponential(t + 0.5, -2), exponential(t, -2), delta=1e-12)
            self.assertEqual(exponential(t, 0), 1)
        self.assertNotAlmostEqual(exponential(0.25, -2), exponential(0, -2), delta=1e-12)
        for shift in range(1, 11):
            self.assertNotEqual(step(-shift), step(0))

    def test_continuous_examples(self):
        cases = (
            (lambda t: sinusoid(t, 1, 12.5, 0), 1 / 12.5, 2 / 25),
            (lambda t: sin(5 * t) + cos(6 * t), harmonic_period((5, 6)), tau),
            (lambda t: sin(20 * t) - sin(4 * t), harmonic_period((20, 4)), pi / 2),
            (lambda t: sin(tau * t)**2, tau / (4 * pi), 0.5),
        )
        for signal, period, expected in cases:
            self.assertAlmostEqual(period, expected, delta=1e-12)
            for t in (0, 0.03125, -0.25):
                self.assertAlmostEqual(signal(t + period), signal(t), delta=1e-12)
            self.assertNotAlmostEqual(signal(0.03125 + period / 2), signal(0.03125), delta=1e-12)
        # En t = 0 ambos cosenos alcanzan el máximo. Ningún entero positivo
        # hace entero a k√2. Comprobamos los primeros diez candidatos.
        for k in range(1, 11):
            self.assertLess(cos(tau * k) + cos(tau * sqrt(2) * k), 2 - 1e-12)

    def test_discrete_examples(self):
        for numerator, expected in ((1, 100), (2, 50), (3, 100)):
            interval = Fraction(numerator, 10)
            period = discrete_period(Fraction(1, 10), interval)
            self.assertEqual(period, expected)
            values = sample(
                lambda t: sinusoid(t, 1, 0.1, 0), range(2 * period), float(interval)
            )
            for n in range(period):
                self.assertAlmostEqual(values[n], values[n + period], delta=1e-12)
            for shift in range(1, period):
                self.assertLess(values[shift], 1 - 1e-12)
        self.assertEqual(discrete_period(Fraction(0), Fraction(1)), 1)
        self.assertEqual(discrete_period(Fraction(-2, 3), Fraction(1)), 3)

    def test_parity_reconstruction(self):
        source = (1, 2, 3, 6, 8)
        even, odd = parity(source)
        self.assertEqual(even, (4.5, 4, 3, 4, 4.5))
        self.assertEqual(odd, (-3.5, -2, 0, 2, 3.5))
        self.assertEqual(tuple(a + b for a, b in zip(even, odd)), source)
        self.assertEqual(parity((7,)), ((7,), (0,)))

    def test_odd_product_and_energy(self):
        source = (1, 2, 3, 6, 8)
        even, odd = parity(source)
        product = tuple(a * b for a, b in zip(even, odd))
        for values in (odd, product):
            self.assertEqual(values[2], 0)
            self.assertEqual(values[::-1], tuple(-v for v in values))
            self.assertEqual(sum(values), 0)
        energies = tuple(sum(v * v for v in values) for values in (source, even, odd))
        self.assertEqual(energies, (114, 81.5, 32.5))
        self.assertEqual(energies[0], energies[1] + energies[2])

    def test_invalid_inputs(self):
        for invalid in (0, -1, inf, nan):
            with self.assertRaises(ValueError):
                sample(step, range(1), invalid)
            with self.assertRaises(ValueError):
                pulse(0, invalid)
        for invalid in ((), (1, 2), (nan,)):
            with self.assertRaises(ValueError):
                parity(invalid)
        for invalid in ((), (0,), (-1,), (1.5,)):
            with self.assertRaises(ValueError):
                harmonic_period(invalid)
        with self.assertRaises(TypeError):
            delta(0.5)
        with self.assertRaises(TypeError):
            discrete_period(Fraction(1), 0.1)
        with self.assertRaises(ValueError):
            discrete_period(Fraction(1), Fraction(0))
