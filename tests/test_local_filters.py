"""Controles de métricas, redondeo, canal, umbral y cancelación de 9D."""

import unittest
from concurrent.futures import CancelledError

import numpy as np

from image_processing.adapters.waves import waves
from image_processing.lab.local_filters import binary_study, median_study


class LocalFiltersTests(unittest.TestCase):
    def test_waves_fixed_seed(self):
        image = waves(64, 64)
        before = image.copy()
        r = median_study(image, "gray", 3, .01, 79)
        self.assertEqual((r.salt, r.pepper), (25, 24))
        self.assertAlmostEqual(r.noisy_rmse, 14.319663, places=5)
        self.assertAlmostEqual(r.mean_rmse, 5.636089, places=5)
        self.assertAlmostEqual(r.median_rmse, 2.499756, places=5)
        np.testing.assert_array_equal(image, before)
        other = median_study(image, "gray", 5, .01, 79)
        np.testing.assert_array_equal(other.noisy, r.noisy)

    def test_rmse_before_quantization(self):
        image = np.array([[0, 1]], dtype=np.uint8)
        r = median_study(image, "gray", 3, 0, 79)
        self.assertEqual((r.noisy_rmse, r.mean_rmse), (0, .5))
        np.testing.assert_array_equal(r.mean_view, [[1, 1]])
        np.testing.assert_array_equal(r.median, [[0, 0]])

    def test_inclusive_threshold_and_changes(self):
        image = np.array([[[250, 127, 0], [200, 128, 9], [210, 0, 252]]], dtype=np.uint8)
        r = binary_study(image, "g", 3, 128, "dilation", "cross")
        np.testing.assert_array_equal(r.mask, [[0, 255, 0]])
        np.testing.assert_array_equal(r.changes, [[255, 0, 255]])
        self.assertEqual((r.before, r.after, r.changed), (1, 3, 2))
        self.assertIsNone(r.intermediate)
        edge = binary_study(image, "g", 3, 128, "edge", "cross")
        np.testing.assert_array_equal(edge.intermediate, r.result)
        np.testing.assert_array_equal(edge.result, r.changes)

    def test_cancel_both_studies(self):
        image = waves(64, 64)
        with self.assertRaises(CancelledError):
            median_study(image, "r", 3, .01, 79, cancelled=lambda: True)
        with self.assertRaises(CancelledError):
            binary_study(image, "gray", 3, 128, "closing", "square", cancelled=lambda: True)
