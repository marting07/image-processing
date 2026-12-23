"""Haar 2D. Signos, orientación y reconstrucción sin cuantización."""

from concurrent.futures import CancelledError
from math import fsum
from unittest import TestCase

import numpy as np

from image_processing.operations.wavelet_planes import band_at, wavelet2d


def direct(plane, levels):
    """Referencia independiente por productos con las cuatro bases de 2 × 2."""
    result = np.array(plane, dtype=np.float64, copy=True)
    h, w = plane.shape
    for _ in range(levels):
        previous = result.copy()
        h //= 2
        w //= 2
        for y in range(h):
            for x in range(w):
                a, b = float(previous[2*y, 2*x]), float(previous[2*y, 2*x+1])
                c, d = float(previous[2*y+1, 2*x]), float(previous[2*y+1, 2*x+1])
                result[y, x] = (a+b+c+d) / 2
                result[y, x+w] = (a-b+c-d) / 2
                result[y+h, x] = (a+b-c-d) / 2
                result[y+h, x+w] = (a-b-c+d) / 2
    return result


class WaveletPlanesTest(TestCase):
    def test_four_bands(self):
        for name, row, column in (("LL", 0, 0), ("Hx", 0, 1), ("Hy", 1, 0), ("HH", 1, 1)):
            with self.subTest(band=name):
                plane = np.array([[3.0 * (-1)**(column*x + row*y) for x in range(6)]
                                  for y in range(4)])
                expected = np.zeros((4, 6))
                expected[2*row:2*row+2, 3*column:3*column+3] = 6
                np.testing.assert_allclose(wavelet2d(plane, 1), expected, atol=1e-12, rtol=0)
                self.assertEqual(band_at(plane.shape, 1, 3*column, 2*row), (1, name))

    def test_signs_and_impulses(self):
        plane = np.array([[1, 2], [3, 8]], dtype=np.uint8)
        np.testing.assert_allclose(wavelet2d(plane, 1), [[7, -3], [-4, 2]], atol=1e-12, rtol=0)
        for y in range(4):
            for x in range(8):
                impulse = np.zeros((4, 8))
                impulse[y, x] = 1
                expected = direct(impulse, 2)
                np.testing.assert_allclose(wavelet2d(impulse, 2), expected, atol=1e-12, rtol=0)
                restored = wavelet2d(expected, 2, inverse=True)
                np.testing.assert_allclose(restored, impulse, atol=1e-12, rtol=0)

    def test_rectangular_levels_and_energy(self):
        plane = np.array([[(17*x + 13*y + x*y) % 256 for x in range(24)]
                          for y in range(16)], dtype=np.uint8)
        plane.flags.writeable = False
        energy = fsum(float(v)**2 for v in plane.flat)
        for levels in range(4):
            with self.subTest(levels=levels):
                expected = direct(plane, levels)
                result = wavelet2d(plane, levels)
                self.assertEqual(result.dtype, np.float64)
                self.assertEqual(result.shape, plane.shape)
                np.testing.assert_allclose(result, expected, atol=1e-9, rtol=0)
                self.assertAlmostEqual(fsum(float(v)**2 for v in result.flat) / energy,
                                       1, delta=1e-12)
                restored = wavelet2d(result, levels, inverse=True)
                np.testing.assert_allclose(restored, plane, atol=1e-9, rtol=0)

    def test_maximum_depth_and_band_boundaries(self):
        plane = np.zeros((512, 512))
        plane[511, 511] = 1
        result = wavelet2d(plane, 9)
        self.assertEqual(band_at(plane.shape, 9, 0, 0), (9, "LL"))
        self.assertAlmostEqual(result[0, 0], 1 / 512)
        for level in range(1, 10):
            start = 512 >> level
            for x, y, name in ((start, 0, "Hx"), (0, start, "Hy"), (start, start, "HH")):
                self.assertEqual(band_at(plane.shape, 9, x, y), (level, name))
        np.testing.assert_allclose(wavelet2d(result, 9, inverse=True), plane, atol=1e-12, rtol=0)

    def test_identity_and_limits(self):
        for shape in ((1, 1), (1, 5), (3, 1), (3, 7)):
            plane = np.zeros(shape)
            result = wavelet2d(plane, 0)
            result[0, 0] = 1
            self.assertEqual(plane[0, 0], 0)
            self.assertEqual(band_at(shape, 0, 0, 0), (0, "LL"))
        for shape in ((0, 1), (1, 513), (2, 3, 1), (4, 6), (6, 4)):
            with self.assertRaises(ValueError):
                wavelet2d(np.zeros(shape), 2)
        for plane in ([[1]], np.zeros((1, 1), dtype=np.float32)):
            with self.assertRaises(TypeError):
                wavelet2d(plane, 0)
        for level in (-1, 10, 10**8):
            with self.assertRaises(ValueError):
                wavelet2d(np.zeros((2, 2)), level)
        for invalid in (True, 1.5):
            with self.assertRaises(TypeError):
                wavelet2d(np.zeros((2, 2)), invalid)
            with self.assertRaises(TypeError):
                band_at((2, 2), 1, 0, invalid)
        with self.assertRaises(TypeError):
            wavelet2d(np.zeros((2, 2)), 1, inverse=1)
        for x, y in ((-1, 0), (0, -1), (4, 0), (0, 2)):
            with self.assertRaises(ValueError):
                band_at((2, 4), 1, x, y)

    def test_nonfinite_and_overflow(self):
        for invalid in (float("nan"), float("inf"), -float("inf")):
            for levels in (0, 1):
                with self.assertRaises(ValueError):
                    wavelet2d(np.array([[1, 2], [3, invalid]]), levels)
        with self.assertRaises(ValueError):
            wavelet2d(np.full((2, 2), 1e308), 1)

    def test_cancel_mid_transform(self):
        for inverse in (False, True):
            checks = iter([False] * 10 + [True])
            plane = np.zeros((8, 8))
            plane[1, 1] = 1
            original = plane.copy()
            with self.assertRaises(CancelledError):
                wavelet2d(plane, 2, inverse=inverse, cancelled=lambda: next(checks))
            np.testing.assert_array_equal(plane, original)
