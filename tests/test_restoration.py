"""Controles del experimento de Wiener, sin interfaz gráfica."""

import unittest
from concurrent.futures import CancelledError
from math import inf

import numpy as np

from image_processing.adapters.waves import waves
from image_processing.lab.restoration import prepare, restore
from image_processing.operations.color import to_grayscale


class RestorationTests(unittest.TestCase):
    def test_waves_regularization(self):
        plane = to_grayscale(waves(64, 64))
        ex = prepare(plane, "fft", "binomial", 5, 2, 76)
        observation = ex.observed.copy()
        regular = restore(ex, .01, "laplacian")
        direct = restore(ex, 0, "constant")
        self.assertAlmostEqual(ex.baseline.rmse, 5.288853, places=5)
        self.assertAlmostEqual(regular.evaluation.rmse, 3.892774, places=5)
        self.assertAlmostEqual(regular.evaluation.psnr, 36.32562, places=5)
        self.assertGreater(direct.evaluation.rmse, 255)
        self.assertEqual((direct.blocked, regular.blocked), (283, 0))
        np.testing.assert_array_equal(ex.observed, observation)
        np.testing.assert_array_equal(ex.original, plane)

    def test_reference_only_changes_metrics(self):
        plane = np.full((4, 8), 80, dtype=np.uint8)
        ex = prepare(plane, "fft", "mean", 3, 0)
        plane.fill(0)
        r = restore(ex, .25, "constant")
        other = restore(ex._replace(original=plane), .25, "constant")
        np.testing.assert_array_equal(r.restored, other.restored)
        self.assertAlmostEqual(r.evaluation.rmse, 16)
        self.assertAlmostEqual(other.evaluation.rmse, 64)
        self.assertEqual(r.evaluation.error[0, 0], 64)
        self.assertEqual(other.evaluation.error[0, 0], 255)
        self.assertEqual(restore(ex, .25, "laplacian").evaluation.psnr, inf)

    def test_identity_on_odd_rectangle(self):
        plane = np.arange(15, dtype=np.uint8).reshape(3, 5)
        ex = prepare(plane, "dft", "mean", 1, 0)
        r = restore(ex, 0, "laplacian")
        self.assertLess(r.evaluation.maximum, 1e-12)
        np.testing.assert_array_equal(r.evaluation.image, plane)
        blur, operator, gain = r.frequency_maps
        self.assertEqual((blur[1, 2], operator[1, 2], gain[1, 2]), (255, 0, 255))
        self.assertGreater(operator[0, 0], 0)

    def test_zero_and_cancel(self):
        plane = np.zeros((4, 8), dtype=np.uint8)
        ex = prepare(plane, "fft", "binomial", 5, 0)
        r = restore(ex, .01, "constant")
        self.assertEqual(r.evaluation.psnr, inf)
        self.assertEqual(r.frequency_maps[1][2, 4], 255)
        with self.assertRaises(ValueError):
            restore(ex, .1, "unknown")
        with self.assertRaises(CancelledError):
            restore(ex, .1, "laplacian", cancelled=lambda: True)
        with self.assertRaises(CancelledError):
            prepare(plane, "fft", "mean", 1, 0, cancelled=lambda: True)
