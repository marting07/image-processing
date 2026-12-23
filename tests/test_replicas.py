"""Controles para §5.10–5.10.3 con frecuencias en Hz."""

import unittest
from cmath import exp
from math import inf, nan, sin, tau

from image_processing.operations.fourier import transform1d
from image_processing.operations.replicas import comb_lines, periodic_lines, replicas


class ReplicaTests(unittest.TestCase):
    def test_separation_and_touch(self):
        for rate in (24, 16):
            frequencies = tuple(i / 4 for i in range(-32, 33))
            result = replicas(frequencies, 8, rate)
            self.assertEqual(result.overlap, 0)
            self.assertEqual(result.base[::16], (0, 0.5, 1, 0.5, 0))
            self.assertEqual(tuple(x / rate for x in result.sampled), result.base)
        self.assertEqual(replicas((8, 12, 16), 8, 24).sampled, (0, 0, 0))
        self.assertEqual(replicas((7, 8, 9), 8, 16).sampled, (2, 0, 2))

    def test_nyquist_sine(self):
        for n in range(-8, 9):
            self.assertLess(abs(sin(tau * 8 * n / 16)), 1e-9)
        self.assertAlmostEqual(sin(tau * 8 / 32), 1)

    def test_periodic_lines(self):
        lines = periodic_lines(0.25, {1: -1j, -1: 1j, 0: 3})
        self.assertEqual(lines, ((-4, 1j), (0, 3), (4, -1j)))
        for n in range(17):
            t = n / 64
            value = 0j
            for line in lines:
                value += line.weight * exp(1j * tau * line.hz * t)
            self.assertLess(abs(value - (3 + 2 * sin(tau * 4 * t))), 1e-9)

    def test_comb_and_finite_dft(self):
        lines = comb_lines(1 / 8, 2)
        self.assertEqual(tuple(line.hz for line in lines), (-16, -8, 0, 8, 16))
        self.assertEqual(tuple(line.weight for line in lines), (8,) * 5)
        # A 32 Hz, dos periodos de cuatro muestras producen cuatro bins pares.
        spectrum = transform1d((1, 0, 0, 0) * 2, "dft")
        for k, value in enumerate(spectrum):
            self.assertLess(abs(value - (0 if k % 2 else 2)), 1e-9)

    def test_overlap(self):
        frequencies = tuple(i / 4 for i in range(-144, 145))
        for rate, width, midpoint in ((24, 0, 0), (16, 0, 0), (12, 4, 6)):
            result = replicas(frequencies, 8, rate)
            self.assertEqual(result.overlap, width)
            self.assertEqual(result.sampled[144 + 2 * rate], midpoint)
            error = 0.0
            for i in range(112, 177):
                error = max(error, abs(result.sampled[i] / rate - result.base[i]))
            self.assertEqual(error, 0.5 if rate == 12 else 0)
            self.assertEqual(result.sampled[4 * rate:], result.sampled[:-4 * rate])
            self.assertEqual(result.sampled, result.sampled[::-1])
        self.assertEqual(replicas((4, 5, 6, 7, 8), 8, 12).sampled, (6,) * 5)

    def test_many_copies(self):
        # La ventana de consulta no limita el conjunto de centros que contribuyen.
        frequencies = (-37.25, -0.5, 0, 1, 39.5)
        result = replicas(frequencies, 8, 2.5)
        for f, value in zip(frequencies, result.sampled, strict=True):
            expected = 0.0
            for k in range(-20, 21):
                expected += 2.5 * max(0, 1 - abs(f - 2.5 * k) / 8)
            self.assertAlmostEqual(value, expected, delta=1e-9)

    def test_invalid_inputs(self):
        for value in (0, -1, inf, nan):
            with self.assertRaises(ValueError):
                comb_lines(value, 0)
            with self.assertRaises(ValueError):
                replicas((1,), value, 12)
            with self.assertRaises(ValueError):
                replicas((1,), 8, value)
        with self.assertRaises(ValueError):
            replicas((inf,), 8, 12)
        with self.assertRaises(ValueError):
            periodic_lines(1, {0: nan})
        with self.assertRaises(TypeError):
            periodic_lines(1, {0.5: 1})
        with self.assertRaises(ValueError):
            comb_lines(1, -1)
        with self.assertRaises(TypeError):
            comb_lines(1, True)
