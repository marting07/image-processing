"""Controles de 7.6 con tonos ortogonales y ruido fijo añadido tras el desenfoque."""

import math
import unittest

import numpy as np

from image_processing.operations.degradation import degrade
from image_processing.operations.fourier import transform2d
from image_processing.operations.wiener import restore_spectrum


def _rmse(original, output):
    squared = 0.0
    for index in np.ndindex(original.shape):
        squared += abs(complex(output[index]) - int(original[index])) ** 2
    return math.sqrt(squared / original.size)


class RestorationReferenceTests(unittest.TestCase):
    def test_mean_with_checkerboard_noise(self):
        # cos(πx/2) tiene periodo cuatro. La media lo multiplica por 1/3.
        tone = (1, 0, -1, 0)
        original = np.array([[190, 100, 10, 100] * 2] * 4, dtype=np.uint8)
        data = degrade(original, "mean", 3, 0.0)
        observed = np.empty(original.shape, dtype=np.complex128)
        for y, x in np.ndindex(original.shape):
            blurred = 100 + 30 * tone[x % 4]
            self.assertAlmostEqual(data.observed[y, x], blurred, delta=1e-9)
            observed[y, x] = float(data.observed[y, x]) + 4 * (-1) ** (x + y)
        error = _rmse(original, observed)
        self.assertAlmostEqual(error, math.sqrt(60**2 / 2 + 4**2), delta=1e-9)

        # En Nyquist por ambos ejes H = (-1/3)², la inversa amplifica 4 a 36.
        spectrum = transform2d(observed)
        direct = restore_spectrum(spectrum, data.transfer, 0.0)
        direct_error = _rmse(original, transform2d(direct.spectrum, inverse=True))
        self.assertAlmostEqual(direct_error, 36, delta=1e-9)

        # Para γ=1/27 las ganancias en continua, tono y tablero son 27/28, 9/4 y 9/4.
        result = restore_spectrum(spectrum, data.transfer, 1 / 27)
        restored = transform2d(result.spectrum, inverse=True)
        for y, x in np.ndindex(original.shape):
            expected = 100 * 27 / 28 + 67.5 * tone[x % 4] + 9 * (-1) ** (x + y)
            self.assertAlmostEqual(restored[y, x], expected, delta=1e-9)
        restored_error = _rmse(original, restored)
        predicted = math.sqrt((100 / 28) ** 2 + 22.5**2 / 2 + 9**2)
        self.assertAlmostEqual(restored_error, predicted, delta=1e-9)
        self.assertLess(restored_error, error)
        self.assertLess(restored_error, direct_error)

    def test_binomial_cannot_recover_horizontal_nyquist(self):
        original = np.array([[130, 70] * 4] * 4, dtype=np.uint8)
        data = degrade(original, "binomial", 3, 0.0)
        np.testing.assert_allclose(data.blurred, 100, atol=1e-9, rtol=0)
        # El ruido ocupa precisamente el modo perdido por [1, 2, 1]/4.
        observed = np.empty(original.shape, dtype=np.complex128)
        for y, x in np.ndindex(original.shape):
            observed[y, x] = float(data.observed[y, x]) + 4 * (-1) ** x
        spectrum = transform2d(observed)
        self.assertAlmostEqual(_rmse(original, observed), 26, delta=1e-9)
        for gamma in (0.0, 0.25):
            with self.subTest(gamma=gamma):
                result = restore_spectrum(spectrum, data.transfer, gamma)
                restored = transform2d(result.spectrum, inverse=True)
                self.assertEqual(result.blocked, 11 if gamma == 0 else 0)
                level = 100 / (1 + gamma)
                np.testing.assert_allclose(restored, level, atol=1e-9, rtol=0)
                predicted = math.hypot(30, 100 - level)
                self.assertAlmostEqual(_rmse(original, restored), predicted, delta=1e-9)
