import unittest
from concurrent.futures import CancelledError

import numpy as np

from image_processing.operations.fourier import transform2d
from image_processing.operations.wiener import laplacian_response, restore_spectrum


class WienerTests(unittest.TestCase):
    def test_complex_adjoint_and_constant_penalty(self):
        y = np.array([[3 + 1j]])
        h = np.array([[0.5 + 0.5j]])
        operator = np.array([[1 + 1j]])
        for result in (restore_spectrum(y, h, 0.25, penalty=operator),
                       restore_spectrum(y, h, 0.5)):
            self.assertEqual(result.gain.dtype, np.complex128)
            self.assertEqual(result.spectrum.dtype, np.complex128)
            self.assertEqual(result.blocked, 0)
            np.testing.assert_array_equal(result.gain, [[0.5 - 0.5j]])
            np.testing.assert_array_equal(result.spectrum, [[2 - 1j]])
            result.gain[0, 0] = result.spectrum[0, 0] = 0
        self.assertEqual(y[0, 0], 3 + 1j)
        self.assertEqual(h[0, 0], 0.5 + 0.5j)
        self.assertEqual(operator[0, 0], 1 + 1j)

    def test_undo_circular_shift(self):
        y = transform2d(np.array([[4, 1, 2, 3]], dtype=np.uint8))
        h = transform2d(np.array([[0, 1, 0, 0]], dtype=np.uint8))
        result = restore_spectrum(y, h, 0)
        x = transform2d(result.spectrum, inverse=True)
        np.testing.assert_allclose(x, [[1, 2, 3, 4]], atol=1e-12, rtol=0)

    def test_noisy_pair(self):
        original = (12, 8)
        noise = (0.5, -0.5)
        observed = np.empty((1, 2), dtype=np.complex128)
        for i in range(2):
            observed[0, i] = 5/8 * original[i] + 3/8 * original[i - 1] + noise[i]
        np.testing.assert_array_equal(observed, [[11, 9]])
        y = transform2d(observed)
        h = transform2d(np.array([[5/8, 3/8]], dtype=np.complex128))
        operator = laplacian_response(y.shape)
        for beta, expected, error in ((0, [[14, 6]], 2), (1/256, [[12, 8]], 0)):
            result = restore_spectrum(y, h, beta, penalty=operator)
            x = transform2d(result.spectrum, inverse=True)
            np.testing.assert_allclose(x, expected, atol=1e-12, rtol=0)
            mse = sum(abs(complex(x[0, i]) - original[i])**2 for i in range(2)) / 2
            self.assertAlmostEqual(mse**0.5, error, delta=1e-12)

    def test_denominator_threshold_and_regularized_zero(self):
        y = np.array([[1j, 2j, 3j, 4j]])
        h = np.array([[0., 1e-7, 1e-6, -2e-6]])
        result = restore_spectrum(y, h, 0)
        self.assertEqual(result.blocked, 3)
        np.testing.assert_allclose(result.gain, [[0, 0, 0, -5e5]], atol=1e-9, rtol=0)
        np.testing.assert_allclose(result.spectrum, [[0, 0, 0, -2e6j]], atol=1e-9, rtol=0)
        # H = 0 y γ > 0 dan ganancia nula con denominador válido.
        regularized = restore_spectrum(y, h, 1)
        self.assertEqual(regularized.blocked, 0)
        self.assertEqual(regularized.gain[0, 0], 0)
        self.assertEqual(restore_spectrum(y, h, 1, penalty=laplacian_response(y.shape)).blocked, 1)

    def test_laplacian_matches_spatial_stencil(self):
        kernel = np.array([[4, -1, 0, -1], [-1, 0, 0, 0], [-1, 0, 0, 0]], dtype=np.complex128)
        response = laplacian_response(kernel.shape)
        self.assertEqual(response.dtype, np.float64)
        np.testing.assert_allclose(response, transform2d(kernel, "dft"), atol=1e-12, rtol=0)
        np.testing.assert_array_equal(laplacian_response((1, 1)), [[0]])
        np.testing.assert_array_equal(laplacian_response((2, 2)), [[0, 4], [4, 8]])

    def test_invalid_parameters_and_planes(self):
        y = np.array([[1j]])
        h = np.array([[1.]])
        for strength in (True, "1", 1j):
            with self.assertRaises(TypeError):
                restore_spectrum(y, h, strength)
        for strength in (-1, float("inf"), float("nan"), 10**400):
            with self.assertRaises(ValueError):
                restore_spectrum(y, h, strength)
        for args in ((h, h), (y, [[1]]), (y, np.array([[1]])), (y, None)):
            with self.assertRaises(TypeError):
                restore_spectrum(*args, 0)
        with self.assertRaises(TypeError):
            restore_spectrum(y, h, 0, penalty=np.array([[1]], dtype=np.float32))
        for shape in ((1,), (0, 1), (1, 1, 1)):
            with self.assertRaises(ValueError):
                laplacian_response(shape)
            plane = np.empty(shape, dtype=np.complex128)
            with self.assertRaises(ValueError):
                restore_spectrum(plane, plane, 0)
        for shape in ([1, 2], (1, True), (1, 1.5)):
            with self.assertRaises(TypeError):
                laplacian_response(shape)
        other = np.array([[1., 1.]])
        with self.assertRaises(ValueError):
            restore_spectrum(y, other, 0)
        with self.assertRaises(ValueError):
            restore_spectrum(y, h, 0, penalty=other)

    def test_nonfinite_inputs_and_overflow(self):
        for y, h, operator in ((complex(0, float("nan")), 0., 0.),
                               (1j, float("inf"), 1.), (1j, 1., float("nan")),
                               (1j, 1e200, 1.), (1e308j, 0.1, 0.)):
            with self.assertRaises(ValueError):
                restore_spectrum(np.array([[y]]), np.array([[h]]), 1,
                                 penalty=np.array([[operator]]))

    def test_cancel_during_single_row(self):
        y = np.empty((1, 2048), dtype=np.complex128)
        for u in range(y.shape[1]):
            y[0, u] = 1
        for function, args in ((laplacian_response, (y.shape,)), (restore_spectrum, (y, y, 0))):
            checks = iter((False, False, True))
            with self.assertRaises(CancelledError):
                function(*args, cancelled=lambda: next(checks))
