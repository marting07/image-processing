"""Casos calculados a mano para la cámara pinhole, el sensor y la matriz P."""

import math
import unittest

from image_processing.operations.camera import (
    Sensor, camera_center, camera_matrix, compose, decompose, intrinsics, pinhole,
    pixel_index, principal_axis, principal_point, project, rq,
)
from image_processing.operations.depth import distance
from image_processing.operations.homography import reprojection_rmse
from image_processing.operations.matrix import IDENTITY, affine, multiply

SENSOR = Sensor(640, 480, 6.4, 4.8)
K = intrinsics(7, SENSOR, (320, 240))
FRONT = compose(K, IDENTITY, (0, 0, 0))
# La cámara está en X = 1000 mm y mira hacia −X. Las filas son sus ejes.
TURN = ((0, 0, 1), (0, 1, 0), (-1, 0, 0))
SIDE = compose(K, TURN, (1000, 0, 0))


# Matriz de la página 185 de los apuntes de Calderón, con seis cifras.
NOTES = (
    (353.553, 339.645, 277.744, -1.44946e6),
    (-103.528, 23.3212, 459.607, -632525),
    (0.707107, -0.353553, 0.612372, -918.559),
)


class PinholeTests(unittest.TestCase):
    def assert_point(self, actual, expected, delta=1e-9):
        self.assertIsNotNone(actual)
        for a, b in zip(actual, expected, strict=True):
            self.assertAlmostEqual(a, b, delta=delta)

    def test_similar_triangles(self):
        self.assert_point(pinhole(7, (500, -250, 3500)), (1, -0.5))
        # Doblar la distancia reduce la imagen a la mitad.
        self.assert_point(pinhole(7, (500, -250, 7000)), (0.5, -0.25))
        # Todo el rayo comparte imagen, incluida su prolongación detrás.
        self.assert_point(pinhole(7, (-500, 250, -3500)), (1, -0.5))

    def test_null_depth_has_no_finite_image(self):
        for point in ((1, 2, 0), (0, 0, 0), (1, 2, -0.0)):
            self.assertIsNone(pinhole(7, point))

    def test_invalid_input(self):
        for focal in (0, -7, math.nan, math.inf):
            with self.subTest(focal=focal), self.assertRaises(ValueError):
                pinhole(focal, (1, 2, 3))
        for point in ((1, 2), (1, 2, 3, 4), (1, 2, math.nan), (1, 2, True), (1e300, 0, 1e-300)):
            with self.subTest(point=point), self.assertRaises(ValueError):
                pinhole(7, point)

    def test_disparity_recovers_depth(self):
        # f = 700 px y B = 60 mm. A 3,5 m corresponden 12 px y a 10,5 m, 4 px.
        right = compose(K, IDENTITY, (60, 0, 0))
        for z, disparity in ((3500, 12), (10500, 4)):
            for x, y in ((0, 0), (500, -250), (-320, 90)):
                a, b = project(FRONT, (x, y, z)), project(right, (x, y, z))
                self.assertAlmostEqual(a.pixel[1], b.pixel[1], delta=1e-9)
                d = a.pixel[0] - b.pixel[0]
                self.assertAlmostEqual(d, disparity, delta=1e-9)
                self.assertAlmostEqual(distance(round(d), K[0][0], 60), z / 1000, delta=1e-9)


