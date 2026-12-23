"""Ejemplo 6.2.3 y control de la rejilla de frecuencia de la DCT-II."""

from math import cos, pi, sin, sqrt
import unittest

import numpy as np

from image_processing.operations.dct import dct
from image_processing.operations.dct_noise import denoise


class DenoisingTests(unittest.TestCase):
    def assertClose(self, actual, expected):
        np.testing.assert_allclose(actual, expected, atol=1e-9, rtol=0)

    def test_example_623(self):
        result = denoise()
        self.assertClose(result.clean, [sin(n / 2) for n in range(64)])
        self.assertClose(result.noisy[:3], (0.04371389484, 0.40246390976, 0.90924511544))
        self.assertClose(result.spectrum, dct(result.noisy))
        self.assertEqual(result.masked, result.spectrum[:16] + (0.0,) * 48)
        self.assertClose(result.restored, dct(result.masked, inverse=True))
        self.assertClose(result.before, 0.32295118613)
        self.assertClose(result.after, 0.15858445953)
        self.assertLess(result.after, result.before)
        # Parseval permite verificar el error también en frecuencia.
        clean = dct(result.clean)
        for values, rmse in ((result.spectrum, result.before), (result.masked, result.after)):
            self.assertClose(sum((a - b) ** 2 for a, b in zip(values, clean)), 64 * rmse**2)

    def test_frequency_grid(self):
        for k in (9, 10, 11, 15, 16):
            tone = [cos(pi * (n + 0.5) * k / 64) for n in range(64)]
            expected = [0.0] * 64
            expected[k] = sqrt(32)
            self.assertClose(dct(tone), expected)
        result = denoise()
        for spectrum in (dct(result.clean), result.spectrum):
            self.assertEqual(max(range(64), key=lambda k: abs(spectrum[k])), 11)
        self.assertClose(result.spectrum[11], -4.11247926764)

    def test_cutoff(self):
        empty = denoise(0)
        self.assertEqual(empty.restored, (0.0,) * 64)
        self.assertClose(empty.after, 0.70074670236)
        full = denoise(64)
        self.assertEqual(full.masked, full.spectrum)
        self.assertClose(full.restored, full.noisy)
        self.assertClose(full.after, full.before)
        for keep in (1, 8, 12, 32, 63):
            filtered = denoise(keep)
            self.assertEqual(filtered.masked[:keep], full.spectrum[:keep])
            self.assertEqual(filtered.masked[keep:], (0.0,) * (64 - keep))

    def test_seed(self):
        self.assertEqual(denoise(), denoise(16, 623))
        self.assertNotEqual(denoise().noisy, denoise(seed=624).noisy)

    def test_invalid_parameters(self):
        for keep in (-1, 65):
            with self.assertRaises(ValueError):
                denoise(keep)
        for invalid in (True, 16.0, "16", None):
            with self.assertRaises(TypeError):
                denoise(invalid)
            with self.assertRaises(TypeError):
                denoise(seed=invalid)
