import unittest
from concurrent.futures import CancelledError
from math import sqrt

import numpy as np

from image_processing.operations.alignment import alignment
from image_processing.operations.geometry import warp
from image_processing.operations.matrix import IDENTITY, affine


class AlignmentTests(unittest.TestCase):
    def test_identity_preserves_black_and_borders(self):
        for data in ([[0]], [[0, 10], [30, 255], [90, 0]]):
            plane = np.array(data, dtype=np.uint8)[:, ::-1]
            plane.flags.writeable = False
            result = alignment(plane, plane, IDENTITY, truth=IDENTITY)
            np.testing.assert_array_equal(result.aligned, plane)
            np.testing.assert_array_equal(result.valid, True)
            self.assertEqual(result.count, plane.size)
            self.assertEqual((result.initial, result.final), (0, 0))

    def test_translation_uses_same_pixels_for_both_errors(self):
        plane = np.array([[255, 0, 10, 80]], dtype=np.uint8)
        shift = affine(4, 1, tx=1)
        moving = warp(plane, shift)
        result = alignment(plane, moving, shift, truth=shift)
        np.testing.assert_array_equal(result.aligned, [[255, 0, 10, 0]])
        np.testing.assert_array_equal(result.valid, [[False, True, True, False]])
        np.testing.assert_array_equal(result.before, [[0, 255, 10, 0]])
        np.testing.assert_array_equal(result.after, 0)
        self.assertEqual(result.count, 2)
        self.assertAlmostEqual(result.initial, sqrt((255**2 + 10**2) / 2))
        self.assertEqual(result.final, 0)

    def test_subpixel_errors_precede_quantization(self):
        plane = np.array([[13, 0], [0, 0]], dtype=np.uint8)
        moving = np.array([[0, 10], [20, 30]], dtype=np.uint8)
        result = alignment(plane, moving, affine(2, 2, tx=0.25, ty=0.5))
        self.assertEqual(result.count, 1)
        np.testing.assert_array_equal(result.aligned, [[13, 0], [0, 0]])
        np.testing.assert_array_equal(result.after, [[1, 0], [0, 0]])
        self.assertEqual(result.final, 0.5)

    def test_padding_in_any_contributing_neighbor_excludes_sample(self):
        plane = np.array([[20, 40, 60], [80, 100, 120], [140, 160, 180]], dtype=np.uint8)
        truth = affine(3, 3, tx=-1, ty=-1)
        moving = warp(plane, truth)
        estimate = affine(3, 3, tx=0.5, ty=0.5)
        result = alignment(plane, moving, estimate, truth=truth)
        self.assertEqual(result.count, 1)
        self.assertTrue(result.valid[0, 0])
        plain = alignment(plane, moving, estimate)
        self.assertEqual(plain.count, 4)
        np.testing.assert_array_equal(result.aligned, plain.aligned)
        # Los vecinos con peso cero no invalidan la última muestra real.
        self.assertEqual(alignment(plane, moving, IDENTITY, truth=truth).count, 4)

    def test_invalid_inputs_and_empty_overlap(self):
        plane = np.zeros((2, 3), dtype=np.uint8)
        for other in (plane[:, :1], np.zeros((2, 3, 3), dtype=np.uint8)):
            with self.assertRaises(ValueError):
                alignment(plane, other, IDENTITY)
        with self.assertRaises(TypeError):
            alignment(plane.astype(float), plane, IDENTITY)
        for invalid in (((1, 0, 0), (0, 0, 0), (0, 0, 1)),
                        ((1, 0, 0), (0, 1, 0), (1, 0, 1)), affine(3, 2, tx=3)):
            with self.assertRaises(ValueError):
                alignment(plane, plane, invalid)
            with self.assertRaises(ValueError):
                alignment(plane, plane, IDENTITY, truth=invalid)

    def test_cancel_during_either_pass(self):
        plane = np.zeros((1, 513), dtype=np.uint8)
        for truth in (None, IDENTITY):
            checks = iter((False, True))
            with self.assertRaises(CancelledError):
                alignment(plane, plane, IDENTITY, truth=truth, cancelled=checks.__next__)
