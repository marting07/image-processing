"""Geometría de Calderón, apartados 1.3.1–1.3.3."""

from concurrent.futures import CancelledError
import unittest

import numpy as np

from image_processing.operations.forward import forward_map
from image_processing.operations.geometry import sampled_values, sampling_points, warp
from image_processing.operations.matrix import IDENTITY, affine, multiply, project


class ForwardTests(unittest.TestCase):
    def test_rotation_followed_by_translation(self):
        rotation = affine(5, 3, angle=90)
        shift = affine(5, 3, tx=1, ty=-1)
        h = affine(5, 3, angle=90, tx=1, ty=-1)
        self.assertEqual(h, multiply(shift, rotation))
        self.assertEqual(project(h, 2, 1), (3, 0))
        self.assertEqual(project(h, 3, 1), (3, 1))
        self.assertEqual(project(multiply(rotation, shift), 2, 1), (3, 2))
        image = np.zeros((3, 5), dtype=np.uint8)
        image[1, 2:4] = [11, 22]
        result = forward_map(image, h)
        np.testing.assert_array_equal(result.image[:, 3], [11, 22, 0])
        np.testing.assert_array_equal(result.image, warp(image, h))

    def test_fractional_samples_and_last_row(self):
        image = np.array([[0, 10], [20, 30]], dtype=np.uint8)
        for v, nearest, bilinear in ((0.5, 20, 12.5), (1, 20, 22.5)):
            h = affine(2, 2, tx=-0.25, ty=-v)
            for mode, expected in (("nearest", nearest), ("bilinear", bilinear)):
                points = sampling_points(0.25, v, 2, 2, mode)
                self.assertEqual(sampled_values(image, points), (expected,))
                self.assertEqual(warp(image, h, mode)[0, 0], int(expected + 0.5))

    def test_calderon_scale_about_origin(self):
        image = np.array([
            [1, 2, 3, 4, 5, 6],
            [7, 8, 9, 10, 11, 12],
            [13, 14, 15, 16, 17, 18],
            [19, 20, 21, 22, 23, 24],
        ], dtype=np.uint8)
        h = affine(6, 4, sx=1.5, sy=1.5, centered=False)
        truncated = forward_map(image, h, rounding="floor")
        self.assertEqual((truncated.holes, truncated.collisions, truncated.outside), (12, 0, 12))
        np.testing.assert_array_equal(truncated.image, [
            [1, 2, 0, 3, 4, 0],
            [7, 8, 0, 9, 10, 0],
            [0, 0, 0, 0, 0, 0],
            [13, 14, 0, 15, 16, 0],
        ])
        direct = forward_map(image, h, rounding="nearest")
        self.assertEqual((direct.holes, direct.collisions, direct.outside), (12, 0, 12))
        # En el cuadro 1.1 se usa piso. Aquí 1.5 y 4.5 se asignan a 2 y 5.
        np.testing.assert_array_equal(direct.image, [
            [1, 0, 2, 3, 0, 4],
            [0, 0, 0, 0, 0, 0],
            [7, 0, 8, 9, 0, 10],
            [13, 0, 14, 15, 0, 16],
        ])
        np.testing.assert_array_equal(warp(image, h, "nearest"), [
            [1, 2, 2, 3, 4, 4],
            [7, 8, 8, 9, 10, 10],
            [7, 8, 8, 9, 10, 10],
            [13, 14, 14, 15, 16, 16],
        ])
        interpolated = warp(image, h, "bilinear")
        for r in range(4):
            for c in range(6):
                # La rampa de la p. 21 conserva c horizontal y r vertical.
                points = sampling_points(2 * c / 3, 2 * r / 3, 6, 4, "bilinear")
                expected = 1 + 4 * r + 2 * c / 3
                self.assertAlmostEqual(sampled_values(image, points)[0], expected, delta=1e-9)
                self.assertEqual(interpolated[r, c], int(expected + 0.5))

    def test_rgb_collisions_count_destinations_and_preserve_black(self):
        image = np.array([
            [[11, 12, 13], [21, 22, 23], [31, 32, 33]],
            [[41, 42, 43], [0, 0, 0], [61, 62, 63]],
        ], dtype=np.uint8)
        image.flags.writeable = False
        result = forward_map(image, affine(3, 2, sx=0.25, sy=0.25, centered=False))
        self.assertEqual((result.holes, result.collisions, result.outside), (4, 2, 0))
        np.testing.assert_array_equal(result.counts, [[4, 2, 0], [0, 0, 0]])
        self.assertEqual(result.image.dtype, np.uint8)
        self.assertFalse(np.shares_memory(result.image, image))
        np.testing.assert_array_equal(result.image, [
            [[0, 0, 0], [61, 62, 63], [0, 0, 0]],
            [[0, 0, 0], [0, 0, 0], [0, 0, 0]],
        ])

    def test_domain_before_rounding_and_horizon(self):
        image = np.array([[1, 2, 3]], dtype=np.uint8)
        shift = forward_map(image, affine(3, 1, tx=-0.1))
        np.testing.assert_array_equal(shift.image, [[0, 2, 3]])
        self.assertEqual(shift.outside, 1)
        h = ((1, 0, 0), (0, 1, 0), (-0.5, 0, 1))
        result = forward_map(image, h)
        np.testing.assert_array_equal(result.image, [[1, 0, 2]])
        self.assertEqual(result.outside, 1)

    def test_singular_and_cancellation(self):
        image = np.zeros((1, 513), dtype=np.uint8)
        with self.assertRaises(ValueError):
            forward_map(image, ((1, 0, 0), (2, 0, 0), (0, 0, 1)))
        with self.assertRaises(ValueError):
            forward_map(image, IDENTITY, rounding="ceil")
        checks = iter((False, True))
        with self.assertRaises(CancelledError):
            forward_map(image, IDENTITY, cancelled=lambda: next(checks))
