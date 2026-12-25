"""Votación por centros, máximos, ajuste y circunferencias conocidas."""

from concurrent.futures import CancelledError
from math import cos, pi, radians, sin
import unittest

import numpy as np

from image_processing.lab import circles as lab
from image_processing.operations.hough_circles import (
    CenterVotes, find_centers, fit_circle, ring, supporters, vote_centers,
)


CROSS = ((2, 5, 0.0), (8, 5, 0.0), (5, 2, 90.0), (5, 8, 90.0))


class VotingTests(unittest.TestCase):
    def test_four_points_support_the_centre(self):
        a = vote_centers(CROSS, (11, 11), 3, 3)
        self.assertEqual((a.votes.shape, a.first), ((1, 11, 11), 3))
        self.assertEqual((int(a.votes.sum()), int(a.votes[0, 5, 5])), (52, 4))
        self.assertEqual(int((a.votes == 4).sum()), 1)
        (peak,) = find_centers(a, 0.2, 0)
        self.assertEqual(peak[:4], (5, 5, 3, 4))
        self.assertAlmostEqual(peak.support, 4 / (6 * pi))

    def test_variable_radius_uses_one_plane_each(self):
        a = vote_centers(CROSS, (11, 11), 2, 4)
        self.assertEqual([int(v) for v in a.votes[:, 5, 5]], [0, 4, 0])
        np.testing.assert_array_equal(a.votes[1], vote_centers(CROSS, (11, 11), 3, 3).votes[0])

    def test_rings_share_no_cell(self):
        cells = [(dx, dy) for radius in range(2, 9) for dx, dy, _ in ring(radius)]
        self.assertEqual(len(cells), len(set(cells)))
        self.assertEqual(len(ring(3)), 16)
        self.assertIn((8, 0, 0.0), ring(8))

    def test_gradient_votes_on_both_sides(self):
        a = vote_centers(((10, 10, 0.0),), (21, 21), 6, 6, 5)
        self.assertEqual({(int(x), int(y)) for y, x in zip(*np.nonzero(a.votes[0]), strict=True)},
                         {(4, 10), (16, 10)})
        # 179,6° se redondea a 0°.
        b = vote_centers(((10, 10, 179.6),), (21, 21), 6, 6, 5)
        np.testing.assert_array_equal(a.votes, b.votes)

    def test_empty_invalid_and_cancelled(self):
        a = vote_centers((), (5, 5), 2, 3)
        self.assertEqual(find_centers(a, 0.1, 2), ())
        for first, last in ((1, 3), (4, 3), (2, 66), (190, 201)):
            with self.assertRaises(ValueError):
                vote_centers(CROSS, (11, 11), first, last)
        with self.assertRaises(TypeError):
            vote_centers(CROSS, (11, 11), 2.0, 3)
        for minimum, separation in ((0, 2), (1.1, 2), (0.5, -1)):
            with self.assertRaises(ValueError):
                find_centers(a, minimum, separation)
        for run in (lambda c: vote_centers(CROSS, (11, 11), 3, 3, cancelled=c),
                    lambda c: find_centers(a, 0.1, 2, cancelled=c)):
            with self.assertRaises(CancelledError):
                run(lambda: True)


class CenterTests(unittest.TestCase):
    def test_support_compares_radii_and_keeps_concentric(self):
        votes = np.zeros((11, 30, 30), dtype=np.uint16)
        votes[0, 15, 15] = 50     # r = 10, 80 %
        votes[10, 15, 15] = 80    # r = 20, 64 %
        votes[1, 15, 17] = 52     # r = 11, a 2 px y con un radio más
        a = CenterVotes(votes, 10)
        self.assertEqual([p[:3] for p in find_centers(a, 0.5, 4)], [(15, 15, 10), (15, 15, 20)])
        self.assertEqual(len(find_centers(a, 0.5, 2)), 3)
        self.assertEqual([p.radius for p in find_centers(a, 0.7, 0)], [10, 11])
        self.assertEqual(len(find_centers(a, 0.5, 0, limit=1)), 1)

    def test_ties_keep_the_first_row_and_column(self):
        votes = np.zeros((1, 9, 9), dtype=np.uint16)
        votes[0, 4, 5] = votes[0, 4, 4] = votes[0, 5, 3] = 12
        (peak,) = find_centers(CenterVotes(votes, 2), 0.5, 3)
        self.assertEqual((peak.a, peak.b), (4, 4))


