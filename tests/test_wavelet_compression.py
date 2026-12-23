"""Presupuesto, soporte y pérdidas de la figura 6.20."""

from concurrent.futures import CancelledError
from math import inf, sqrt
import unittest

import numpy as np

from image_processing.lab.wavelet_study import study
from image_processing.operations.dct_compression import compare_count, prepare
from image_processing.operations.wavelet_compression import compress


def ramp():
    return np.array([[(16*x + 11*y) % 256 for x in range(16)] for y in range(8)],
                    dtype=np.uint8)


class WaveletCompressionTests(unittest.TestCase):
    def test_figure_620(self):
        plane = ramp()
        errors = (27.463612, 47.023930, 66.627697)
        for level in (1, 2, 3):
            side = 2**level
            coefficients, r = compress(plane, level)
            self.assertEqual(r.count, 128 // side**2)
            self.assertAlmostEqual(r.rmse, errors[level-1], delta=1e-6)
            total = sum(int(v)**2 for v in plane.flat)
            self.assertAlmostEqual(r.energy, 1 - r.rmse**2 * plane.size / total)
            for y, x in np.ndindex(plane.shape):
                self.assertEqual(r.mask[y, x], 255 if y < 8//side and x < 16//side else 0)
            for y in range(0, 8, side):
                for x in range(0, 16, side):
                    block = plane[y:y+side, x:x+side]
                    mean = sum(map(int, block.flat)) / side**2
                    self.assertAlmostEqual(coefficients[y//side, x//side], side * mean)
                    np.testing.assert_allclose(r.restored[y:y+side, x:x+side], mean,
                                               atol=1e-9, rtol=0)

    def test_equal_positions_and_input(self):
        plane = ramp()
        spectra = prepare(plane)
        for level in (1, 2, 3):
            for keep in ("LL", "Hx", "Hy", "HH", "all"):
                result = study(spectra, level, keep)
                area = plane.size // 4**level
                count = plane.size if keep == "all" else area * (1 if keep == "LL" else 2)
                for view in result.views:
                    self.assertEqual(view.result.count, count)
                    self.assertEqual(list(view.result.mask.flat).count(255), count)
                    if keep == "all":
                        self.assertLess(view.result.maximum, 1e-9)
                        np.testing.assert_array_equal(view.image, plane)
                if keep == "LL" and level == 3:
                    haar, whole, tiles = result.views
                    np.testing.assert_allclose(haar.result.restored, tiles.result.restored,
                                               atol=1e-9, rtol=0)
                    self.assertAlmostEqual(whole.result.rmse, 67.113610, delta=1e-6)
        np.testing.assert_array_equal(spectra.original, ramp())
        np.testing.assert_array_equal(plane, ramp())

    def test_keep_oriented_band(self):
        for keep in ("Hx", "Hy", "HH"):
            plane = np.empty((8, 8), dtype=np.uint8)
            for y, x in np.ndindex(plane.shape):
                index = {"Hx": x, "Hy": y, "HH": 2*(x//2+y//2)}[keep]
                plane[y, x] = 100 + 40 * ((index // 2) % 2)
            for band in ("Hx", "Hy", "HH"):
                _, result = compress(plane, 2, band)
                self.assertAlmostEqual(result.rmse, 0 if band == keep else 20)
                self.assertEqual(result.count, 8)

    def test_reflection_and_zero_energy(self):
        z = study(np.zeros((1, 1), dtype=np.uint8), 3, "LL")
        r = z.views[0].result
        self.assertEqual((r.count, r.energy, r.psnr), (1, None, inf))
        self.assertEqual((z.preview[0, 0], z.preview[0, 1]), (0, 128))
        plane = np.array([[0, 10, 50]], dtype=np.uint8)
        for view in study(prepare(plane), 3, "LL").views:
            self.assertEqual(view.result.mask.shape, (8, 8))
            self.assertEqual(view.image.shape, plane.shape)
            self.assertAlmostEqual(view.result.rmse, sqrt((17.5**2 + 7.5**2 + 32.5**2)/3))
            np.testing.assert_array_equal(view.image, [[18, 18, 18]])

    def test_invalid_and_cancelled(self):
        for level, band in ((0, "LL"), (4, "all"), (True, "LL"), (1, "xy")):
            with self.assertRaises(ValueError):
                compress(ramp(), level, band)
        for shape in ((2, 3, 3), (513, 8)):
            with self.assertRaises(ValueError):
                compress(np.zeros(shape, dtype=np.uint8), 1)
        for n in (True, 0, 65, .5):
            with self.assertRaises(ValueError):
                compare_count(prepare(ramp()), n)
        with self.assertRaises(CancelledError):
            study(ramp(), 1, "LL", cancelled=lambda: True)
