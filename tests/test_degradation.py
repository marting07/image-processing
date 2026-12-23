"""Controles de la degradación conocida del apartado 7.6."""

from concurrent.futures import CancelledError
from unittest import TestCase

import numpy as np

from image_processing.operations.degradation import degrade
from image_processing.operations.fourier import transform2d
from image_processing.operations.frequency_filter import apply_response


class DegradationTests(TestCase):
    def test_circular_mean_preserves_fractions_and_signed_response(self):
        plane = np.array([[10, 0, 0, 0]], dtype=np.uint8)
        plane.flags.writeable = False
        result = degrade(plane, "mean", 3, 0)
        for values in result:
            self.assertEqual(values.dtype, np.float64)
        np.testing.assert_array_equal(result.blurred, [[10 / 3, 10 / 3, 0, 10 / 3]])
        np.testing.assert_allclose(result.transfer, [[1, 1 / 3, -1 / 3, 1 / 3]],
                                   atol=1e-12, rtol=0)
        np.testing.assert_array_equal(result.observed, result.blurred)
        result.observed[0, 0] = 0
        self.assertEqual(result.blurred[0, 0], 10 / 3)

    def test_impulse_response_and_convolution_match_manual_transforms(self):
        for method, shape in (("dft", (3, 5)), ("fft", (4, 8)), ("fft", (1, 1))):
            impulse = np.zeros(shape, dtype=np.uint8)
            impulse[0, 0] = 1
            plane = np.empty(shape, dtype=np.uint8)
            for y in range(shape[0]):
                for x in range(shape[1]):
                    plane[y, x] = (31 * y + 7 * x * x) % 256
            for kind in ("mean", "binomial"):
                for size in (3, 15):
                    with self.subTest(method=method, shape=shape, kind=kind, size=size):
                        psf = degrade(impulse, kind, size, 0).blurred
                        response = transform2d(psf.astype(np.complex128), method)
                        result = degrade(plane, kind, size, 50)
                        np.testing.assert_allclose(result.transfer, response, atol=1e-12, rtol=0)
                        product = apply_response(transform2d(plane, method), result.transfer)
                        expected = transform2d(product, method, inverse=True)
                        np.testing.assert_allclose(result.blurred, expected, atol=1e-9, rtol=0)

    def test_noise_is_reproducible_unclipped_and_added_after_blurring(self):
        plane = np.array([[255, 0], [0, 0]], dtype=np.uint8)
        result = degrade(plane, "mean", 1, 10)
        expected = [[264.154573250835, -1.943472747762], [0.829194738218, 4.572382960079]]
        np.testing.assert_allclose(result.observed, expected, atol=1e-12, rtol=0)
        other = degrade(plane, "binomial", 3, 10, seed=77)
        repeated = degrade(plane, "binomial", 3, 10, seed=76)
        self.assertNotEqual(other.observed[0, 0], repeated.observed[0, 0])
        for y in range(2):
            for x in range(2):
                noise = float(result.observed[y, x]) - int(plane[y, x])
                self.assertAlmostEqual(float(repeated.observed[y, x]), 255 / 4 + noise)

    def test_invalid_parameters(self):
        plane = np.zeros((1, 1), dtype=np.uint8)
        for sigma in (-1, 50.01, float("nan"), float("inf")):
            with self.assertRaises(ValueError):
                degrade(plane, "mean", 1, sigma)
        for sigma, seed in ((True, 76), ("1", 76), (0, False), (1, 1.5)):
            with self.assertRaises(TypeError):
                degrade(plane, "mean", 1, sigma, seed)
        for kind, size in (("ideal", 3), ("mean", 0), ("binomial", 4), ("mean", 17)):
            with self.assertRaises(ValueError):
                degrade(plane, kind, size, 0)
        with self.assertRaises(TypeError):
            degrade(plane.astype(np.float64), "mean", 1, 0)
        for shape in ((2, 2, 3), (0, 2)):
            with self.assertRaises(ValueError):
                degrade(np.empty(shape, dtype=np.uint8), "mean", 1, 0)

    def test_cancel_before_filtering_and_during_noise(self):
        plane = np.zeros((3, 4), dtype=np.uint8)
        with self.assertRaises(CancelledError):
            degrade(plane, "mean", 3, 10, cancelled=lambda: True)

        checks = 0

        def count_checks():
            nonlocal checks
            checks += 1
            return False

        degrade(plane, "mean", 3, 0, cancelled=count_checks)
        limit = checks + 2
        checks = 0

        def cancel_noise():
            count_checks()
            return checks >= limit

        with self.assertRaises(CancelledError):
            degrade(plane, "mean", 3, 10, cancelled=cancel_noise)
