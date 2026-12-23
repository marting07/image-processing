"""Controles de coordenadas, continuidad angular y remuestreo log-polar."""

from concurrent.futures import CancelledError
from math import atan, log, sqrt, tau
import unittest

import numpy as np

from image_processing.operations.log_polar import LogPolarGrid, log_polar


class LogPolarTests(unittest.TestCase):
    def test_table_1_3(self):
        # Las 21 parejas (4, y) del cuadro. Para y=2, atan2(2,4)
        # redondea a 0.4636, aunque en el cuadro aparece 0.4626.
        grid = LogPolarGrid(9, 41)
        for y in range(21):
            u, v = grid.to_polar(8, 20 + y)
            self.assertAlmostEqual(log(.5) + (u - 1) * grid.log_step, log(sqrt(16 + y*y)), delta=1e-10)
            self.assertAlmostEqual(tau * v / 41, atan(y/4), delta=1e-10)
            x0, y0 = grid.to_cartesian(u, v)
            self.assertAlmostEqual(x0, 8, delta=1e-9)
            self.assertAlmostEqual(y0, 20 + y, delta=1e-9)

    def test_quarter_turn_shifts_rows(self):
        image = np.zeros((8, 8), dtype=np.uint8)
        image[3:5, 5:7] = 180
        rotated = np.zeros_like(image)
        rotated[5:7, 3:5] = 180
        for mode in ("nearest", "bilinear"):
            polar = log_polar(image, interpolation=mode)
            turned = log_polar(rotated, interpolation=mode)
            self.assertGreater(int(polar[0, 5]), 0)
            for y in range(8):
                np.testing.assert_array_equal(turned[(y + 2) % 8], polar[y])

    def test_seam_between_last_and_first_row(self):
        polar = np.zeros((4, 4), dtype=np.uint8)
        polar[3] = 180
        polar[0] = 60
        # En (2,1), el vector (+0.5,-0.5) da v=3.5.
        self.assertEqual(log_polar(polar, inverse=True)[1, 2], 120)
        self.assertEqual(log_polar(polar, inverse=True, interpolation="nearest")[1, 2], 60)
        grid = LogPolarGrid(4, 4)
        self.assertEqual(grid.to_cartesian(2, -.5), grid.to_cartesian(2, 3.5))

    def test_center_and_black_background(self):
        image = np.full((5, 7), 80, dtype=np.uint8)
        image[2, 3] = 13
        for mode in ("nearest", "bilinear"):
            polar = log_polar(image, interpolation=mode)
            np.testing.assert_array_equal(polar[:, 0], [13] * 5)
            self.assertEqual(polar[0, -1], 0)
            polar[1:, 0] = 255
            self.assertEqual(log_polar(polar, inverse=True, interpolation=mode)[2, 3], 13)
        constant = np.full((5, 7), 80, np.uint8)
        np.testing.assert_array_equal(log_polar(constant, inverse=True), constant)

    def test_rgb_read_only_and_rounding(self):
        image = np.array([[[0, 4, 255], [0, 8, 255]], [[1, 12, 255], [1, 16, 255]]], np.uint8)
        image = image[:, ::-1]
        image.flags.writeable = False
        polar = log_polar(image)
        np.testing.assert_array_equal(polar[0, 0], [1, 10, 255])
        np.testing.assert_array_equal(log_polar(image, interpolation="nearest")[0, 0], [1, 12, 255])
        for result in (polar, log_polar(polar, inverse=True)):
            self.assertEqual(result.shape, image.shape)
            self.assertEqual(result.dtype, np.uint8)
            self.assertFalse(np.shares_memory(result, image))

    def test_minimal_grids(self):
        for inverse in (False, True):
            pixel = np.array([[129]], np.uint8)
            result = log_polar(pixel, inverse=inverse)
            np.testing.assert_array_equal(result, pixel)
            self.assertFalse(np.shares_memory(result, pixel))
        column = np.array([[0], [30], [90]], np.uint8)
        np.testing.assert_array_equal(log_polar(column), [[30], [30], [30]])
        row = np.array([[10, 30, 90]], np.uint8)
        np.testing.assert_array_equal(log_polar(row), [[30, 60, 90]])
        np.testing.assert_array_equal(log_polar(row, inverse=True), [[90, 10, 90]])
        pair = np.array([[10, 20]], np.uint8)
        np.testing.assert_array_equal(log_polar(pair), [[15, 20]])

    def test_invalid_inputs(self):
        image = np.zeros((2, 2), np.uint8)
        with self.assertRaises(TypeError):
            log_polar(np.zeros((2, 2)))
        with self.assertRaises(ValueError):
            log_polar(image, interpolation="cubic")
        with self.assertRaises(TypeError):
            log_polar(image, inverse=1)
        with self.assertRaises(ValueError):
            LogPolarGrid(0, 2)

    def test_cancel_within_row_and_between_rows(self):
        for inverse in (False, True):
            for shape in ((1, 513), (2, 1)):
                checks = iter((False, True))
                with self.assertRaises(CancelledError):
                    log_polar(np.zeros(shape, np.uint8), inverse=inverse, cancelled=checks.__next__)
