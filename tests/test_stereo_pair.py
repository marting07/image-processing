"""Pares rectificados con geometría y visibilidad conocidas."""

from concurrent.futures import CancelledError
import unittest

import numpy as np

from image_processing.operations.stereo_pair import simulate


class StereoPairTests(unittest.TestCase):
    def test_flat_shifts_left_and_marks_lost_columns_on_left_grid(self):
        left = np.array([[7, 6, 5, 4], [3, 2, 1, 0]], dtype=np.uint8)
        pair = simulate(left, "flat", 2)
        self.assertEqual(pair.right.dtype, np.uint8)
        self.assertEqual(pair.truth.dtype, np.int16)
        np.testing.assert_array_equal(pair.right, [[5, 4, 0, 0], [1, 0, 0, 0]])
        np.testing.assert_array_equal(pair.truth, [[-1, -1, 2, 2]] * 2)

    def test_zero_is_valid_even_on_black_pixels(self):
        left = np.array([[0]], dtype=np.uint8)
        for scene in ("flat", "layers", "ramp"):
            pair = simulate(left, scene, 0)
            np.testing.assert_array_equal(pair.truth, [[0]])
            pair.right[0, 0] = 1
            self.assertEqual(left[0, 0], 0)

    def test_black_foreground_occludes_bright_background(self):
        left = np.array([[1, 99, 98, 0, 0, 6, 7, 8, 9, 10, 11]] * 5, dtype=np.uint8)
        pair = simulate(left, "layers", 3)
        # En la fila central xL=3..7 ocupa xR=0..4 y tapa xL=1,2.
        np.testing.assert_array_equal(pair.truth[2], [-1] * 3 + [3] * 5 + [1] * 3)
        np.testing.assert_array_equal(pair.right[2], [0, 0, 6, 7, 8, 0, 0, 9, 10, 11, 0])
        for y in (0, 4):
            np.testing.assert_array_equal(pair.truth[y], [-1] + [1] * 10)
            np.testing.assert_array_equal(pair.right[y, :-1], left[y, 1:])

    def test_ramp_rounds_halves_up_and_preserves_rows(self):
        left = np.array([[i] * 6 for i in range(1, 6)], dtype=np.uint8)
        pair = simulate(left, "ramp", 3)
        for y, d in enumerate((1, 2, 2, 3, 3)):
            np.testing.assert_array_equal(pair.truth[y], [-1] * d + [d] * (6 - d))
            np.testing.assert_array_equal(pair.right[y], [y + 1] * (6 - d) + [0] * d)
        single = simulate(left[:1], "ramp", 3)
        np.testing.assert_array_equal(single.truth, pair.truth[:1])

    def test_maximum_shift_on_read_only_view(self):
        left = np.array([list(range(65))], dtype=np.uint8)[:, ::-1]
        left.flags.writeable = False
        pair = simulate(left, "flat", 64)
        np.testing.assert_array_equal(pair.truth, [[-1] * 64 + [64]])

    def test_invalid_parameters(self):
        left = np.zeros((1, 66), dtype=np.uint8)
        for scene, shift in ((None, 0), ("flat", True), ("layers", 1.0)):
            with self.assertRaises(TypeError):
                simulate(left, scene, shift)
        for scene, shift in (("other", 0), ("flat", -1), ("layers", 65)):
            with self.assertRaises(ValueError):
                simulate(left, scene, shift)
        with self.assertRaises(ValueError):
            simulate(left[:, :2], "flat", 2)
        with self.assertRaises(ValueError):
            simulate(np.zeros((1, 66, 3), dtype=np.uint8))
        with self.assertRaises(ValueError):
            simulate(left[:0])
        with self.assertRaises(TypeError):
            simulate(left.astype(np.float64))

    def test_cancel_during_projection(self):
        left = np.full((4, 16), 5, dtype=np.uint8)
        checks = iter((False, False, True))
        with self.assertRaises(CancelledError):
            simulate(left, cancelled=lambda: next(checks))
        np.testing.assert_array_equal(left, 5)
