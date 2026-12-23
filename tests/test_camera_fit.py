"""Estimación 3D–2D con cámaras conocidas, degeneraciones y ejemplo de 9.4.5."""

import math
import unittest

from image_processing.operations.camera import (
    camera_center, compose, decompose, intrinsics, project,
)
from image_processing.operations.camera_fit import camera_rmse, estimate_camera
from image_processing.operations.matrix import IDENTITY
from tests.test_camera import SENSOR

K = intrinsics(7, SENSOR, (320, 240))
CAMERA = compose(K, IDENTITY, (10, -20, -2000))
CUBE = [(x, y, z) for x in (0, 100) for y in (0, 100) for z in (0, 100)]
RESERVED = [(50, 50, 50), (25, 80, 10), (90, 15, 70), (-40, 130, 60)]

# Correspondencias de la página 187 de los apuntes de Calderón.
SCENE = [(0, 0, 0), (100, 0, 0), (100, 100, 0), (0, 100, 0),
         (0, 0, 100), (100, 0, 100), (100, 100, 100), (0, 100, 100)]
IMAGE = [
    (1577.9715837523775, 688.6057400776651), (1667.8746657863205, 758.2462570249891),
    (1562.6523714350803, 725.2525691697816), (1483.8812040033367, 660.6388854847863),
    (1658.2870049496003, 684.1821822330893), (1762.4087684498734, 758.8465253032915),
    (1645.2811209801278, 723.3689600937458), (1554.5611061379307, 654.4720145727945),
]


def observe(camera, points, noise=0):
    result = []
    for i, point in enumerate(points):
        u, v = project(camera, point).pixel
        result.append((u + (-1)**i * noise, v + (i % 3 - 1) * noise))
    return result


class CameraFitTests(unittest.TestCase):
    def assert_close(self, actual, expected, delta):
        for a, b in zip(actual, expected, strict=True):
            if isinstance(b, (tuple, list)):
                self.assert_close(a, b, delta)
            else:
                self.assertAlmostEqual(a, b, delta=delta)

    def test_recovers_known_camera_from_six_points(self):
        fit = estimate_camera(CUBE[:6], observe(CAMERA, CUBE[:6]))
        self.assertEqual(len(fit.singular_values), 12)
        self.assertLess(fit.rmse, 1e-8)
        self.assertEqual(fit.behind, 0)
        # CAMERA ya cumple ‖m₃‖ = 1 y det M > 0.
        for actual, expected in zip(fit.camera, CAMERA, strict=True):
            self.assert_close(actual, expected, 1e-6)
        self.assertLess(camera_rmse(fit.camera, RESERVED, observe(CAMERA, RESERVED)), 1e-8)

    def test_noisy_overdetermined_fit_on_reserved_points(self):
        pixels = observe(CAMERA, CUBE, noise=0.1)
        fit = estimate_camera(CUBE, pixels)
        self.assertGreater(fit.rmse, 0.01)
        self.assertLess(fit.rmse, 0.2)
        self.assertLess(camera_rmse(fit.camera, RESERVED, observe(CAMERA, RESERVED)), 0.5)

    def test_translation_and_units_do_not_change_prediction(self):
        def moved(points):
            return [(1e6 + x / 10, -1e6 + y / 10, 5e5 + z / 10) for x, y, z in points]

        fit = estimate_camera(moved(CUBE), observe(CAMERA, CUBE))
        self.assertLess(camera_rmse(fit.camera, moved(RESERVED),
                                    observe(CAMERA, RESERVED)), 1e-4)

    def test_coplanar_scene_is_rejected_even_with_noise(self):
        plane = [(x, y, 2 * x - y) for x, y in
                 ((0, 0), (90, 0), (0, 70), (80, 60), (30, 40), (55, 15), (10, 95))]
        for noise in (0, 0.2):
            with self.subTest(noise=noise), self.assertRaisesRegex(ValueError, "coplanares"):
                estimate_camera(plane, observe(CAMERA, plane, noise))

    def test_other_degeneracies(self):
        # Cuatro puntos en un plano y dos en una recta por el centro de cámara.
        center = (10, -20, -2000)
        ray = [tuple(c + t * (p - c) for c, p in zip(center, (50, 40, 100)))
               for t in (1, 1.5)]
        points = CUBE[:1] + [(100, 0, 0), (0, 100, 0), (70, 60, 0)] + ray
        with self.assertRaisesRegex(ValueError, "degenerada"):
            estimate_camera(points, observe(CAMERA, points))
        with self.assertRaisesRegex(ValueError, "repetidos"):
            estimate_camera(CUBE[:5] + CUBE[:1], observe(CAMERA, CUBE[:6]))
        with self.assertRaises(ValueError):
            estimate_camera(CUBE[:6], [(1, 1)] * 6)

    def test_invalid_input(self):
        pixels = observe(CAMERA, CUBE)
        for world, image in ((CUBE[:5], pixels[:5]), (CUBE, pixels[:7]),
                             ([(1, 2)] * 8, pixels), (CUBE, [(math.nan, 0)] * 8),
                             (None, pixels)):
            with self.subTest(world=world), self.assertRaises(ValueError):
                estimate_camera(world, image)
        with self.assertRaises(ValueError):
            camera_rmse(CAMERA, [], [])
        with self.assertRaises(ValueError):
            camera_rmse(CAMERA, [(10, -20, -2000)], [(0, 0)])

    def test_calderon_example(self):
        fit = estimate_camera(SCENE, IMAGE)
        self.assertLess(fit.rmse, 1e-6)
        # En la escena de los apuntes los ocho puntos quedan tras el plano principal.
        self.assertEqual(fit.behind, 8)
        result = decompose(fit.camera)
        # Centro impreso en la página 188, con sus cifras.
        self.assert_close(result.center, (1000.0007, 2000.002, 1500.0003), 1e-4)
        self.assert_close(camera_center(fit.camera)[:3], result.center, 1e-9)
        self.assert_close(
            result.k,
            ((468.1648, 91.2251, 300.0001), (0, 427.201, 199.9999), (0, 0, 1)), 2e-3)
        self.assert_close(
            result.rotation,
            ((0.4138, 0.9091, 0.0471), (-0.5733, 0.2201, 0.7892),
             (0.7071, -0.3535, 0.6124)), 1e-4)
        # La P impresa en la página 188 es la misma salvo escala.
        scale = fit.camera[2][3] / -5.8082e-4
        printed = ((2.2356e-4, 2.1476e-4, 1.7562e-4, -0.9165),
                   (-6.5463e-5, 1.4746e-5, 2.9062e-4, -0.3999),
                   (4.4712e-7, -2.2356e-7, 3.8721e-7, -5.8082e-4))
        for actual, expected in zip(fit.camera, printed, strict=True):
            self.assert_close([a / scale for a in actual], expected, 1e-4)

    def test_calderon_reserved_corners(self):
        fit = estimate_camera(SCENE[:6], IMAGE[:6])
        self.assertLess(camera_rmse(fit.camera, SCENE[6:], IMAGE[6:]), 1e-5)


if __name__ == "__main__":
    unittest.main()
