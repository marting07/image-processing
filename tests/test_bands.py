"""Sintonía, ganancia medida y complemento antes de cuantizar."""

import math
import unittest

from image_processing.lab.band_signals import example, study
from image_processing.operations.bands import band_gain, image_bins, split_bands, tone_bin
from image_processing.operations.fourier import transform1d


class BandsTests(unittest.TestCase):
    def test_signed_units_and_rectangular_shape(self):
        self.assertEqual(tone_bin(128, -100, 800), -16)
        self.assertEqual(image_bins((20, 30), .25, -.125), (7.5, -2.5))
        self.assertEqual(image_bins((9, 7), -.5, .5), (-3.5, 4.5))

    def test_invalid_inputs(self):
        for args in ((0, 0, 1), (8, 5, 1), (8, math.nan, 1), (8, 0, math.inf), (8, 0, 0)):
            with self.assertRaises(ValueError):
                band_gain(*args)
        for args in ((8, 4.1, 8), (8, 0, 0), (8, 1, math.inf)):
            with self.assertRaises(ValueError):
                tone_bin(*args)
        with self.assertRaises(ValueError):
            image_bins((2, 3), .3, -.51)
        with self.assertRaises(TypeError):
            split_bands([1j], 0, 1)

    def test_periodicity_overlap_and_self_conjugate_centers(self):
        for k in (0, 8):
            h = band_gain(16, k, 1)
            self.assertEqual(h[k], 1)
            self.assertAlmostEqual(h[k - 1], math.exp(-.5))
        for n in (1, 7, 8):
            gain = band_gain(n, .25, 1)
            self.assertEqual(gain, band_gain(n, -.25, 1))
            for k, h in enumerate(gain):
                self.assertEqual(h, gain[-k])
                self.assertTrue(0 <= h <= 1)
            values = tuple(range(n))
            bands = split_bands(values, .25, 1)
            for x, p, r in zip(values, bands.passed, bands.rejected, strict=True):
                self.assertAlmostEqual(p + r, x, delta=1e-12)

    def test_pass_and_notch_on_three_tones(self):
        source = example("mix")
        bands = split_bands(source.samples, 12, .5)
        for x, y in zip(source.clean, bands.passed, strict=True):
            self.assertAlmostEqual(x, y, delta=1e-12)
        for samples, expected in ((bands.passed, (0, 1, 0)), (bands.rejected, (1, 0, 1))):
            out = transform1d(samples)
            for k, gain in zip((4, 12, 24), expected, strict=True):
                self.assertAlmostEqual(abs(out[k] / bands.spectrum[k]), gain, delta=1e-12)

    def test_fractional_tone_shift_and_width(self):
        source = example("gaussian")
        self.assertAlmostEqual(source.target, 32 / math.tau)
        self.assertEqual(source, example("gaussian"))
        _, _, before, after, error = study(source, source.target, .5)
        self.assertAlmostEqual(before, .516309, places=6)
        self.assertAlmostEqual(after, .153538, places=6)
        self.assertLess(error, 1e-12)
        self.assertAlmostEqual(study(source, source.target + 2, .5)[3], .703647, places=6)
        self.assertAlmostEqual(study(source, source.target, 2)[3], .179228, places=6)
        h = band_gain(64, source.target, .5)
        self.assertAlmostEqual(h[5], math.exp(-2 * (5 - source.target)**2))

    def test_recover_100_hz(self):
        for rate, k, expected in ((800, 16, .035844), (1600, 8, .076046)):
            source = example("tuning", rate)
            self.assertEqual(source.target, k)
            signal, _, before, after, _ = study(source, k, .5)
            self.assertAlmostEqual(before, .541791, places=6)
            self.assertAlmostEqual(after, expected, places=6)
            spectrum = transform1d(signal.series[1])
            self.assertEqual(max(range(65), key=lambda i: abs(spectrum[i])), k)
