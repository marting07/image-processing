"""Controles de la separabilidad y reconstrucción de la DCT-II."""

from concurrent.futures import CancelledError
from math import sqrt
from unittest import TestCase

import numpy as np

from image_processing.operations.dct_planes import dct2d, direct2d, passes


def pattern(h, w):
    return np.array([[(17*x + 13*y + x*y) % 256 for x in range(w)]
                     for y in range(h)], dtype=np.uint8)


class DctPlanesTest(TestCase):
    def test_rectangular_passes_and_direct_sum(self):
        plane = np.array([[1 + 5*y + x for x in range(5)] for y in range(3)],
                         dtype=np.uint8)
        original = plane.copy()
        columns, cr = passes(plane)
        rows, rc = passes(plane, columns_first=False)
        self.assertAlmostEqual(columns[0, 0], 18 / sqrt(3))
        self.assertAlmostEqual(rows[0, 0], 15 / sqrt(5))
        self.assertAlmostEqual(cr[0, 0], 120 / sqrt(15))
        self.assertAlmostEqual(cr[1, 0], -5 * sqrt(10))
        expected = direct2d(plane)
        for result in (cr, rc, dct2d(plane)):
            np.testing.assert_allclose(result, expected, atol=1e-9, rtol=0)
        np.testing.assert_allclose(dct2d(expected, inverse=True), plane, atol=1e-9, rtol=0)
        np.testing.assert_array_equal(plane, original)

    def test_singletons_mixed_axes_and_fast_transform(self):
        for shape in ((1, 1), (1, 16), (7, 1), (8, 8), (3, 32), (64, 5), (16, 16)):
            with self.subTest(shape=shape):
                plane = pattern(*shape)
                expected = passes(plane)[1]
                coefficients = dct2d(plane)
                self.assertEqual(coefficients.dtype, np.float64)
                np.testing.assert_allclose(coefficients, expected, atol=1e-9, rtol=0)
                if max(shape) <= 16:
                    np.testing.assert_allclose(coefficients, direct2d(plane), atol=1e-9, rtol=0)
                np.testing.assert_allclose(dct2d(expected, inverse=True), plane, atol=1e-9, rtol=0)

    def test_fast_signed_plane_and_energy(self):
        plane = np.array([[(-1)**(x+y) * (x + 0.5*y) for x in range(32)] for y in range(16)])
        plane.flags.writeable = False
        coefficients = dct2d(plane)
        energy = sum(float(x)**2 for x in plane.flat)
        self.assertAlmostEqual(sum(float(x)**2 for x in coefficients.flat), energy, delta=1e-9)
        np.testing.assert_allclose(dct2d(coefficients, inverse=True), plane, atol=1e-9, rtol=0)

    def test_cancel_during_second_pass(self):
        calls = 0

        def cancelled():
            nonlocal calls
            calls += 1
            return calls == 7

        with self.assertRaises(CancelledError):
            dct2d(pattern(3, 5), cancelled=cancelled)

    def test_invalid_inputs(self):
        for function in (dct2d, direct2d, passes):
            for data in ([[1]], np.zeros((2, 2), dtype=np.float32)):
                with self.assertRaises(TypeError):
                    function(data)
            for data in (np.zeros((1, 2, 3)), np.zeros((0, 1)), np.zeros((513, 1)),
                         np.array([[float("nan")]]), np.array([[float("inf")]])):
                with self.assertRaises(ValueError):
                    function(data)
        with self.assertRaises(ValueError):
            direct2d(pattern(1, 17))
        with self.assertRaises(TypeError):
            dct2d(pattern(1, 1), inverse=1)
        with self.assertRaises(TypeError):
            passes(pattern(1, 1), columns_first="sí")
