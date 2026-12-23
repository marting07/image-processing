import unittest
from concurrent.futures import CancelledError

import numpy as np

from image_processing.operations.fourier import transform2d
from image_processing.operations.membrane import Energy, solve, solve_spectrum


class MembraneTests(unittest.TestCase):
    def test_periodic_spatial_system(self):
        # Construir g = f + Lf a partir de una solución entera. En dos
        # filas, los dos vecinos verticales coinciden y cuentan dos veces.
        f = [[40, 42, 45], [41, 44, 40]]
        plane = np.array([[31, 37, 63], [41, 55, 25]], dtype=np.uint8)
        result = solve(plane, 1, "dft")
        for array in (result.values, result.gain, result.residual):
            self.assertEqual(array.shape, plane.shape)
            self.assertEqual(array.dtype, np.float64)
        np.testing.assert_allclose(result.values, f, atol=1e-12, rtol=0)
        np.testing.assert_allclose(result.gain, [[1, 1/4, 1/4], [1/5, 1/8, 1/8]],
                                   atol=1e-12, rtol=0)
        self.assertEqual(result.initial, Energy(0, 6824, 6824))
        np.testing.assert_allclose(result.final, [776, 124, 900], atol=1e-9, rtol=0)
        self.assertLess(result.max_residual, 1e-9)

    def test_two_samples_in_either_axis(self):
        # La media es 5 y la componente alternante se multiplica por 1/5.
        row = np.array([[2, 8]], dtype=np.uint8)
        for plane, expected in ((row, [[4.4, 5.6]]), (row.T, [[4.4], [5.6]])):
            result = solve(plane, 1)
            np.testing.assert_allclose(result.values, expected, atol=1e-12, rtol=0)
            self.assertEqual(result.initial.roughness, 72)
            self.assertAlmostEqual(result.final.roughness, 2.88, delta=1e-12)
            self.assertLess(result.max_residual, 1e-12)

    def test_constants_and_single_pixel(self):
        for shape, method in (((1, 1), "fft"), ((2, 4), "fft"), ((3, 5), "dft")):
            plane = np.full(shape, 157, dtype=np.uint8)
            result = solve(plane, 1000, method)
            np.testing.assert_allclose(result.values, plane, atol=1e-12, rtol=0)
            self.assertEqual(result.initial.total, 0)
            self.assertLess(result.final.total, 1e-9)
            self.assertLess(result.max_residual, 1e-9)

    def test_weight_sweep_and_cached_spectrum(self):
        plane = np.array([[255, 0, 17, 4], [210, 61, 2, 13]], dtype=np.uint8)
        spectrum = transform2d(plane)
        saved = spectrum.copy()
        plane.flags.writeable = spectrum.flags.writeable = False
        previous = None
        for weight in (0, 1, 1000):
            result = solve_spectrum(plane, spectrum, weight)
            for other in (solve(plane, weight), solve(plane, weight, "dft")):
                np.testing.assert_allclose(other.values, result.values, atol=1e-12, rtol=0)
                self.assertLess(other.max_residual, 1e-9)
                self.assertLess(other.max_imaginary, 1e-12)
            self.assertEqual(result.gain[0, 0], 1)
            self.assertAlmostEqual(result.gain[1, 2], 1 / (1 + 8 * weight), delta=1e-15)
            self.assertAlmostEqual(sum(float(x) for row in result.values for x in row),
                                   562, delta=1e-9)
            self.assertLessEqual(result.final.total, result.initial.total + 1e-9)
            if previous is None:
                np.testing.assert_allclose(result.values, plane, atol=1e-12, rtol=0)
            else:
                self.assertLess(result.final.roughness, previous.roughness)
                self.assertGreater(result.final.fidelity, previous.fidelity)
            previous = result.final
        np.testing.assert_array_equal(spectrum, saved)

    def test_spatial_residual_detects_a_different_spectrum(self):
        # Alterar la DFT deliberadamente para que el residuo tenga ambos signos.
        plane = np.array([[2, 8]], dtype=np.uint8)
        result = solve_spectrum(plane, np.array([[10 + 2j, -5 + 5j]]), 1)
        np.testing.assert_allclose(result.residual, [[0.5, -0.5]], atol=1e-12, rtol=0)
        self.assertAlmostEqual(result.max_residual, 0.5, delta=1e-12)
        self.assertAlmostEqual(result.max_imaginary, 1.5, delta=1e-12)

    def test_invalid_inputs(self):
        plane = np.array([[1, 2]], dtype=np.uint8)
        for weight in (True, "1", 1j):
            with self.assertRaises(TypeError):
                solve(plane, weight)
        for weight in (-1, float("nan"), float("inf"), 1e308, 10**400):
            with self.assertRaises(ValueError):
                solve(plane, weight)
        with self.assertRaises(TypeError):
            solve(np.array([[1.0]]), 1)
        with self.assertRaises(ValueError):
            solve(np.empty((1, 1, 3), dtype=np.uint8), 1)
        with self.assertRaises(ValueError):
            solve(np.empty((0, 2), dtype=np.uint8), 1)
        with self.assertRaises(ValueError):
            solve(np.empty((1, 3), dtype=np.uint8), 1, "fft")
        with self.assertRaises(TypeError):
            solve_spectrum(plane, plane, 1)
        with self.assertRaises(ValueError):
            solve_spectrum(plane, transform2d(plane.T), 1)
        with self.assertRaises(ValueError):
            solve_spectrum(plane, np.array([[1j, float("nan")]]), 1)

    def test_cancellation(self):
        plane = np.array([[0, 10]], dtype=np.uint8)
        with self.assertRaises(CancelledError):
            solve(plane, 1, cancelled=lambda: True)
        with self.assertRaises(CancelledError):
            solve_spectrum(plane, transform2d(plane), 1, cancelled=lambda: True)
