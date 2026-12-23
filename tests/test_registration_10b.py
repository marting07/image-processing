"""Revalidación 10B del jacobiano, las esquinas, la convergencia y la textura."""

from math import dist, hypot, sin
from random import Random
import unittest

import numpy as np

from image_processing.lab.registration import Pair, estimate
from image_processing.operations.geometry import warp
from image_processing.operations.matrix import IDENTITY, affine, project
from image_processing.operations.registration import _evaluate, _update, register
from image_processing.operations.spatial_derivatives import analyze
from tests.test_registration import texture


def corner_error(estimated, expected, width=103, height=81):
    return max(dist(project(estimated, x, y), project(expected, x, y))
               for x in (0, width - 1) for y in (0, height - 1))


def normal_equations(rows, residuals):
    h = [[sum(row[i] * row[j] for row in rows) for j in range(6)] for i in range(6)]
    g = [sum(row[i] * r for row, r in zip(rows, residuals, strict=True)) for i in range(6)]
    return h, g


class JacobianTests(unittest.TestCase):
    def test_matches_finite_differences_of_residuals(self):
        # La interpolación y la diferencia central son exactas en a + bx + cy + dxy.
        width, height = 40, 36

        def surface(u, v):
            return 20 + 2*u - 3*v + 0.25*u*v

        moving = np.empty((height, width), dtype=np.float64)
        reference = np.empty_like(moving)
        for y in range(height):
            for x in range(width):
                moving[y, x] = surface(x, y)
                reference[y, x] = 90 + 20*sin(x/3) - 15*sin(y/4)
        matrix = ((1.02, 0.03, -0.6), (-0.04, 0.97, 1.3), (0, 0, 1))
        points = [(x, y) for y in range(7, 29) for x in range(8, 32)]

        def residuals(change):
            p, q, r, s, t, w = change
            values = []
            for x, y in points:
                dx, dy = x - 19.5, y - 17.5
                u = 1.02*x + 0.03*y - 0.6 + p*dx + q*dy + r
                v = -0.04*x + 0.97*y + 1.3 + s*dx + t*dy + w
                values.append(surface(u, v) - reference[y, x])
            return values

        step = 1e-3
        columns = []
        for k in range(6):
            sides = []
            for sign in (1, -1):
                change = [0.0] * 6
                change[k] = sign * step
                sides.append(residuals(change))
            columns.append([(a - b) / (2 * step) for a, b in zip(*sides, strict=True)])
        r = residuals([0.0] * 6)
        expected_h, expected_g = normal_equations(list(zip(*columns, strict=True)), r)

        rmse, h, g = _evaluate(memoryview(reference), memoryview(moving), matrix,
                               None, linearize=True)
        self.assertAlmostEqual(rmse, (sum(v*v for v in r) / len(r)) ** 0.5, delta=1e-9)
        np.testing.assert_allclose(h, expected_h, rtol=1e-8, atol=1e-6)
        np.testing.assert_allclose(g, expected_g, rtol=1e-8, atol=1e-6)

    def test_increment_is_measured_from_the_center(self):
        matrix = ((1.02, 0.03, -0.6), (-0.04, 0.97, 1.3), (0, 0, 1))
        change = (0.01, -0.02, 0.5, 0.03, 0.04, -0.25)
        p, q, r, s, t, w = change
        updated, delta = _update(matrix, change, (36, 40))
        lengths = []
        for x, y in ((0, 0), (39, 0), (0, 35), (39, 35)):
            u, v = project(matrix, x, y)
            du = p*(x - 19.5) + q*(y - 17.5) + r
            dv = s*(x - 19.5) + t*(y - 17.5) + w
            self.assertLess(dist(project(updated, x, y), (u + du, v + dv)), 1e-12)
            lengths.append(hypot(du, dv))
        self.assertAlmostEqual(delta, max(lengths), delta=1e-12)

    def test_uses_central_derivatives_from_7d(self):
        moving = texture(36, 40)
        reference = moving[::-1].copy()
        planes = analyze(moving, "binomial", 1, 1.0, "central", "replicate")
        rows, residuals = [], []
        for y in range(7, 29):
            for x in range(8, 32):
                gx, gy = float(planes["dx"][y, x]), float(planes["dy"][y, x])
                dx, dy = x - 19.5, y - 17.5
                rows.append((gx*dx, gx*dy, gx, gy*dx, gy*dy, gy))
                residuals.append(float(moving[y, x]) - float(reference[y, x]))
        _, h, g = _evaluate(memoryview(reference), memoryview(moving), IDENTITY,
                            None, linearize=True)
        expected_h, expected_g = normal_equations(rows, residuals)
        np.testing.assert_allclose(h, expected_h, rtol=1e-12, atol=1e-6)
        np.testing.assert_allclose(g, expected_g, rtol=1e-12, atol=1e-6)


