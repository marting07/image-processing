"""Escalas del visor, centrado y cuantización de la solución."""

from concurrent.futures import CancelledError
import unittest

import numpy as np

from image_processing.lab.membrane import study
from image_processing.operations.fourier import transform2d


class MembraneStudyTests(unittest.TestCase):
    def test_two_levels(self):
        plane = np.array([[2, 8]], dtype=np.uint8)
        r = study(plane, transform2d(plane), 1, "fft")
        self.assertAlmostEqual(r.rms_change, 2.4)
        np.testing.assert_array_equal(r.image, [[4, 6]])
        np.testing.assert_array_equal(r.difference, [[10, 10]])
        np.testing.assert_array_equal(r.response, [[51, 255]])

    def test_odd_center_and_identity(self):
        plane = np.arange(15, dtype=np.uint8).reshape(3, 5)
        spectrum = transform2d(plane, "dft")
        identity = study(plane, spectrum, 0, "dft")
        np.testing.assert_array_equal(identity.image, plane)
        self.assertLess(identity.rms_change, 1e-12)
        r = study(plane, spectrum, 1, "dft")
        self.assertEqual(r.response[1, 2], 255)
        self.assertLess(r.response[1, 1], 255)
        self.assertEqual(r.response[0, 0], r.response[2, 4])

    def test_saturation_only_in_difference_view(self):
        plane = np.array([[255, 0], [0, 255]], dtype=np.uint8)
        spectrum = transform2d(plane)
        r = study(plane, spectrum, 1, "fft")
        np.testing.assert_array_equal(r.difference, np.full((2, 2), 255))
        self.assertAlmostEqual(r.rms_change, 255 * 4 / 9)
        with self.assertRaises(CancelledError):
            study(plane, spectrum, 1, "fft", cancelled=lambda: True)