class SensorTests(unittest.TestCase):
    def test_physical_size_to_pixels(self):
        for actual, expected in zip(SENSOR.pitch, (0.01, 0.01), strict=True):
            self.assertAlmostEqual(actual, expected, delta=1e-15)
        self.assertAlmostEqual(K[0][0], 700, delta=1e-9)
        # El modelo físico y el matricial coinciden.
        x, y = pinhole(7, (500, -250, 3500))
        pixel = project(FRONT, (500, -250, 3500)).pixel
        self.assertAlmostEqual(pixel[0], x / 0.01 + 320, delta=1e-9)
        self.assertAlmostEqual(pixel[1], y / 0.01 + 240, delta=1e-9)

    def test_rectangular_pixels_skew_and_default_center(self):
        k = intrinsics(8, Sensor(4, 2, 8, 8), skew=0.5)
        self.assertEqual(k, ((4, 0.5, 1.5), (0, 2, 0.5), (0, 0, 1)))
        self.assertEqual(
            project(compose(k, IDENTITY, (0, 0, 0)), (1, 2, 2)).pixel, (4, 2.5))

    def test_discretization_and_limits(self):
        cases = {(-0.5, -0.5): (0, 0), (0.49, 0.5): (0, 1), (639.49, 479.49): (639, 479),
                 (639.5, 0): None, (0, 479.5): None, (-0.51, 0): None}
        for pixel, expected in cases.items():
            with self.subTest(pixel=pixel):
                self.assertEqual(pixel_index(SENSOR, pixel), expected)

    def test_quantization_error_is_half_a_pixel(self):
        # A Z = 3500 mm un píxel abarca 5 mm del plano de la escena.
        worst = 0
        for x in range(-50, 51):
            pixel = project(FRONT, (x / 10, 0, 3500)).pixel
            column, _ = pixel_index(SENSOR, pixel)
            worst = max(worst, abs((column - 320) * 3500 / 700 - x / 10))
        self.assertAlmostEqual(worst, 2.5, delta=1e-9)

    def test_invalid_sensor(self):
        for args in ((0, 1, 1, 1), (1, 1, 0, 1), (1, 1, 1, math.inf)):
            with self.subTest(args=args), self.assertRaises(ValueError):
                Sensor(*args)
        with self.assertRaises(TypeError):
            Sensor(1.0, 1, 1, 1)
        with self.assertRaises(ValueError):
            intrinsics(0, SENSOR)


