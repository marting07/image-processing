"""Controles de la práctica 13A con figuras de máscara conocida."""

from concurrent.futures import CancelledError
from unittest import TestCase

import numpy as np

from image_processing.lab.segmentation import COMMON, EMPTY, EXTRA, MISSING, shapes, study


def known(noise=0, slope=0, level=None, dark=False, connectivity=8, minimum=1):
    return study(None, "gray", "shapes", noise, slope, level, dark, connectivity, minimum)


class SegmentationTests(TestCase):
    def test_clean_shapes_are_recovered_exactly(self):
        result = known()
        self.assertEqual((result.level, result.otsu.first, result.otsu.last), (121, 81, 160))
        self.assertEqual(result.score, (12849, 0, 0, 1.0))
        self.assertEqual([r.area for r in result.components.regions], [3625, 4128, 3048, 2048])
        # Los cuadrados se tocan en una esquina y se separan con cuatro vecinos.
        self.assertEqual(len(known(connectivity=4).components.regions), 5)

    def test_minimum_area_removes_noise(self):
        raw, clean = known(noise=20), known(noise=20, minimum=30)
        self.assertEqual((raw.level, clean.level), (118, 118))
        self.assertEqual((raw.found, clean.found, len(clean.components.regions)), (1375, 1375, 4))
        self.assertAlmostEqual(raw.score.iou, .8739, places=4)
        self.assertAlmostEqual(clean.score.iou, .9798, places=4)
        np.testing.assert_array_equal(raw.plane, clean.plane)

    def test_uneven_light_breaks_a_global_threshold(self):
        result = known(slope=100)
        self.assertLess(result.score.iou, .45)
        best = max(known(slope=100, level=level).score.iou for level in range(90, 180, 15))
        self.assertLess(best, .9)

    def test_views_follow_the_comparison(self):
        result = known(noise=20, minimum=30)
        _, expected = shapes(20, 0)
        for y, x in np.ndindex(expected.shape):
            color = {(255, 255): COMMON, (255, 0): EXTRA, (0, 255): MISSING, (0, 0): EMPTY}[
                int(result.mask[y, x]), int(expected[y, x])]
            if tuple(result.detail_view[y, x]) != color:
                self.fail(f"Color incorrecto en ({x}, {y})")

    def test_image_channel_polarity_and_background(self):
        image = np.zeros((4, 5, 3), dtype=np.uint8)
        image[:, :, 1] = 200
        image[1:3, 1:4, 1] = 20
        before = image.copy()
        result = study(image, "g", "image", 0, 0, None, True, 4, 1)
        self.assertEqual(result.level, 111)
        self.assertEqual([r.area for r in result.components.regions], [6])
        np.testing.assert_array_equal(result.mask == 255, image[:, :, 1] == 20)
        self.assertEqual(tuple(result.detail_view[1, 1]), (20, 20, 20))
        self.assertEqual(tuple(result.detail_view[0, 0]), EMPTY)
        self.assertIsNone(result.score)
        np.testing.assert_array_equal(image, before)

    def test_uniform_plane_needs_a_manual_level(self):
        image = np.full((3, 3), 90, dtype=np.uint8)
        with self.assertRaisesRegex(ValueError, "un solo nivel"):
            study(image, "gray", "image", 0, 0, None, False, 8, 1)
        manual = study(image, "gray", "image", 0, 0, 90, False, 8, 1)
        self.assertIsNone(manual.otsu)
        self.assertEqual(manual.components.regions[0].area, 9)

    def test_invalid_scene_and_cancellation(self):
        with self.assertRaises(ValueError):
            study(None, "gray", "other", 0, 0, None, False, 8, 1)
        with self.assertRaises(ValueError):
            shapes(0, 151)
        with self.assertRaises(TypeError):
            shapes(0, 1.5)
        with self.assertRaises(CancelledError):
            study(None, "gray", "shapes", 0, 0, None, False, 8, 1, cancelled=lambda: True)
