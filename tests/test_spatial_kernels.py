"""Controles de los núcleos de Calderón 4.6 antes de cuantizar."""

from math import exp, pi, sqrt
import unittest

from image_processing.operations.sequence_filter import convolve
from image_processing.operations.spatial_kernels import (
    difference_kernel,
    gaussian_derivative,
    gaussian_samples,
    hermite,
    repeated_difference,
    smooth_kernel,
)


class SpatialKernelTests(unittest.TestCase):
    def test_smoothers(self):
        self.assertEqual(smooth_kernel("box", 2), (0.2,) * 5)
        self.assertEqual(smooth_kernel("binomial", 2), (1/16, 4/16, 6/16, 4/16, 1/16))
        for kind in ("box", "binomial", "gaussian"):
            for radius in range(1, 9):
                h = smooth_kernel(kind, radius)
                self.assertEqual(len(h), 2 * radius + 1)
                self.assertEqual(h, h[::-1])
                self.assertTrue(all(w > 0 for w in h))
                self.assertAlmostEqual(sum(h), 1, delta=1e-12)
                if kind == "gaussian":
                    self.assertEqual(h, gaussian_derivative(0, radius, 1))
                    self.assertAlmostEqual(h[radius + 1] / h[radius], exp(-0.5))

    def test_repetition_is_backward_difference(self):
        self.assertEqual(repeated_difference(0), (1.0,))
        self.assertEqual(repeated_difference(4), (1, -4, 6, -4, 1))
        for order in range(1, 7):
            previous = repeated_difference(order - 1)
            self.assertEqual(repeated_difference(order), convolve(previous, (1, -1)))

    def test_centered_differences_and_step(self):
        self.assertEqual(difference_kernel(1), (0.5, 0, -0.5))
        self.assertEqual(difference_kernel(2), (1, -2, 1))
        for order in (1, 2):
            for a, b in zip(gaussian_derivative(order, 1, 1), difference_kernel(order)):
                self.assertAlmostEqual(a, b, delta=1e-12)
        step = (0, 0, 0, 10, 10, 10)
        self.assertEqual(convolve(step, difference_kernel(1))[2:6], (0, 5, 5, 0))
        self.assertEqual(convolve(step, difference_kernel(2))[2:6], (0, 10, -10, 0))

    def test_hermite_and_analytic_scale(self):
        # He_n(2) a partir de los polinomios desarrollados, k=3 y σ=1.5.
        for order, value in enumerate((1, 2, 3, 2, -5, -18, -11)):
            self.assertEqual(hermite(order, 2), value)
            raw = gaussian_samples(order, 3, 1.5)
            expected = (-1) ** order * value * exp(-2) / (sqrt(2*pi) * 1.5 ** (order + 1))
            self.assertAlmostEqual(raw[-1], expected, delta=1e-12)
            self.assertEqual(raw, tuple((-1) ** order * w for w in raw[::-1]))
            if order > 2:
                self.assertEqual(gaussian_derivative(order, 3, 1.5), raw)
        self.assertAlmostEqual(sum(gaussian_samples(2, 1, 1)), -1 / sqrt(2*pi))

    def test_moments_on_interior_polynomials(self):
        for radius in range(1, 9):
            for sigma in (0.6, 1, 1.5, 2, 3):
                for order in (1, 2):
                    with self.subTest(radius=radius, sigma=sigma, order=order):
                        h = gaussian_derivative(order, radius, sigma)
                        self.assertEqual(h, tuple((-1) ** order * w for w in h[::-1]))
                        # Evaluación en x = 3, con todo el soporte dentro de la señal.
                        expected = (0, 1, 6) if order == 1 else (0, 0, 2)
                        for degree, target in enumerate(expected):
                            x = tuple((3 + k) ** degree for k in range(-radius, radius + 1))
                            result = convolve(x, h)[2 * radius]
                            self.assertAlmostEqual(result, target, delta=1e-9)

    def test_invalid_parameters(self):
        for radius in (0, 9):
            with self.assertRaises(ValueError):
                smooth_kernel("box", radius)
        for sigma in (0.59, 3.01, float("nan"), float("inf")):
            with self.assertRaises(ValueError):
                gaussian_derivative(2, 2, sigma)
        with self.assertRaises(ValueError):
            smooth_kernel("unknown", 1)
        for order in (-1, 7):
            with self.assertRaises(ValueError):
                gaussian_samples(order, 1, 1)
        with self.assertRaises(ValueError):
            difference_kernel(0)
        with self.assertRaises(ValueError):
            hermite(2, float("inf"))
        for invalid in (True, 1.0, "2"):
            with self.assertRaises(TypeError):
                repeated_difference(invalid)
            with self.assertRaises(TypeError):
                smooth_kernel("box", invalid)
        with self.assertRaises(TypeError):
            gaussian_derivative(1, 1, True)
