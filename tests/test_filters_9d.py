"""Controles con perfiles y conjuntos de píxeles calculados a mano en 7.9 y 7.10."""

import unittest

import numpy as np

from image_processing.operations.median import compare_filters, impulse_noise, window_values
from image_processing.operations.morphology import morphology


class StepTests(unittest.TestCase):
    def test_contrast_after_two_impulses(self):
        step = np.array([[30, 30, 30, 30, 210, 210, 210]] * 3, dtype=np.uint8)
        noisy = impulse_noise(step, 0.07, seed=79)
        self.assertEqual((noisy.salt, noisy.pepper), (1, 1))
        expected = step.copy()
        expected[1, 2], expected[1, 5] = 255, 0
        np.testing.assert_array_equal(noisy.image, expected)

        result = compare_filters(noisy.image, 3)
        left = (255, 210, 210, 210, 30, 30, 30, 30, 30)
        right = (210, 210, 210, 210, 210, 30, 30, 30, 0)
        self.assertEqual(window_values(noisy.image, 3, 1, 3), left)
        self.assertEqual(window_values(noisy.image, 4, 1, 3), right)
        np.testing.assert_array_equal(result.median[1], step[1])
        self.assertAlmostEqual(result.mean[1, 3], 1035 / 9, delta=1e-9)
        self.assertAlmostEqual(result.mean[1, 4], 1140 / 9, delta=1e-9)
        contrast = result.mean[1, 4] - result.mean[1, 3]
        self.assertAlmostEqual(contrast, 35 / 3, delta=1e-9)

        # En el margen superior se pierde la mayoría del nivel alto.
        upper = (210, 210, 210, 30, 30, 0)
        self.assertEqual(window_values(noisy.image, 4, 0, 3), upper)
        self.assertEqual(result.median[0, 4], 30)
        self.assertAlmostEqual(result.mean[0, 4], 690 / 6, delta=1e-9)


def _mask(*rows):
    return np.array([[255 if c == "#" else 0 for c in row] for row in rows], dtype=np.uint8)


class BinaryShapeTests(unittest.TestCase):
    def test_block_and_isolated_point(self):
        source = _mask(".......", ".###...", ".###.#.", ".###...", ".......")
        eroded = _mask(".......", ".......", "..#....", ".......", ".......")
        dilated = _mask("#####..", "#######", "#######", "#######", "#####..")
        opened = _mask(".......", ".###...", ".###...", ".###...", ".......")
        closed = _mask(".......", ".###...", ".#####.", ".###...", ".......")
        for operation, first, final in (
            ("opening", eroded, opened),
            ("closing", dilated, closed),
        ):
            with self.subTest(operation=operation):
                result = morphology(source, operation, "square", 3)
                np.testing.assert_array_equal(result.intermediate, first)
                np.testing.assert_array_equal(result.image, final)
                repeated = morphology(final, operation, "square", 3)
                np.testing.assert_array_equal(repeated.image, final)

    def test_signed_exterior_at_frame(self):
        source = _mask("##..", "#...", "....")
        expanded = _mask("###.", "##..", "#...")
        exterior = {(2, 0), (1, 1), (0, 2)}
        result = morphology(source, "edge", "cross", 3)
        np.testing.assert_array_equal(result.intermediate, expanded)
        for y, x in np.ndindex(source.shape):
            signed = int(source[y, x]) - int(result.intermediate[y, x])
            self.assertEqual(signed, -255 if (x, y) in exterior else 0)
            self.assertEqual(result.image[y, x], abs(signed))
        # Con extensión por cero el cierre pierde las ramas que tocan el marco.
        closed = morphology(source, "closing", "cross", 3)
        np.testing.assert_array_equal(closed.image, _mask("....", "....", "...."))
