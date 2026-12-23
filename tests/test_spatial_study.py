"""Casos sintéticos para la inspección de derivadas espaciales."""

from concurrent.futures import CancelledError
from math import isnan, sqrt
import unittest
from unittest.mock import patch

import numpy as np

from image_processing.lab.spatial_study import study


SETTINGS = ("binomial", 1, 1.0, "central", "replicate")


class SpatialStudyTests(unittest.TestCase):
    def test_ramp_separates_numeric_planes_from_shared_display_scale(self):
        values, views, scales = study(None, "ramp", *SETTINGS)
        self.assertEqual(values["input"].shape, (65, 65))
        self.assertEqual(values["input"][0, 0], 20)
        self.assertEqual(values["input"][64, 64], 212)
        self.assertEqual(values.keys(), views.keys())
        for name, view in views.items():
            self.assertEqual(view.dtype, np.uint8)
            self.assertEqual(view.shape, (65, 65, 3) if name == "angle" else (65, 65))
        self.assertEqual(scales["dx"], 2)
        self.assertEqual(scales["dy"], 2)
        self.assertAlmostEqual(scales["magnitude"], sqrt(5))
        self.assertEqual(values["dy"][32, 32], 1)
        self.assertEqual(views["dx"][32, 32], 255)
        self.assertEqual(views["dy"][32, 32], 192)
        self.assertEqual(views["magnitude"][32, 32], 255)
        np.testing.assert_array_equal(views["angle"][32, 32], [255, 113, 0])

    def test_step_preserves_sign_and_marks_undefined_angles(self):
        values, views, scales = study(None, "step", *SETTINGS)
        np.testing.assert_array_equal(values["input"][32, 31:33], [40, 200])
        np.testing.assert_array_equal(views["dxx"][32, 30:34], [128, 255, 1, 128])
        self.assertEqual(scales["dxx"], 160)
        self.assertTrue(isnan(values["angle"][32, 30]))
        np.testing.assert_array_equal(views["angle"][32, 30], [0, 0, 0])
        np.testing.assert_array_equal(views["angle"][32, 31], [255, 0, 0])

    def test_impulse_shares_second_order_scale_and_encodes_directions(self):
        image = np.zeros((5, 5), dtype=np.uint8)
        image[2, 2] = 100
        _, views, scales = study(image, "image", *SETTINGS)
        for name in ("dxx", "dxy", "dyy", "laplacian"):
            self.assertEqual(scales[name], 400)
        self.assertEqual(views["dxx"][2, 2], 65)
        self.assertEqual(views["laplacian"][2, 2], 1)
        np.testing.assert_array_equal(views["angle"][2, 3], [0, 255, 255])
        np.testing.assert_array_equal(views["angle"][1, 2], [128, 255, 0])
        np.testing.assert_array_equal(views["angle"][3, 2], [128, 0, 255])

    def test_rgb_average_and_half_up_smoothing(self):
        image = np.array([[[255, 0, 0], [87, 87, 87]]], dtype=np.uint8)
        values, views, _ = study(image, "image", *SETTINGS)
        np.testing.assert_array_equal(values["input"], [[85, 87]])
        np.testing.assert_array_equal(values["smooth"], [[85.5, 86.5]])
        np.testing.assert_array_equal(views["smooth"], [[86, 87]])
        views["input"][0, 0] = 0
        self.assertEqual(values["input"][0, 0], 85)
        self.assertEqual(image[0, 0, 0], 255)

    def test_single_pixel_zero_scales(self):
        _, views, scales = study(np.array([[90]], dtype=np.uint8), "image", *SETTINGS)
        for name, peak in scales.items():
            self.assertEqual(peak, 0)
            self.assertEqual(views[name][0, 0], 0 if name == "magnitude" else 128)

    def test_gaussian_roundoff_is_not_stretched_to_full_scale(self):
        image = np.array([[90]], dtype=np.uint8)
        values, views, scales = study(image, "image", "gaussian", 3, 1.0, "gaussian", "replicate")
        self.assertLessEqual(values["magnitude"][0, 0], 1e-10)
        self.assertEqual(scales["magnitude"], 0)
        self.assertEqual(views["magnitude"][0, 0], 0)
        self.assertEqual(views["dx"][0, 0], 128)
        self.assertEqual(views["laplacian"][0, 0], 128)

    def test_invalid_scene_and_cancellation(self):
        with self.assertRaises(ValueError):
            study(None, "unknown", *SETTINGS)
        with self.assertRaises(CancelledError):
            study(None, "ramp", *SETTINGS, cancelled=lambda: True)
        image = np.array([[90]], dtype=np.uint8)
        values, _, _ = study(image, "image", *SETTINGS)
        with patch("image_processing.lab.spatial_study.analyze", return_value=values):
            with self.assertRaises(CancelledError):
                study(image, "image", *SETTINGS, cancelled=lambda: True)
