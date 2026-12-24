"""Controles de la práctica 14A con esquinas conocidas."""

from concurrent.futures import CancelledError
from math import dist
from unittest import TestCase

import numpy as np

from image_processing.lab.corners import (
    CORNER, EDGE, FLAT, NEGATIVE, classify, compare, detect, figures, prepare, turned_corners,
)
from image_processing.operations.structure_tensor import Point


def known(noise, derivative=1.0, window=1.5):
    return prepare(None, "gray", "figures", noise, derivative, window)


def found(field, method="minimum", fraction=0.2, contrast=6):
    d = detect(field, method, 0.05, fraction, 5, contrast)
    return len(d.match.found), len(d.match.extra), len(d.match.missing)


class CornersTests(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.clean, cls.noisy = known(0), known(20)

    def test_every_corner_and_no_point_on_the_disc(self):
        for method in ("minimum", "harris"):
            self.assertEqual(found(self.clean, method), (14, 0, 0))
        result = detect(self.clean, "minimum", 0.05, 0.2, 5, 6)
        self.assertAlmostEqual(result.match.mean, 2.045, places=3)
        self.assertEqual(sum(result.counts), 256 * 256)

    def test_threshold_and_derivative_scale_with_noise(self):
        self.assertEqual(found(self.noisy), (14, 7, 0))
        self.assertEqual(found(self.noisy, fraction=0.6), (11, 0, 3))
        self.assertEqual(found(known(20, 1.5)), (14, 0, 0))

    def test_larger_window_moves_the_maximum_away(self):
        distances = [detect(field, "minimum", 0.05, 0.2, 5, 6).match.mean
                     for field in (known(0, 0.6, 0.6), self.clean, known(0, 1.5, 2.5))]
        np.testing.assert_allclose(distances, (0.725, 2.045, 3.327), atol=1e-3)

    def test_views_follow_the_classes_and_the_sign(self):
        d = detect(self.clean, "harris", 0.05, 0.2, 5, 6)
        self.assertEqual(tuple(d.class_view[20, 20]), FLAT)
        self.assertEqual(tuple(d.class_view[40, 72]), EDGE)
        self.assertEqual(tuple(d.class_view[41, 41]), CORNER)
        self.assertLess(d.response[40, 72], 0)
        # El tono rosa de un borde conserva la proporción de NEGATIVE.
        red, green, _ = map(int, d.response_view[40, 72])
        self.assertAlmostEqual(red / green, NEGATIVE[0] / NEGATIVE[1], delta=0.1)
        self.assertEqual(tuple(d.response_view[20, 20]), (0, 0, 0))

    def test_scene_geometry(self):
        plane, expected = figures(0)
        self.assertEqual(len(expected), 14)
        self.assertEqual((plane[39, 39], plane[40, 40], plane[87, 103], plane[88, 104]),
                         (80, 160, 160, 80))
        corners = turned_corners()
        for i in range(4):
            self.assertAlmostEqual(dist(corners[i], corners[(i + 1) % 4]), 64)

    def test_matching_uses_each_corner_once(self):
        points = (Point(0, 0, 3.0), Point(2, 0, 2.0), Point(20, 0, 1.0))
        match = compare(points, ((1.5, 0), (5, 0), (40, 0)))
        self.assertEqual(match.found, ((1, 0, 0.5),))
        self.assertEqual((match.extra, match.missing, match.mean), ((0, 2), (1, 2), 0.5))
        self.assertIsNone(compare((), ((1, 1),)).mean)

    def test_classes(self):
        self.assertEqual([classify(*v, 6) for v in ((35.9, 35.9), (36, 7.1), (36, 7.2))], [0, 1, 2])

    def test_image_channel_and_low_contrast(self):
        image = np.zeros((48, 48, 3), dtype=np.uint8)
        image[24:, 24:, 1] = 12
        before = image.copy()
        field = prepare(image, "g", "image", 0, 1.0, 1.5)
        self.assertIsNone(field.expected)
        self.assertEqual(detect(field, "minimum", 0.05, 0.2, 5, 6).points, ())
        point, = detect(field, "minimum", 0.05, 0.2, 5, 1).points
        self.assertLess(dist((point.x, point.y), (23.5, 23.5)), 3)
        blank = prepare(image, "r", "image", 0, 1.0, 1.5)
        self.assertFalse(blank.major_view.any())
        self.assertFalse(detect(blank, "harris", 0.05, 0.2, 5, 1).response_view.any())
        np.testing.assert_array_equal(image, before)

    def test_invalid_values_and_cancellation(self):
        with self.assertRaises(ValueError):
            prepare(None, "gray", "other", 0, 1.0, 1.5)
        with self.assertRaises(ValueError):
            detect(self.clean, "minimum", 0.05, 0.2, 5, 0)
        with self.assertRaises(CancelledError):
            prepare(None, "gray", "figures", 0, 1.0, 1.5, cancelled=lambda: True)
        with self.assertRaises(CancelledError):
            detect(self.clean, "harris", 0.05, 0.2, 5, 6, cancelled=lambda: True)
