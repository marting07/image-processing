"""Crecimiento desde semillas con casos a mano y figuras conocidas."""

from concurrent.futures import CancelledError
from unittest import TestCase

import numpy as np

from image_processing.lab.region_growing import MAX_SEEDS, SHAPE_SEEDS, study
from image_processing.lab.segmentation import shapes
from image_processing.operations.region_growing import grow_regions


ROW = np.array([[10, 14, 18, 22, 60]], dtype=np.uint8)


class RegionGrowingTests(TestCase):
    def test_three_references_on_a_ramp(self):
        # Con τ = 6 la semilla admite 2 píxeles, la media 3 y el vecino 4.
        for criterion, area in (("seed", 2), ("mean", 3), ("neighbor", 4)):
            with self.subTest(criterion):
                result = grow_regions(ROW, [(0, 0)], criterion, 6, 4)
                np.testing.assert_array_equal(result.labels[0], [1] * area + [0] * (5 - area))
                self.assertEqual(result.regions[0].area, area)
        self.assertEqual(result.steps.tolist(), [[0, 1, 2, 3, -1]])
        self.assertEqual(result.regions[0].mean, 16)

    def test_tolerance_is_inclusive(self):
        for criterion in ("seed", "mean", "neighbor"):
            self.assertEqual(grow_regions(ROW, [(0, 0)], criterion, 3, 4).regions[0].area, 1)
            self.assertGreater(grow_regions(ROW, [(0, 0)], criterion, 4, 4).regions[0].area, 1)

    def test_box_centroid_and_connectivity(self):
        plane = np.array([[90, 90, 0], [90, 0, 0], [0, 0, 90]], dtype=np.uint8)
        region = grow_regions(plane, [(1, 0)], "seed", 0, 4).regions[0]
        self.assertEqual(region, (1, (1, 0), 3, 0, 0, 1, 1, 1 / 3, 1 / 3, 90))
        diagonal = np.array([[90, 0], [0, 90]], dtype=np.uint8)
        self.assertEqual(grow_regions(diagonal, [(0, 0)], "seed", 0, 4).regions[0].area, 1)
        self.assertEqual(grow_regions(diagonal, [(0, 0)], "seed", 0, 8).regions[0].area, 2)

    def test_seeds_share_a_uniform_row_by_turns(self):
        plane = np.full((1, 7), 50, dtype=np.uint8)
        plane.flags.writeable = False
        result = grow_regions(plane, [(0, 0), (6, 0)], "mean", 0, 8)
        # El centro equidista y lo toma la primera semilla.
        np.testing.assert_array_equal(result.labels, [[1, 1, 1, 1, 2, 2, 2]])
        np.testing.assert_array_equal(result.steps, [[0, 1, 2, 3, 2, 1, 0]])

    def test_without_seeds_nothing_is_assigned(self):
        result = grow_regions(ROW, [], "mean", 255, 4)
        self.assertEqual(result.regions, ())
        self.assertFalse(result.labels.any())

    def test_invalid_input_and_cancellation(self):
        for args, error in (
            (([(5, 0)], "seed", 3, 4), ValueError), (([(0, -1)], "seed", 3, 4), ValueError),
            (([(0, 0), (0, 0)], "seed", 3, 4), ValueError), (([(0, 0)], "other", 3, 4), ValueError),
            (([(0, 0)], "seed", 256, 4), ValueError), (([(0, 0)], "seed", 3, 6), ValueError),
            (([(0, 0)], "seed", 3.0, 4), TypeError), (([(0.0, 0)], "seed", 3, 4), TypeError),
        ):
            with self.subTest(args=args), self.assertRaises(error):
                grow_regions(ROW, *args)
        with self.assertRaises(ValueError):
            grow_regions(np.zeros((2, 2, 3), dtype=np.uint8), [(0, 0)], "seed", 3, 4)
        signals = iter([False, True])
        with self.assertRaises(CancelledError):
            grow_regions(np.zeros((30, 30), dtype=np.uint8), [(0, 0)], "seed", 0, 4,
                         cancelled=lambda: next(signals))


class GrowthStudyTests(TestCase):
    def grow(self, noise, slope, criterion, tolerance, size=1):
        plane, expected = shapes(noise, slope)
        return study(plane, expected, None, size, SHAPE_SEEDS, criterion, tolerance, 8)

    def test_uneven_light_is_recovered(self):
        self.assertEqual(self.grow(0, 100, "mean", 30).score.iou, 1)
        self.assertEqual(self.grow(0, 100, "neighbor", 5).score.iou, 1)
        self.assertLess(self.grow(0, 100, "seed", 5).score.iou, .5)
        self.assertAlmostEqual(self.grow(10, 100, "mean", 30).score.iou, .9820, places=4)

    def test_neighbor_reference_leaks_through_a_weak_border(self):
        self.assertAlmostEqual(self.grow(10, 100, "neighbor", 25).score.iou, .9993, places=4)
        leaked = self.grow(10, 100, "neighbor", 30)
        self.assertAlmostEqual(leaked.score.iou, .1991, places=4)
        self.assertGreater(leaked.growth.regions[2].area, 50000)

    def test_median_reduces_missing_pixels_and_is_reused(self):
        raw, smooth = self.grow(20, 0, "mean", 40), self.grow(20, 0, "mean", 40, 3)
        self.assertAlmostEqual(raw.score.iou, .954, places=3)
        self.assertAlmostEqual(smooth.score.iou, .996, places=3)
        plane, expected = shapes(20, 0)
        again = study(plane, expected, smooth.working, 3, SHAPE_SEEDS, "mean", 40, 8)
        np.testing.assert_array_equal(again.growth.labels, smooth.growth.labels)

    def test_views_and_seed_limit(self):
        result = study(ROW, None, None, 1, ((0, 0),), "neighbor", 6, 4)
        self.assertEqual(result.last_step, 3)
        np.testing.assert_array_equal(result.step_view, [[255, 189, 122, 55, 0]])
        np.testing.assert_array_equal(result.mask, [[255, 255, 255, 255, 0]])
        self.assertIsNone(result.score)
        single = study(ROW, None, None, 1, ((4, 0),), "seed", 0, 4)
        self.assertEqual(single.step_view[0, 4], 255)
        with self.assertRaises(ValueError):
            study(np.zeros((1, 20), dtype=np.uint8), None, None, 1,
                  tuple((x, 0) for x in range(MAX_SEEDS + 1)), "seed", 0, 4)
