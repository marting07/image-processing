"""La comparación se hace con signo, antes del redondeo y la saturación."""

from concurrent.futures import CancelledError
import unittest

import numpy as np

from image_processing.lab.filtering import FAMILIES, SPATIAL, Filter, filter_plane
from image_processing.operations.fourier import transform2d
from image_processing.operations.neighborhood import WINDOW_SIZES


class FilteringTests(unittest.TestCase):
    def test_both_domains_with_repeated_wrap_and_odd_rectangles(self):
        for method, shape in (("fft", (1, 8)), ("fft", (8, 4)), ("dft", (5, 7))):
            image = np.arange(shape[0] * shape[1], dtype=np.uint8).reshape(shape)
            image[0, 0] = 197
            coefficients = transform2d(image, method)
            for kind in SPATIAL:
                for size in WINDOW_SIZES:
                    for high in (False, True):
                        with self.subTest(method=method, shape=shape, filter=kind, n=size, high=high):
                            result = filter_plane(image, coefficients, method, Filter(kind, high, size))
                            self.assertLess(result.difference, 1e-9)
                            np.testing.assert_array_equal(result.output, result.spatial_view)

    def test_rounding_negative_lobes_and_saturation(self):
        image = np.zeros((5, 5), dtype=np.uint8)
        image[0, 0] = 180
        coefficients = transform2d(image, "dft")
        high = filter_plane(image, coefficients, "dft", Filter("binomial", True, 3))
        self.assertEqual(high.spatial[0, 0], 135)
        self.assertEqual(high.output[0, 0], 255)
        self.assertAlmostEqual(high.inverse[0, -1], -22.5)
        self.assertEqual(high.output[0, -1], 106)
        mean = filter_plane(image, coefficients, "dft", Filter("mean", True, 3))
        self.assertAlmostEqual(mean.inverse[-1, -1], -20)
        self.assertEqual(mean.output[-1, -1], 108)
        self.assertEqual(mean.output[2, 2], 128)

    def test_complements_recover_input_before_display(self):
        image = np.array([[45, 2, 255], [10, 0, 75]], dtype=np.uint8)
        source = transform2d(image, "dft")
        for kind in FAMILIES:
            low, high = (filter_plane(image, source, "dft", Filter(kind, band))
                         for band in (False, True))
            np.testing.assert_allclose(low.inverse + high.inverse, image, atol=1e-10, rtol=0)
            self.assertLess(high.imaginary, 1e-10)
            self.assertEqual(low.mask[1, 1], 255)
            self.assertEqual(low.spectrum[1, 1], 255)
            self.assertEqual(high.mask[1, 1], 0)
            self.assertEqual(high.spectrum[1, 1], 0)
            self.assertEqual(high.difference is None, kind not in SPATIAL)

    def test_zero_and_constant(self):
        for level in (0, 217):
            image = np.full((4, 8), level, dtype=np.uint8)
            source = transform2d(image, "fft")
            for kind in FAMILIES:
                result = filter_plane(image, source, "fft", Filter(kind, True))
                np.testing.assert_allclose(result.inverse, 0, atol=1e-10)
                np.testing.assert_array_equal(result.output, 128)
                np.testing.assert_array_equal(result.spectrum, 0)

    def test_invalid_plane_and_cancellation(self):
        image = np.zeros((4, 4), dtype=np.uint8)
        source = transform2d(image, "fft")
        spec = Filter("mean", False)
        for invalid in (image[:2], np.zeros((4, 4, 3), dtype=np.uint8)):
            with self.assertRaises(ValueError):
                filter_plane(invalid, source, "fft", spec)
        with self.assertRaises(TypeError):
            filter_plane(image, None, "fft", spec)
        with self.assertRaises(CancelledError):
            filter_plane(image, source, "fft", spec, cancelled=lambda: True)
