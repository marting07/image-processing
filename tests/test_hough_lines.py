"""Votación, máximos, segmentos y comparación con lados conocidos."""

from concurrent.futures import CancelledError
import unittest

import numpy as np

from image_processing.lab import lines as lab
from image_processing.operations.hough_lines import (
    Accumulator, Line, edge_pixels, find_lines, fit_segment, line_segments, peel_lines, turn,
    vote_lines,
)


COLUMN = tuple((2, y, 0.0) for y in range(5))


def grid(cells, center=20, theta_step=1.0):
    votes = np.zeros((2 * center + 1, round(180 / theta_step)), dtype=np.int32)
    for rho, column, value in cells:
        votes[rho + center, column] = value
    return Accumulator(votes, center, 1.0, theta_step)


class VotingTests(unittest.TestCase):
    def test_five_points_in_a_column(self):
        a = vote_lines(COLUMN, (5, 5), 45)
        self.assertEqual((a.votes.shape, a.center), ((13, 4), 6))
        expected = {0: {2: 5}, 1: {1: 1, 2: 1, 3: 1, 4: 2}, 2: {r: 1 for r in range(5)},
                    3: {-1: 2, 0: 1, 1: 2}}
        for t, cells in expected.items():
            found = {r - 6: int(v) for r, v in enumerate(a.votes[:, t]) if v}
            self.assertEqual(found, cells)
        self.assertEqual(find_lines(a, 5, 0, 0), (Line(2, 0, 5),))

    def test_gradient_limits_the_angles_across_the_cycle(self):
        a = vote_lines(((3, 1, 179.0),), (5, 5), 1, 1, 2)
        self.assertEqual({int(t) for t in np.nonzero(a.votes)[1]}, {177, 178, 179, 0, 1})
        self.assertEqual((turn(179, 1), turn(0, 90), turn(10, 170)), (2, 90, 20))

    def test_edge_direction_has_no_sense(self):
        mask = np.zeros((2, 3), dtype=np.uint8)
        mask[0, 1] = mask[1, 2] = 255
        dx = np.array([[0, -4, 0], [0, 0, 0]], dtype=float)
        dy = np.array([[0, 0, 0], [0, 0, -3]], dtype=float)
        self.assertEqual(edge_pixels(mask, dx, dy), ((1, 0, 0.0), (2, 1, 90.0)))

    def test_empty_invalid_and_cancelled(self):
        a = vote_lines((), (5, 5))
        self.assertFalse(a.votes.any())
        self.assertEqual(find_lines(a, 1, 2, 2), ())
        self.assertEqual(peel_lines(a, (), 1, 1, 2, 4), ())
        for steps in ((7, 1), (0, 1), (1, 0.1), (1, 1, 0)):
            with self.assertRaises(ValueError):
                vote_lines(COLUMN, (5, 5), *steps)
        with self.assertRaises(ValueError):
            find_lines(a, 0, 2, 2)
        for gap, length in ((2, 3), (1, 4)):
            with self.assertRaises(ValueError):
                line_segments(COLUMN, Line(2, 0, 5), 1, gap, length)
        for run in (lambda c: vote_lines(COLUMN, (5, 5), cancelled=c),
                    lambda c: find_lines(a, 1, 2, 2, cancelled=c),
                    lambda c: peel_lines(a, COLUMN, 1, 1, 2, 4, cancelled=c)):
            with self.assertRaises(CancelledError):
                run(lambda: True)


class PeakTests(unittest.TestCase):
    def test_distance_changes_sign_at_180_degrees(self):
        # (−3, 179°) y (3, 0°) son casi la misma recta. (3, 179°) es otra.
        a = grid(((3, 0, 10), (-3, 179, 8), (3, 179, 7)))
        self.assertEqual(find_lines(a, 5, 2, 2), (Line(3, 0, 10), Line(3, 179, 7)))

    def test_ties_keep_the_first_cell(self):
        a = grid(((3, 10, 6), (4, 10, 6), (3, 11, 6), (12, 60, 6)))
        self.assertEqual(find_lines(a, 6, 2, 2), (Line(3, 10, 6), Line(12, 60, 6)))
        self.assertEqual(find_lines(a, 7, 2, 2), ())
        self.assertEqual(find_lines(a, 6, 2, 2, limit=1), (Line(3, 10, 6),))


