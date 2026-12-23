"""Sección 6.2.5. Recorte global y presupuesto compartido con bloques."""

from concurrent.futures import CancelledError
from math import inf, sqrt
import unittest

import numpy as np

from image_processing.operations.dct_compression import compare, global_only, prepare


def ramp():
    return np.array([[(16*x + 11*y) % 256 for x in range(16)] for y in range(8)],
                    dtype=np.uint8)


class CompressionTests(unittest.TestCase):
    def test_figure_617_and_block_budgets(self):
        data = prepare(ramp())
        spectra = (data.global_coefficients, data.block_coefficients)
        copies = [s.copy() for s in spectra]
        for percent, count, per_block in ((100, 128, 64), (80, 102, 51),
                                          (25, 32, 16), (10, 13, 6)):
            single = global_only(data, percent)
            whole, tiles = compare(data, percent)
            self.assertEqual(single.count, count)
            self.assertEqual(whole.count, 2 * per_block)
            self.assertEqual(tiles.count, whole.count)
            for result in (single, whole, tiles):
                self.assertEqual(result.mask.dtype, np.uint8)
                self.assertEqual(result.restored.dtype, np.float64)
                self.assertLessEqual(set(result.mask.flat), {0, 255})
                self.assertEqual(list(result.mask.flat).count(255), result.count)
            np.testing.assert_array_equal(tiles.mask[:, :8], tiles.mask[:, 8:])
        self.assertEqual(whole.mask[0, 4], 255)
        self.assertEqual(whole.mask[1, 3], 255)
        self.assertEqual(whole.mask[2, 2], 0)
        self.assertEqual(single.mask[2, 2], 255)
        self.assertAlmostEqual(single.rmse, 37.610452813, delta=1e-9)
        self.assertAlmostEqual(whole.rmse, 37.958138827, delta=1e-9)
        self.assertAlmostEqual(tiles.rmse, 38.017375399, delta=1e-9)
        self.assertAlmostEqual(tiles.maximum, 140.438981485, delta=1e-9)
        self.assertAlmostEqual(tiles.psnr, 16.531160984, delta=1e-9)
        self.assertLess(min(tiles.restored.flat), -33)
        for current, previous in zip(spectra, copies):
            np.testing.assert_array_equal(current, previous)

    def test_parseval_and_nested_masks_on_full_support(self):
        data = prepare(ramp())
        power = sum(int(x)**2 for x in data.original.flat)
        previous = [inf, inf]
        for percent in range(1, 101):
            for i, result in enumerate(compare(data, percent)):
                self.assertLessEqual(result.rmse, previous[i] + 1e-9)
                previous[i] = result.rmse
                loss = result.rmse**2 * data.original.size / power
                self.assertAlmostEqual(result.energy, 1 - loss, delta=1e-12)
        self.assertLess(max(previous), 1e-9)

    def test_reflection_crop_and_original_metrics(self):
        # Una sola continua en 8 × 8. La fila reflejada suma 140.
        plane = np.array([[0, 10, 50]], dtype=np.uint8)
        data = prepare(plane)
        plane[0, 0] = 255
        for result in compare(data, 1):
            self.assertEqual(result.mask.shape, (8, 8))
            self.assertEqual(result.count, 1)
            mean = (0 + 10 + 50 + 10 + 0 + 10 + 50 + 10) / 8
            np.testing.assert_allclose(result.restored, [[mean]*3], atol=1e-9, rtol=0)
            expected = sqrt(sum((x - mean)**2 for x in (0, 10, 50)) / 3)
            self.assertAlmostEqual(result.rmse, expected, delta=1e-9)
            self.assertAlmostEqual(result.maximum, 50 - mean, delta=1e-9)
        for image in (plane.T, ramp()[:7, :9], ramp()[:, ::-1].T):
            for result in compare(prepare(image), 100):
                np.testing.assert_allclose(result.restored, image, atol=1e-9, rtol=0)

    def test_zero_energy_and_constant_blocks(self):
        for result in compare(prepare(np.zeros((1, 1), dtype=np.uint8)), 1):
            self.assertIsNone(result.energy)
            self.assertEqual((result.rmse, result.maximum, result.psnr), (0, 0, inf))
        image = np.array([[25]*8 + [100]*8]*8, dtype=np.uint8)
        whole, tiles = compare(prepare(image), 1)
        self.assertGreater(whole.rmse, 1)
        self.assertLess(tiles.maximum, 1e-9)
        self.assertAlmostEqual(tiles.energy, 1, delta=1e-12)

    def test_validation_and_cancellation(self):
        for shape in ((0, 2), (1, 513), (513, 1), (2, 2, 3)):
            with self.assertRaises(ValueError):
                prepare(np.zeros(shape, dtype=np.uint8))
        with self.assertRaises(TypeError):
            prepare(np.zeros((8, 8)))
        with self.assertRaises(CancelledError):
            prepare(ramp(), cancelled=lambda: True)
        data = prepare(ramp())
        for function in (global_only, compare):
            for percent in (0, 101):
                with self.assertRaises(ValueError):
                    function(data, percent)
            for percent in (True, 25.5):
                with self.assertRaises(TypeError):
                    function(data, percent)
            with self.assertRaises(CancelledError):
                function(data, 80, cancelled=lambda: True)
