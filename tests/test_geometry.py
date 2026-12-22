"""Casos de control del remuestreo inverso."""

from concurrent.futures import CancelledError
import unittest

import numpy as np

from image_processing.operations.geometry import sampled_values, sampling_points, warp
from image_processing.operations.matrix import IDENTITY, affine


class GeometryTests(unittest.TestCase):
    def test_identity_preserves_last_centers_and_read_only_views(self):
        rgb = np.empty((3, 5, 3), dtype=np.uint8)
        for i in range(rgb.size):
            rgb.flat[i] = (i * 17 + 1) % 256
        for image in (rgb[::-1, ::2, ::-1], rgb[:, :, 0], rgb[:1], rgb[:, :1, 1], rgb[:1, :1, 2]):
            image.flags.writeable = False
            before = image.copy()
            for mode in ("nearest", "bilinear"):
                result = warp(image, IDENTITY, mode)
                self.assertFalse(np.shares_memory(image, result))
                self.assertEqual(result.dtype, np.uint8)
                np.testing.assert_array_equal(result, before)

    def test_bilinear_rounds_once(self):
        image = np.array([[0, 10], [20, 30]], dtype=np.uint8)
        points = sampling_points(0.25, 0.5, 2, 2, "bilinear")
        self.assertEqual(points, ((0, 0, .375), (1, 0, .125), (0, 1, .375), (1, 1, .125)))
        self.assertAlmostEqual(sampled_values(image, points)[0], 12.5, delta=1e-9)
        h = affine(2, 2, tx=-0.25, ty=-0.5)
        np.testing.assert_array_equal(warp(image, h), [[13, 0], [0, 0]])
        rgb = np.array([[[0, 255, 1], [0, 255, 1]], [[0, 255, 0], [2, 255, 0]]], np.uint8)
        # Redondear la segunda fila roja antes de interpolar en vertical daría 1.
        np.testing.assert_array_equal(warp(rgb, h)[0, 0], [0, 255, 1])

    def test_closed_domain_before_nearest_and_ties(self):
        row = np.array([[10, 20, 30]], dtype=np.uint8)
        h = affine(3, 1, tx=0.5)
        np.testing.assert_array_equal(warp(row, h, "nearest"), [[0, 20, 30]])
        np.testing.assert_array_equal(warp(row, h), [[0, 15, 25]])
        self.assertEqual(sampling_points(.5, .5, 2, 2, "nearest"), ((1, 1, 1.0),))
        for mode in ("nearest", "bilinear"):
            for u, v in ((-0.01, 0), (2.01, 0), (1, -0.01), (1, 0.01)):
                self.assertEqual(sampling_points(u, v, 3, 1, mode), ())
            points = sampling_points(2 + 1e-12, -1e-12, 3, 1, mode)
            self.assertEqual(sampled_values(row, points), (30.0,))

    def test_clockwise_and_translation(self):
        image = np.array([[1, 2], [3, 4]], dtype=np.uint8)
        np.testing.assert_array_equal(warp(image, affine(2, 2, angle=90)), [[3, 1], [4, 2]])
        np.testing.assert_array_equal(warp(image, affine(2, 2, tx=1, ty=-1)), [[0, 3], [0, 0]])

    def test_perspective_and_horizon(self):
        # u = x / (1 - x/2). x=1 toma la última columna, x=2 cae en el horizonte.
        h = ((1, 0, 0), (0, 1, 0), (0.5, 0, 1))
        image = np.array([[5, 6, 7], [8, 9, 10]], dtype=np.uint8)
        for mode in ("nearest", "bilinear"):
            np.testing.assert_array_equal(warp(image, h, mode), [[5, 7, 0], [8, 0, 0]])

    def test_stride_samples_full_destination(self):
        image = np.empty((5, 7, 3), dtype=np.uint8)
        for i in range(image.size):
            image.flat[i] = i
        h = affine(7, 5, tx=0.25, angle=28)
        for mode in ("nearest", "bilinear"):
            result = warp(image, h, mode)
            for step in (2, 3, 9):
                preview = warp(image, h, mode, stride=step)
                np.testing.assert_array_equal(preview, result[::step, ::step])

    def test_invalid_inputs_and_cancellation_in_a_wide_row(self):
        image = np.zeros((1, 1025), dtype=np.uint8)
        with self.assertRaises(ValueError):
            warp(image, ((1, 0, 0), (2, 0, 0), (0, 0, 1)))
        with self.assertRaises(ValueError):
            warp(image, IDENTITY, "cubic")
        with self.assertRaises(ValueError):
            warp(image, IDENTITY, stride=0)
        with self.assertRaises(TypeError):
            warp(image, IDENTITY, stride=True)
        checks = iter((False, True))
        with self.assertRaises(CancelledError):
            warp(image, IDENTITY, cancelled=lambda: next(checks))