class ProjectiveCameraTests(unittest.TestCase):
    def test_world_pose(self):
        result = project(SIDE, (-2500, -250, 500))
        for a, b in zip(result.pixel, (420, 190), strict=True):
            self.assertAlmostEqual(a, b, delta=1e-9)
        self.assertAlmostEqual(result.depth, 3500, delta=1e-9)

    def test_scale_invariance(self):
        point = (-2500, -250, 500)
        expected = project(SIDE, point)
        for k in (-1, 3, -0.2, 1e-200, -1e200):
            scaled = tuple(tuple(k * a for a in row) for row in SIDE)
            for t in (1, -4, 0.125):
                with self.subTest(k=k, t=t):
                    actual = project(scaled, (*(t * v for v in point), t))
                    for a, b in zip(actual.pixel, expected.pixel, strict=True):
                        self.assertAlmostEqual(a, b, delta=1e-9)
                    self.assertAlmostEqual(actual.depth, expected.depth, delta=1e-8)

    def test_depth_sign_separates_front_from_back(self):
        front, back = project(FRONT, (500, -250, 3500)), project(FRONT, (-500, 250, -3500))
        for a, b in zip(front.pixel, back.pixel, strict=True):
            self.assertAlmostEqual(a, b, delta=1e-9)
        self.assertAlmostEqual(front.depth, 3500, delta=1e-9)
        self.assertAlmostEqual(back.depth, -3500, delta=1e-9)

    def test_vanishing_point(self):
        limit = project(FRONT, (1, 0, 1, 0))
        self.assertIsNone(limit.depth)
        self.assertAlmostEqual(limit.pixel[0], 1020, delta=1e-9)
        # Sobre (0, 0, 1000) + t(1, 0, 1) la distancia al límite es 7·10⁵/(1000 + t).
        for t, gap in ((0, 700), (1000, 350), (699000, 1)):
            x, _ = project(FRONT, (t, 0, 1000 + t)).pixel
            self.assertAlmostEqual(1020 - x, gap, delta=1e-9)

    def test_image_at_infinity(self):
        # Dirección paralela al sensor, punto del plano principal y centro.
        direction = project(SIDE, (0, 0, 1, 0))
        self.assertIsNone(direction.pixel)
        self.assertTrue(any(direction.homogeneous))
        principal = project(SIDE, (1000, 30, -20))
        self.assertIsNone(principal.pixel)
        self.assertEqual(principal.depth, 0)
        center = project(SIDE, (1000, 0, 0))
        self.assertEqual(center.homogeneous, (0, 0, 0))
        self.assertIsNone(center.pixel)

    def test_world_plane_is_a_homography(self):
        # En el plano Z = 0 desaparece la tercera columna de P.
        camera = compose(K, IDENTITY, (100, 50, -2000))
        h = tuple((a, b, d) for a, b, _, d in camera)
        points = [(0, 0), (300, -40), (-120, 210), (75, 75)]
        pixels = [project(camera, (x, y, 0)).pixel for x, y in points]
        self.assertLess(reprojection_rmse(h, points, pixels), 1e-9)

    def test_columns_are_axis_vanishing_points_and_origin(self):
        directions = ((1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 1, 0), (0, 0, 0, 1))
        for direction, column in zip(directions, zip(*NOTES), strict=True):
            pixel = project(NOTES, direction).pixel
            for a, b in zip(pixel, column[:2], strict=True):
                self.assertAlmostEqual(a, b / column[2], delta=1e-9)

    def test_first_rows_are_planes_through_the_image_axes(self):
        # p₁ · X = 0 reúne los puntos con x = 0 y p₂ · X = 0, los de y = 0.
        for i, point in enumerate(((-320, 100, 700), (100, -240, 700))):
            self.assertAlmostEqual(
                sum(a * b for a, b in zip(FRONT[i], (*point, 1))), 0, delta=1e-9)
            self.assertAlmostEqual(project(FRONT, point).pixel[i], 0, delta=1e-9)

    def test_principal_point_and_forward_axis(self):
        for k in (1, -3, 1e-200, -1e200):
            with self.subTest(k=k):
                camera = tuple(tuple(k * a for a in row) for row in SIDE)
                for a, b in zip(principal_point(camera), (320, 240), strict=True):
                    self.assertAlmostEqual(a, b, delta=1e-9)
                for a, b in zip(principal_axis(camera), (-1, 0, 0), strict=True):
                    self.assertAlmostEqual(a, b, delta=1e-12)
        axis = principal_axis(SIDE)
        # Avanzar 5 mm por el eje desde C da profundidad 5 y cae en el centro.
        ahead = project(SIDE, tuple(c + 5 * a for c, a in zip((1000, 0, 0), axis)))
        self.assertAlmostEqual(ahead.depth, 5, delta=1e-9)
        self.assertAlmostEqual(ahead.pixel[0], 320, delta=1e-9)

    def test_principal_point_of_calderon_matrix(self):
        # La K impresa en la página 186 contiene (300,0001, 199,9999).
        for a, b in zip(principal_point(NOTES), (300, 200), strict=True):
            self.assertAlmostEqual(a, b, delta=1e-3)
        for a, b in zip(principal_axis(NOTES), NOTES[2][:3], strict=True):
            self.assertAlmostEqual(a, b, delta=1e-5)

    def test_affine_camera_has_no_metric_depth(self):
        camera = ((2, 0, 0, 5), (0, 2, 0, 7), (0, 0, 0, 1))
        result = project(camera, (3, 4, 99))
        self.assertEqual(result.pixel, (11, 15))
        self.assertIsNone(result.depth)
        self.assertIsNone(principal_point(camera))
        self.assertIsNone(principal_axis(camera))

    def test_invalid_cameras_and_points(self):
        zero = ((0,) * 4,) * 3
        for rows in (zero, IDENTITY, FRONT[:2], ((1, 2, 3, math.nan),) * 3, None, (1, 2, 3)):
            with self.subTest(rows=rows), self.assertRaises(ValueError):
                camera_matrix(rows)
        for point in ((0, 0, 0, 0), (1, 2), (1, 2, 3, 4, 5), (1, 2, math.inf)):
            with self.subTest(point=point), self.assertRaises(ValueError):
                project(FRONT, point)
        mirror = ((-1, 0, 0), (0, 1, 0), (0, 0, 1))
        for rotation in (mirror, ((2, 0, 0), (0, 1, 0), (0, 0, 1))):
            with self.subTest(rotation=rotation), self.assertRaises(ValueError):
                compose(K, rotation, (0, 0, 0))


