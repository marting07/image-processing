import unittest
from cmath import exp
from concurrent.futures import CancelledError
from math import cos, tau

import numpy as np

from image_processing.operations.gabor import gabor1d, gabor2d, kernel1d


class GaborTests(unittest.TestCase):
    def test_kernel_quadrature(self):
        # Para σ=1/2 la gaussiana vale exp(−2k²) antes de normalizar.
        a, b = exp(-2).real, exp(-8).real
        mass = 1 + 2 * (a + b)
        weights = kernel1d(0.25, 0.5)
        expected = [-b, -1j * a, 1, 1j * a, -b]
        np.testing.assert_allclose(weights, [z / mass for z in expected], atol=1e-14, rtol=0)
        self.assertEqual(len(kernel1d(0, 1.1)), 9)
        self.assertEqual(len(kernel1d(0, 6)), 37)

    def test_tone_gain_and_phase(self):
        tone = np.array([exp(1j * (tau * n / 8 + 0.37)) for n in range(32)])
        original = tone.copy()
        tuned = gabor1d(tone, 1 / 8, 2)
        opposite = gabor1d(tone, -1 / 8, 2)
        np.testing.assert_allclose(tuned, original, atol=1e-13, rtol=0)
        for value in opposite:
            self.assertAlmostEqual(abs(complex(value)), 0.007066770844692, places=13)
        np.testing.assert_array_equal(tone, original)

    def test_nyquist(self):
        tone = np.array([1.0, -1.0] * 4)
        for f in (-0.5, 0.5):
            np.testing.assert_allclose(gabor1d(tone, f, 2), tone, atol=1e-14, rtol=0)

    def test_stripe_orientation(self):
        pattern = np.array([[cos(tau * (x - y) / 8) for x in range(16)] for y in range(16)])
        tuned = gabor2d(pattern, 1 / 8, -1 / 8, 2)
        perpendicular = gabor2d(pattern, 1 / 8, 1 / 8, 2)
        self.assertAlmostEqual(complex(tuned[0, 0]), 0.500024969625086, places=13)
        self.assertAlmostEqual(complex(tuned[0, 2]), 0.499975030374914j, places=13)
        self.assertAlmostEqual(abs(complex(perpendicular[0, 0])), 0.007066770844692, places=13)
        for fy, result in ((-1 / 8, tuned), (1 / 8, perpendicular)):
            reference = gabor2d(pattern, 1 / 8, fy, 2, direct=True)
            np.testing.assert_allclose(result, reference, atol=1e-13, rtol=0)

    def test_direct_matches_separable(self):
        for height, width in ((1, 1), (1, 7), (5, 1), (3, 8)):
            data = np.array([[complex(3 * y + x, x - y) for x in range(width)]
                             for y in range(height)])
            original = data.copy()
            reference = gabor2d(data, -0.2, 0.35, 2, direct=True)
            result = gabor2d(data, -0.2, 0.35, 2)
            np.testing.assert_allclose(result, reference, atol=1e-12, rtol=0)
            np.testing.assert_array_equal(data, original)
            self.assertFalse(np.shares_memory(result, data))

    def test_periodic_impulse(self):
        data = np.zeros((7, 9), dtype=np.uint8)
        data[0, 0] = 1
        result = gabor2d(data, 0.25, -0.125, 0.5)
        self.assertEqual(result.dtype, np.complex128)
        mass = 1 + 2 * (exp(-2).real + exp(-8).real)
        for y in range(-3, 4):
            for x in range(-4, 5):
                value = 0j
                if abs(x) <= 2 and abs(y) <= 2:
                    value = exp(-2 * (x*x + y*y) + 1j * tau * (x/4 - y/8)) / mass**2
                self.assertAlmostEqual(complex(result[y, x]), value, places=14)

    def test_invalid_parameters_and_data(self):
        for f, sigma in ((0.51, 1), (-0.51, 1), (float("nan"), 1), (0, float("inf")),
                         (0, 0.49), (0, 6.1)):
            with self.assertRaises(ValueError):
                kernel1d(f, sigma)
        with self.assertRaises(TypeError):
            kernel1d(False, 1)
        with self.assertRaises(TypeError):
            gabor2d(np.zeros((1, 1), dtype=np.int32), 0, 0, 1)
        with self.assertRaises(TypeError):
            gabor2d(np.zeros((1, 1)), 0, 0, 1, direct=1)
        for plane in (np.empty((0, 3)), np.empty((1, 1, 3)), np.array([[float("nan")]])):
            for direct in (True, False):
                with self.assertRaises(ValueError):
                    gabor2d(plane, 0, 0, 1, direct=direct)

    def test_cancel_during_filtering(self):
        for direct in (False, True):
            checks = iter([False, False, True])
            with self.assertRaises(CancelledError):
                gabor2d(np.zeros((8, 8)), 0, 0, 1, direct=direct, cancelled=lambda: next(checks))
