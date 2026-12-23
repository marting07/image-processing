"""Controles de las respuestas espaciales de 4.6 antes de cuantizar."""

from concurrent.futures import CancelledError
import math
import unittest

import numpy as np

from image_processing.operations.neighborhood import border_index
from image_processing.operations.spatial_derivatives import analyze
from image_processing.operations.spatial_kernels import gaussian_derivative, smooth_kernel


def direct(plane, kx, ky, border):
    """Suma 2D sin intermediarios, incluso en las esquinas."""
    height, width = plane.shape
    result = np.empty(plane.shape, dtype=np.float64)
    for y in range(height):
        for x in range(width):
            total = 0.0
            for j, b in enumerate(ky, -(len(ky) // 2)):
                row = border_index(y - j, height, border)
                for i, a in enumerate(kx, -(len(kx) // 2)):
                    col = border_index(x - i, width, border)
                    if row is not None and col is not None:
                        total += a * b * float(plane[row, col])
            result[y, x] = total
    return result


class SpatialDerivativesTest(unittest.TestCase):
    def test_separable_matches_direct(self):
        plane = np.array([[8, 7, 1, 10], [0, 5, 250, 22]], dtype=np.uint8)
        for border in ("zero", "replicate", "reflect"):
            for kind in ("box", "binomial", "gaussian"):
                with self.subTest(border=border, kind=kind):
                    method = "gaussian" if kind == "gaussian" else "central"
                    fields = analyze(plane, kind, 3, 1.2, method, border)
                    g = smooth_kernel(kind, 3, 1.2)
                    pairs = {"smooth": (g, g)}
                    if method == "gaussian":
                        d = gaussian_derivative(1, 3, 1.2)
                        dd = gaussian_derivative(2, 3, 1.2)
                        pairs.update(dx=(d, g), dy=(g, d), dxx=(dd, g),
                                     dxy=(d, d), dyy=(g, dd))
                    for name, (kx, ky) in pairs.items():
                        np.testing.assert_allclose(
                            fields[name], direct(plane, kx, ky, border),
                            atol=1e-9, rtol=0, err_msg=name,
                        )

    def test_ramp_and_orientation(self):
        for a, b in ((3, 4), (-3, 4), (-3, -4), (3, -4), (0, 4)):
            plane = np.array([[100 + a*x + b*y for x in range(9)]
                              for y in range(9)], dtype=np.uint8)
            for method in ("central", "smoothed", "gaussian"):
                fields = analyze(plane, "gaussian", 3, 1, method, "zero")
                expected = dict(smooth=100 + 4*(a+b), dx=a, dy=b, dxx=0,
                                dxy=0, dyy=0, laplacian=0, magnitude=math.hypot(a, b),
                                angle=math.degrees(math.atan2(b, a)))
                self.assertEqual(fields.keys(), expected.keys())
                for name, value in expected.items():
                    self.assertAlmostEqual(fields[name][4, 4], value, delta=1e-9)

    def test_polynomial_hessian(self):
        coords = range(-4, 5)
        plane = np.array([[100 + x*x + 2*x*y + 3*y*y for x in coords]
                          for y in coords], dtype=np.uint8)
        for method in ("central", "smoothed", "gaussian"):
            fields = analyze(plane, "gaussian", 3, 1, method, "zero")
            for name, value in dict(dxx=2, dxy=2, dyy=6, laplacian=8).items():
                self.assertAlmostEqual(fields[name][4, 4], value, delta=1e-9)
            self.assertTrue(math.isnan(fields["angle"][4, 4]))

    def test_step_before_quantization(self):
        plane = np.array([[0, 0, 0, 101, 101, 101]], dtype=np.uint8)
        raw = analyze(plane, "box", 1, 1, "central", "replicate")
        filtered = analyze(plane, "box", 1, 1, "smoothed", "replicate")
        np.testing.assert_array_equal(raw["dx"][0], [0, 0, 50.5, 50.5, 0, 0])
        np.testing.assert_array_equal(raw["laplacian"][0], [0, 0, 101, -101, 0, 0])
        self.assertAlmostEqual(filtered["dx"][0, 2], 101 / 3, delta=1e-9)
        self.assertAlmostEqual(filtered["dxx"][0, 2], 0, delta=1e-9)

    def test_impulse_noise_and_log(self):
        plane = np.full((11, 11), 100, dtype=np.uint8)
        plane[5, 5] = 180
        raw = analyze(plane, "gaussian", 3, 1, "central", "reflect")
        self.assertEqual(raw["laplacian"][5, 5], -320)
        self.assertEqual(raw["dx"][5, 4], 40)
        for method, slope, center, ring in (
            ("smoothed", 5.5076073137, -20.0500802151, 3.0633982325),
            ("gaussian", 7.7584867973, -26.1785738747, 3.5719703308),
        ):
            fields = analyze(plane, "gaussian", 3, 1, method, "reflect")
            self.assertAlmostEqual(fields["dx"][5, 4], slope, delta=1e-9)
            self.assertAlmostEqual(fields["laplacian"][5, 5], center, delta=1e-9)
            self.assertAlmostEqual(fields["laplacian"][5, 7], ring, delta=1e-9)

    def test_borders_and_singleton(self):
        column = np.array([[10], [30], [50]], dtype=np.uint8)
        for border, slope in (("zero", 15), ("replicate", 10), ("reflect", 0)):
            fields = analyze(column, "box", 1, 1, "central", border)
            self.assertEqual(fields["dy"][0, 0], slope)
            fields = analyze(column[:1], "gaussian", 8, 3, "gaussian", border)
            self.assertTrue(math.isnan(fields["angle"][0, 0]))
            if border != "zero":
                self.assertAlmostEqual(fields["smooth"][0, 0], 10, delta=1e-9)
                self.assertAlmostEqual(fields["laplacian"][0, 0], 0, delta=1e-9)

    def test_readonly_view_and_cancellation(self):
        plane = np.full((1, 512), 200, dtype=np.uint8)[:, ::-1]
        plane.flags.writeable = False
        fields = analyze(plane, "binomial", 1, 1, "smoothed", "reflect")
        for field in fields.values():
            self.assertEqual(field.dtype, np.float64)
            self.assertEqual(field.shape, plane.shape)
        checks = iter((False, True))
        with self.assertRaises(CancelledError):
            analyze(plane, "box", 1, 1, "central", "zero", cancelled=lambda: next(checks))

    def test_invalid_inputs(self):
        for shape in ((0, 1), (1, 0), (513, 1), (1, 513), (1, 1, 3)):
            with self.assertRaises(ValueError):
                analyze(np.zeros(shape, dtype=np.uint8), "box", 1, 1, "central", "zero")
        with self.assertRaises(TypeError):
            analyze(np.zeros((1, 1)), "box", 1, 1, "central", "zero")
        plane = np.zeros((1, 1), dtype=np.uint8)
        for method, border in (("gaussian", "zero"), ("other", "zero"), ("central", "wrap")):
            with self.assertRaises(ValueError):
                analyze(plane, "box", 1, 1, method, border)
