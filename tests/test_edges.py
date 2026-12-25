"""Controles del gradiente, la supresión de no máximos y la histéresis."""

from concurrent.futures import CancelledError
from math import hypot
from unittest import TestCase

import numpy as np

from image_processing.lab.edges import (
    COMMON, EMPTY, EXTRA, MISSING, STATES, compare, contour_distance, contour_samples, detect,
    normal_profile, prepare,
)
from image_processing.operations.edges import across, edge_gradient, hysteresis, thin_edges


def step(low=20, high=120, side=16):
    plane = np.full((side, side), low, dtype=np.uint8)
    plane[:, side // 2:] = high
    return plane


class EdgeTests(TestCase):
    def test_hand_example_of_a_step(self):
        plane = np.tile(np.array([20, 20, 20, 120, 120, 120], dtype=np.uint8), (5, 1))
        g = edge_gradient(plane, "sobel")
        np.testing.assert_allclose(g.magnitude, np.tile([0, 0, 50, 50, 0, 0], (5, 1)), atol=1e-12)
        expected = np.zeros((5, 6))
        expected[1:4, 2] = 50
        np.testing.assert_allclose(g.thin, expected, atol=1e-12)

    def test_hand_example_of_hysteresis(self):
        thin = np.array([[5, 5, 12, 5, 0, 5, 5]], dtype=np.float64)
        result = hysteresis(thin, 4, 10)
        np.testing.assert_array_equal(result.states, [[3, 3, 4, 3, 0, 2, 2]])
        np.testing.assert_array_equal(result.mask, [[255, 255, 255, 255, 0, 0, 0]])
        self.assertEqual((result.counts, result.pieces), ((1, 0, 2, 3, 1), 1))
        np.testing.assert_array_equal(hysteresis(thin, 10, 10).states, [[1, 1, 4, 1, 0, 1, 1]])

    def test_diagonal_link_and_inclusive_levels(self):
        thin = np.zeros((4, 4))
        thin[0, 0], thin[1, 1], thin[2, 2], thin[0, 3] = 10, 4, 4, 4
        result = hysteresis(thin, 4, 10)
        self.assertEqual([result.states[p] for p in ((0, 0), (1, 1), (2, 2), (0, 3))], [4, 3, 3, 2])

    def test_hysteresis_matches_an_independent_flood(self):
        rng = np.random.default_rng(21)
        thin = rng.integers(0, 12, (30, 34)).astype(float)
        accepted = {tuple(p) for p in np.argwhere(thin >= 10)}
        pending = list(accepted)
        while pending:
            y, x = pending.pop()
            for j in range(y - 1, y + 2):
                for i in range(x - 1, x + 2):
                    if (0 <= j < 30 and 0 <= i < 34 and thin[j, i] >= 6 and (j, i) not in accepted):
                        accepted.add((j, i))
                        pending.append((j, i))
        mask = hysteresis(thin, 6, 10).mask
        self.assertEqual({tuple(p) for p in np.argwhere(mask)}, accepted)

    def test_both_operators_measure_a_ramp(self):
        y, x = np.mgrid[:32, :32]
        plane = (10 + 3 * x + 2 * y).astype(np.uint8)
        for operator in ("gaussian", "sobel"):
            g = edge_gradient(plane, operator, 1.0)
            for array, expected in ((g.dx, 3), (g.dy, 2), (g.magnitude, hypot(3, 2))):
                np.testing.assert_allclose(array[5:-5, 5:-5], expected, atol=1e-9)
            # Una pendiente constante no tiene máximos.
            self.assertFalse(g.thin[5:-5, 5:-5].any())

    def test_step_is_one_pixel_wide_in_every_orientation(self):
        for sigma in (0.6, 1.0, 2.0):
            for plane in (step(), step(120, 20), step().T.copy()):
                thin = edge_gradient(plane, "gaussian", sigma).thin
                lines = (thin if plane[0, 0] == plane[-1, 0] else thin.T)[1:-1]
                np.testing.assert_array_equal((lines > 1).sum(axis=1), 1)
                self.assertTrue((lines[:, 7] > 1).all())

    def test_neighbours_across_follow_the_direction(self):
        m = np.array([[1, 2, 3], [4, 9, 5], [6, 7, 8]], dtype=float)
        for gradient, expected in (((1, 0), (4, 5)), ((0, 1), (2, 7)), ((1, 1), (1, 8)),
                                   ((1, -1), (6, 3)), ((2, 1), (2.5, 6.5)), ((1, 2), (1.5, 7.5)),
                                   ((2, -1), (5, 4)), ((1, -2), (6.5, 2.5))):
            with self.subTest(gradient=gradient):
                gx, gy = gradient
                self.assertEqual(across(m, 1, 1, gx, gy), expected)
                self.assertEqual(across(m, 1, 1, -gx, -gy), expected)
        for gx in (-1e-16, 1e-16):
            for gy in (-1.0, 1.0):
                np.testing.assert_allclose(across(m, 1, 1, gx, gy), (2, 7))

    def test_constant_plane_and_unchanged_input(self):
        plane = step()
        before = plane.copy()
        edge_gradient(plane, "gaussian", 1.0)
        np.testing.assert_array_equal(plane, before)
        flat = edge_gradient(np.full((12, 12), 77, dtype=np.uint8), "gaussian", 1.0)
        self.assertFalse(flat.thin.any())
        self.assertEqual(hysteresis(flat.thin, 1, 2).pieces, 0)

    def test_invalid_parameters_and_cancellation(self):
        with self.assertRaises(ValueError):
            edge_gradient(step(), "other")
        with self.assertRaises(ValueError):
            edge_gradient(np.zeros((4, 4, 3), dtype=np.uint8), "sobel")
        for levels in ((0, 1), (3, 2), (1, float("nan")), (float("nan"), 2), (1, float("inf"))):
            with self.assertRaises(ValueError):
                hysteresis(np.zeros((3, 3)), *levels)
        with self.assertRaises(TypeError):
            hysteresis(np.zeros((3, 3)), "1", 2)
        for action in (lambda: edge_gradient(step(), "sobel", cancelled=lambda: True),
                       lambda: hysteresis(np.zeros((3, 3)), 1, 2, cancelled=lambda: True),
                       lambda: thin_edges(*(np.ones((3, 3)),) * 3, cancelled=lambda: True)):
            with self.assertRaises(CancelledError):
                action()


class EdgeStudyTests(TestCase):
    def known(self, noise, sigma=1.0, operator="gaussian"):
        return prepare(None, "gray", "figures", noise, operator, sigma)

    def test_contour_geometry(self):
        self.assertEqual(contour_distance(39.5, 60), 0)
        self.assertEqual(contour_distance(72, 40), 0.5)
        self.assertAlmostEqual(contour_distance(190, 184), 34)
        self.assertAlmostEqual(contour_distance(36.5, 35.5), 5)
        samples = contour_samples()
        self.assertEqual(len(samples), 950)
        self.assertLess(max(contour_distance(x, y) for x, y in samples), 1e-9)

    def test_moderate_noise_recovers_the_contours(self):
        d = detect(self.known(10), 12, 0.4)
        self.assertEqual((d.above, sum(d.edges.counts[3:]), d.edges.pieces), (2439, 1025, 4))
        self.assertEqual((d.score.coverage, d.score.precision, d.score.extra), (1, 1, 0))
        self.assertAlmostEqual(d.score.mean, 0.390, places=3)

    def test_hysteresis_closes_gaps_without_noise(self):
        field = self.known(20, 1.5)
        single, double = detect(field, 20, 1), detect(field, 20, 0.4)
        self.assertEqual((single.edges.pieces, double.edges.pieces), (61, 4))
        self.assertAlmostEqual(single.score.coverage, 0.7621, places=4)
        self.assertAlmostEqual(double.score.coverage, 0.9989, places=4)
        self.assertEqual((single.score.extra, double.score.extra), (0, 0))
        self.assertEqual(double.edges.counts[3], 363)

    def test_noise_above_the_high_level_spreads(self):
        narrow = self.known(20)
        self.assertEqual([detect(narrow, 12, r).score.extra for r in (0.4, 1)], [11548, 736])
        self.assertEqual(detect(self.known(20, 1.5), 12, 0.4).score.extra, 0)
        self.assertEqual(detect(self.known(10, operator="sobel"), 12, 0.4).score.extra, 14577)

    def test_wide_smoothing_cuts_the_corners(self):
        self.assertAlmostEqual(detect(self.known(0, 2.5), 8, 0.4).score.coverage, 0.9853, places=4)

    def test_views_and_empty_detection(self):
        mask = np.zeros((256, 256), dtype=np.uint8)
        mask[39, 72] = mask[10, 10] = 255
        score, view = compare(mask)
        self.assertEqual((score.correct, score.extra, score.precision), (1, 1, 0.5))
        self.assertEqual([tuple(view[p]) for p in ((39, 72), (10, 10), (20, 20), (88, 72))],
                         [COMMON, EXTRA, EMPTY, MISSING])
        nothing = detect(self.known(0), 200, 1)
        self.assertEqual((nothing.score.coverage, nothing.score.precision, nothing.score.mean),
                         (0, None, None))
        self.assertEqual(tuple(nothing.state_view[39, 72]), STATES[1])

    def test_image_channel_and_profile(self):
        image = np.zeros((16, 16, 3), dtype=np.uint8)
        image[:, 8:, 2] = 100
        field = prepare(image, "b", "image", 0, "gaussian", 1.0)
        d = detect(field, 12, 0.4)
        self.assertIsNone(d.score)
        self.assertEqual(tuple(d.detail_view[8, 7]), STATES[4])
        self.assertEqual(tuple(d.detail_view[8, 12]), (50, 50, 50))
        profile = dict(normal_profile(field, 7, 8))
        self.assertEqual((min(profile), max(profile)), (-4, 4))
        self.assertAlmostEqual(profile[0], profile[1])
        self.assertEqual(normal_profile(field, 1, 8), ())
        with self.assertRaises(ValueError):
            prepare(image, "b", "other", 0, "gaussian", 1.0)
        with self.assertRaises(ValueError):
            detect(field, 12, 0)