class CalibrationTests(unittest.TestCase):
    def assert_close(self, actual, expected, delta=1e-9):
        for a, b in zip(actual, expected, strict=True):
            if isinstance(b, (tuple, list)):
                self.assert_close(a, b, delta)
            else:
                self.assertAlmostEqual(a, b, delta=delta)

    def assert_factors(self, m, k, r, delta):
        self.assertEqual((k[1][0], k[2][0], k[2][1]), (0, 0, 0))
        self.assertTrue(all(k[i][i] > 0 for i in range(3)))
        self.assert_close(multiply(r, tuple(zip(*r))), IDENTITY, 1e-12)
        self.assert_close(multiply(k, r), m, delta)
        determinant = sum(
            r[0][i] * (r[1][(i + 1) % 3] * r[2][(i + 2) % 3]
                       - r[1][(i + 2) % 3] * r[2][(i + 1) % 3])
            for i in range(3))
        self.assertAlmostEqual(determinant, 1, delta=1e-12)

    def test_center_projects_to_null_vector(self):
        for camera, expected in ((FRONT, (0, 0, 0, 1)), (SIDE, (1000, 0, 0, 1))):
            center = camera_center(camera)
            self.assert_close(center, expected)
            self.assert_close(project(camera, center).homogeneous, (0, 0, 0))

    def test_center_at_infinity_and_rank(self):
        affine_camera = ((2, 0, 0, 5), (0, 2, 0, 7), (0, 0, 0, 1))
        x, y, z, t = camera_center(affine_camera)
        self.assert_close((x, y, abs(z), t), (0, 0, 1, 0))
        repeated = ((1, 0, 0, 0), (1, 0, 0, 0), (0, 0, 1, 0))
        with self.assertRaises(ValueError):
            camera_center(repeated)
        with self.assertRaises(ValueError):
            decompose(affine_camera)

    def test_rq_properties(self):
        for m in (IDENTITY, ((2, 1, 3), (0, 4, 5), (0, 0, 6)),
                  ((0, 0, 1), (0, 1, 0), (-1, 0, 0)),
                  ((1, 2, 3), (0, 1, 4), (5, 6, 0))):
            with self.subTest(m=m):
                k, r = rq(m)
                self.assert_factors(m, k, r, 1e-12)
        # Una triangular con diagonal positiva ya está factorizada.
        self.assert_close(rq(((2, 1, 3), (0, 4, 5), (0, 0, 6)))[1], IDENTITY, 1e-15)

    def test_rq_rejects_singular_and_reflection(self):
        singular = ((1, 2, 3), (2, 4, 6), (0, 0, 1))
        mirror = ((-1, 0, 0), (0, 1, 0), (0, 0, 1))
        for m in (singular, mirror, ((0,) * 3,) * 3):
            with self.subTest(m=m), self.assertRaises(ValueError):
                rq(m)

    def test_recovers_known_camera(self):
        k = intrinsics(7, SENSOR, (300, 200), skew=2)
        rotation = affine(1, 1, angle=30, centered=False)
        camera = compose(k, multiply(rotation, TURN), (10, -20, 30))
        for scale in (1, -5, 1e-200, -1e200):
            with self.subTest(scale=scale):
                result = decompose(tuple(tuple(scale * a for a in row) for row in camera))
                self.assert_close(result.k, k)
                self.assert_close(result.rotation, multiply(rotation, TURN))
                self.assert_close(result.center, (10, -20, 30))

    def test_calderon_example(self):
        # Valores impresos en las páginas 186 y 188, con cuatro a seis cifras.
        self.assert_close(camera_center(NOTES), (1000, 2000, 1500, 1), 0.02)
        result = decompose(NOTES)
        self.assert_close(result.center, (1000, 2000, 1500), 0.02)
        self.assert_close(
            result.k,
            ((468.1648, 91.2251, 300.0001), (0, 427.201, 199.9999), (0, 0, 1)), 2e-3)
        self.assert_close(
            result.rotation,
            ((0.4138, 0.9091, 0.0471), (-0.5733, 0.2201, 0.7892),
             (0.7071, -0.3535, 0.6124)), 1e-4)
        m = tuple(row[:3] for row in NOTES)
        k, r = rq(m)
        self.assert_factors(m, k, r, 1e-10)
