"""Ganancias con signo medidas tras la inversa, antes de cuantizar."""

import unittest
from math import exp

import numpy as np

from image_processing.lab.filtering import FAMILIES, SPATIAL, Filter, filter_plane
from image_processing.operations.fourier import transform2d
from image_processing.operations.sequence_filter import convolve


def tones():
    """Dos cosenos ortogonales exactos en una imagen de ocho columnas."""
    plane = np.empty((4, 8), dtype=np.uint8)
    for y in range(4):
        for x in range(8):
            plane[y, x] = 128 + 40 * (1, 0, -1, 0)[x % 4] + 20 * (-1)**y
    return plane


def gains(plane):
    """Contrastes entre crestas y valles, divididos por los de la entrada."""
    peak = complex(plane[0, 0])
    return (peak - complex(plane[0, 2])) / 80, (peak - complex(plane[1, 0])) / 40


class FilterGainTests(unittest.TestCase):
    def test_periodic_two_tap_examples(self):
        step = (1, 1, 1, 2, 2, 2, 2, 1, 1, 1)
        average = (0.5, 0.5)
        low = convolve(step, average, "periodic")
        self.assertEqual(low, (1, 1, 1, 1.5, 2, 2, 2, 1.5, 1, 1))
        twice = convolve(low, average, "periodic")
        self.assertEqual(twice, convolve(step, (0.25, 0.5, 0.25), "periodic"))
        high = convolve(step, (-0.5, 0.5), "periodic")
        self.assertEqual(high, (0, 0, 0, -0.5, 0, 0, 0, 0.5, 0, 0))

    def test_constant_and_complementary_tones(self):
        flat = np.full((4, 8), 128, dtype=np.uint8)
        image = tones()
        flat_fft = transform2d(flat, "fft")
        image_fft = transform2d(image, "fft")
        expected = {
            "mean": (1 / 3, -1 / 3),
            "binomial": (1 / 2, 0),
            "ideal": (1, 0),
            "gaussian": (exp(-0.5), exp(-2)),
            "butterworth": (1 / 2, 1 / 17),
        }
        for kind in FAMILIES:
            with self.subTest(kind=kind):
                bands = []
                for high in (False, True):
                    spec = Filter(kind, high, size=3, cutoff=0.25, order=2)
                    constant = filter_plane(flat, flat_fft, "fft", spec)
                    np.testing.assert_allclose(constant.inverse, 0 if high else 128,
                                               atol=1e-10, rtol=0)
                    band = filter_plane(image, image_fft, "fft", spec)
                    bands.append(band.inverse)
                    for actual, low in zip(gains(band.inverse), expected[kind], strict=True):
                        self.assertAlmostEqual(actual, 1 - low if high else low, delta=1e-10)
                    if kind in SPATIAL:
                        self.assertLess(constant.difference, 1e-10)
                        self.assertLess(band.difference, 1e-10)
                low_plane, high_plane = bands
                for y in range(4):
                    for x in range(8):
                        total = complex(low_plane[y, x]) + complex(high_plane[y, x])
                        self.assertAlmostEqual(total, int(image[y, x]), delta=1e-10)

    def test_butterworth_order_and_cutoff(self):
        image = tones()
        spectrum = transform2d(image, "fft")
        for order, denominator in ((1, 5), (2, 17), (4, 257), (8, 65537)):
            with self.subTest(order=order):
                for cutoff, expected in ((0.25, (0.5, 1 / denominator)),
                                         (0.5, (1 - 1 / denominator, 0.5))):
                    spec = Filter("butterworth", False, cutoff=cutoff, order=order)
                    band = filter_plane(image, spectrum, "fft", spec)
                    np.testing.assert_allclose(gains(band.inverse), expected, atol=1e-10, rtol=0)