class SegmentTests(unittest.TestCase):
    def test_gap_splits_and_short_groups_are_dropped(self):
        points = [(x, 5, 90.0) for x in (*range(10), *range(12, 20), *range(30, 33))]
        line = Line(5, 90, len(points))
        (one, members), = line_segments(points, line, 1, 3, 4)
        self.assertEqual((one.pixels, len(members)), (18, 18))
        self.assertAlmostEqual(one.length, 19)
        self.assertEqual(sorted(round(x) for x in (one.x1, one.x2)), [0, 19])
        self.assertEqual([s.pixels for s, _ in line_segments(points, line, 1, 2, 4)], [8, 10])

    def test_spread_ignores_crossing_edges(self):
        points = [(x, 5, 90.0) for x in range(9)] + [(4, 6, 0.0)]
        found = line_segments(points, Line(5, 90, 9), 1.5, 2, 6, 10)
        self.assertEqual(found[0][1], tuple(sorted(range(9), key=lambda i: -i)))

    def test_fit_recovers_a_direction_between_cells(self):
        # Puntos (0, 0), (2, 1), (4, 2). La normal es (−1, 2)/√5 y la recta pasa por el origen.
        s = fit_segment(((0, 0, 0.0), (2, 1, 0.0), (4, 2, 0.0)))
        self.assertAlmostEqual(s.theta, 116.565051, places=5)
        self.assertAlmostEqual(s.rho, 0)
        self.assertAlmostEqual(s.length, 20 ** 0.5)
        with self.assertRaises(ValueError):
            fit_segment(((1, 1, 0.0),))

    def test_removing_votes_leaves_no_duplicates(self):
        points = tuple((8, y, 0.0) for y in range(20)) + tuple((x, 15, 90.0) for x in range(9, 20))
        a = vote_lines(points, (20, 20), 1)
        before = a.votes.copy()
        found = peel_lines(a, points, 8, 0.5, 2, 6)
        self.assertEqual([line.votes for line, _ in found], [20, 11])
        # 86° y 90° empatan a once votos y gana el primer ángulo. El ajuste lo corrige.
        self.assertEqual(found[1][0].theta, 86)
        self.assertEqual([(round(s.rho, 9), round(s.theta, 9)) for _, (s,) in found],
                         [(8, 0), (15, 90)])
        self.assertEqual([segment.pixels for _, (segment,) in found], [20, 11])
        np.testing.assert_array_equal(a.votes, before)
        # Sin longitud suficiente las celdas se descartan y el recorrido termina.
        self.assertEqual(peel_lines(a, points, 1, 1, 2, 60), ())


class KnownSidesTests(unittest.TestCase):
    image = np.full((40, 40), 90, dtype=np.uint8)

    def prepare(self, scene="figures", noise=0, sigma=1.0, guided=True):
        return lab.prepare(self.image, "gray", scene, noise, sigma, 12, 0.4, 1.0, 1.0, guided)

    def test_clean_scene_and_duplicates(self):
        field = self.prepare()
        self.assertEqual(len(field.sides), 14)
        self.assertEqual(field.total, int(field.accumulator.votes.sum()))
        match = lab.detect(field, "peel", 15, 8, 4, 15).match
        self.assertEqual((len(match.found), match.extra, match.missing), (14, (), ()))
        self.assertLess(match.turn, 0.1)
        self.assertLess(match.offset, 0.4)
        # La L superior queda a 4 px del rectángulo y la ventana la elimina.
        match = lab.detect(field, "window", 15, 8, 4, 15).match
        self.assertEqual(match.missing, (4,))

    def test_noise_and_free_voting(self):
        guided = self.prepare(noise=20, sigma=1.5)
        match = lab.detect(guided, "peel", 15, 8, 4, 15).match
        self.assertEqual((len(match.found), match.extra), (14, ()))
        free = self.prepare(noise=20, sigma=1.5, guided=False)
        self.assertEqual(free.total, 180 * len(free.points))
        self.assertEqual(free.points, guided.points)
        self.assertGreater(len(lab.detect(free, "window", 15, 8, 4, 15).match.extra), 20)

    def test_image_without_edges(self):
        field = self.prepare(scene="image")
        self.assertEqual((field.points, field.total, field.sides), ((), 0, None))
        self.assertFalse(field.accumulator_view.any())
        for method in ("peel", "window"):
            self.assertEqual(lab.detect(field, method, 1, 8, 4, 15), lab.Detection((), (), None))
        with self.assertRaises(ValueError):
            lab.detect(field, "otro", 1, 8, 4, 15)


if __name__ == "__main__":
    unittest.main()