class CornerErrorTests(unittest.TestCase):
    def test_known_distances(self):
        # Con dos planos iguales se estima la identidad y el error es el de la verdad.
        plane = texture()
        for options, expected in (
            ({"tx": 3, "ty": 4}, 5.0),
            ({"sx": 1.1, "tx": 1}, 6.1),  # 0,1 · 51 + 1 en el lado derecho.
        ):
            with self.subTest(options=options):
                result = estimate(Pair(plane, plane, affine(103, 81, **options)), "gn", 5)
                self.assertEqual(result.fit.matrix, IDENTITY)
                self.assertAlmostEqual(result.corner_error, expected, delta=1e-9)


class ConvergenceTests(unittest.TestCase):
    def test_small_final_change_and_known_corners(self):
        reference = texture()
        truth = affine(103, 81, tx=2.5, ty=-1.75, angle=1.5, sx=1.01, sy=0.98, shear_x=1)
        moving = warp(reference, truth)
        self.assertAlmostEqual(corner_error(IDENTITY, truth), 4.243, delta=0.001)
        for method in ("gn", "lm"):
            with self.subTest(method=method):
                fit = register(reference, moving, method)
                self.assertEqual(fit.reason, "Cambio inferior a 0,01 píxeles")
                finest = [step for step in fit.history if step.level == 0]
                self.assertLess(finest[-1].delta, 0.01)
                self.assertTrue(all(step.delta >= 0.01 for step in finest[1:-1]))
                self.assertLess(corner_error(fit.matrix, truth), 0.02)

    def test_large_shift_stops_in_a_local_minimum(self):
        reference = texture()
        for shift, recovered in ((12, True), (16, False)):
            truth = affine(103, 81, tx=shift)
            moving = warp(reference, truth)
            for method in ("gn", "lm"):
                with self.subTest(shift=shift, method=method):
                    fit = register(reference, moving, method)
                    error = corner_error(fit.matrix, truth)
                    if recovered:
                        self.assertLess(error, 0.01)
                    else:
                        self.assertEqual(fit.reason, "Sin descenso del error")
                        self.assertGreater(error, shift)
                        self.assertGreater(fit.history[-1].rmse, 30)


class TextureTests(unittest.TestCase):
    def test_diagonal_stripes_have_one_direction(self):
        # Ambas derivadas varían, pero gx = gy en toda la imagen.
        plane = np.empty((81, 103), dtype=np.uint8)
        for y in range(81):
            for x in range(103):
                plane[y, x] = round(128 + 90*sin((x + y)/5))
        for method in ("gn", "lm"):
            with self.subTest(method=method), self.assertRaisesRegex(
                    ValueError, "Rango insuficiente"):
                register(plane, plane, method)

    def test_noise_can_hide_the_missing_direction(self):
        # Límite conocido. El ruido completa el rango sin aportar correspondencias.
        random = Random(1)
        first, second = (np.empty((81, 103), dtype=np.uint8) for _ in range(2))
        for plane in (first, second):
            for y in range(81):
                for x in range(103):
                    plane[y, x] = round(128 + 90*sin(x/5) + random.gauss(0, 1))
        for method in ("gn", "lm"):
            with self.subTest(method=method):
                fit = register(first, second, method)
                self.assertLess(fit.history[-1].rmse, 2)
                self.assertGreater(corner_error(fit.matrix, IDENTITY), 5)
