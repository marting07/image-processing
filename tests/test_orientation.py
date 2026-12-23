"""Sintonía sobre ambos ejes, máscaras reales pares y rechazo de una trama."""

from concurrent.futures import CancelledError
from math import sqrt
import unittest

import numpy as np

from image_processing.lab.fourier import analyze
from image_processing.lab.orientation import study, tuning
from image_processing.operations.bands import band_gain
from image_processing.operations.oriented_band import oriented_gain


class OrientationTests(unittest.TestCase):
    def test_periodic_pair(self):
        for shape in ((1, 1), (9, 7), (8, 16)):
            h, w = shape
            for f in (0., .005, .125, -.37, .5):
                gain = oriented_gain(shape, f, 0, .05)
                np.testing.assert_allclose(gain[0], band_gain(w, w*f, .05*w),
                                           rtol=0, atol=1e-12)
                for y, x in np.ndindex(shape):
                    self.assertEqual(gain[y, x], gain[-y, -x])
                    self.assertTrue(0 <= gain[y, x] <= 1)

    def test_oriented_notch(self):
        # Dos tramas ortogonales alineadas a la rejilla de una FFT rectangular.
        y_tone = (30, 0, -30, 0)
        x_tone = (40, 0, -40, 0)
        plane = np.array([[120 + x_tone[x%4] + y_tone[y%4] for x in range(16)]
                          for y in range(8)], dtype=np.uint8)
        analysis, _ = analyze(plane, "gray", "fft", True, True)
        for angle in (0, 90):
            result = study(analysis, "fft", "band", .25, angle, .01)
            self.assertEqual(result.images[0][4, 12 if not angle else 8],
                             255 if not angle else 0)
            self.assertAlmostEqual(result.rms, (30 if angle else 40)/sqrt(2))
            for y, x in np.ndindex(plane.shape):
                expected = y_tone[y%4] if angle else x_tone[x%4]
                self.assertAlmostEqual(result.response[y, x], expected, delta=1e-10)
                self.assertEqual(result.images[2][y, x], int(plane[y, x])-expected)
        np.testing.assert_array_equal(analysis.plane, plane)

    def test_fractional_center_and_odd_shape(self):
        plane = np.full((5, 7), 120, dtype=np.uint8)
        a, _ = analyze(plane, "gray", "dft", True, True)
        result = study(a, "dft", "band", .3, 135, .06)
        self.assertLess(max(abs(complex(z).imag) for z in result.response.flat), 1e-10)
        for y, x in np.ndindex(plane.shape):
            self.assertAlmostEqual(result.gain[y, x], result.gain[-y, -x])
        fx, fy, u, v = tuning((5, 7), .3, 135)
        self.assertAlmostEqual(fx, -.3/sqrt(2))
        self.assertAlmostEqual(fy, .3/sqrt(2))
        self.assertAlmostEqual(u, 7*fx)
        self.assertAlmostEqual(v, 5*fy)

    def test_limits_and_cancel(self):
        for f in (0, .51, float("nan")):
            with self.assertRaises(ValueError):
                tuning((4, 8), f, 0)
        for s in (0, .6, float("inf")):
            with self.assertRaises(ValueError):
                oriented_gain((4, 8), .125, 0, s)
        with self.assertRaises(CancelledError):
            oriented_gain((4, 8), .125, 0, .01, cancelled=lambda: True)