class FitTests(unittest.TestCase):
    def test_hand_example_and_partial_arc(self):
        c = fit_circle([(x, y) for x, y, _ in CROSS])
        self.assertEqual((c.a, c.b, c.radius, c.pixels), (5, 5, 3, 4))
        self.assertAlmostEqual(c.arc, 4 / 36)
        arc = [(7.25 + 9.5 * cos(radians(t)), -3 + 9.5 * sin(radians(t))) for t in range(5, 90, 10)]
        c = fit_circle(arc)
        self.assertAlmostEqual(c.a, 7.25)
        self.assertAlmostEqual(c.b, -3)
        self.assertAlmostEqual(c.radius, 9.5)
        self.assertAlmostEqual(c.arc, 9 / 36)

    def test_aligned_points_have_no_circle(self):
        self.assertIsNone(fit_circle([(i, 2 * i) for i in range(6)]))
        self.assertIsNone(fit_circle([(0, 0), (1, 1)]))

    def test_supporters_need_distance_and_direction(self):
        points = (*CROSS, (5, 1, 0.0), (5, 9, 90.0), (5, 0, 90.0))
        self.assertEqual(len(supporters(points, 5, 5, 3, 1)), 6)
        self.assertEqual(supporters(points, 5, 5, 3, 1, 10), ((2, 5), (8, 5), (5, 2), (5, 8), (5, 9)))


class KnownCirclesTests(unittest.TestCase):
    image = np.full((40, 40), 90, dtype=np.uint8)

    def prepare(self, noise=0, first=10, last=40, guided=True, scene="figures", sigma=1.0):
        return lab.prepare(self.image, "gray", scene, noise, sigma, 12, 0.4, first, last, guided)

    def test_seven_circles_with_noise(self):
        for noise, sigma in ((0, 1.0), (20, 1.5)):
            field = self.prepare(noise, sigma=sigma)
            self.assertEqual(field.total, int(field.accumulator.votes.sum()))
            match = lab.detect(field, 0.4, 0.4, 6).match
            self.assertEqual((len(match.found), match.extra, match.missing), (7, (), ()))
            self.assertLess(match.center, 0.1)
            self.assertLess(match.radius, 0.1)
        # El disco 4, cortado por el marco, no alcanza el 70 % del arco.
        self.assertEqual(lab.detect(field, 0.4, 0.7, 6).match.missing, (2, 4))

    def test_fixed_radius_and_free_voting(self):
        for radius, found in ((30, 1), (33, 0)):
            self.assertEqual(len(lab.detect(self.prepare(10, radius, radius), 0.4, 0.4, 6).circles), found)
        guided, free = self.prepare(10, 20, 24), self.prepare(10, 20, 24, guided=False)
        self.assertEqual(guided.points, free.points)
        self.assertGreater(free.total, 8 * guided.total)

    def test_image_without_edges_and_slices(self):
        field = self.prepare(scene="image")
        self.assertEqual((field.points, field.total, field.expected), ((), 0, None))
        self.assertEqual(lab.detect(field, 0.4, 0.4, 6), lab.Detection((), None))
        self.assertFalse(lab.slice_view(field.accumulator, 40).any())
        votes = np.array([[[0, 1], [4, 16]]], dtype=np.uint16)
        np.testing.assert_array_equal(lab.slice_view(CenterVotes(votes, 7), 7), [[0, 64], [128, 255]])


if __name__ == "__main__":
    unittest.main()
