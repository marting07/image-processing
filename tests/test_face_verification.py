"""Rostros sintéticos, alineación por puntos y verificación de parejas."""

from concurrent.futures import CancelledError
from math import sqrt
from random import Random
import unittest

import numpy as np

from image_processing.lab import face_verification as lab
from image_processing.lab.faces import RANGES, SIDE, invent, photograph, pose
from image_processing.operations.face_patch import aligned_patch, remove_plane
from image_processing.operations.matrix import project
from image_processing.operations.point_models import fit_similarity
from image_processing.operations.verification import (
    Pairs, distance, error_rates, pair_distances, verification_limit,
)


class AlignmentTests(unittest.TestCase):
    def test_similarity_by_hand(self):
        transform = fit_similarity(((0, 0), (2, 0)), ((1, 1), (1, 3)))
        self.assertEqual(transform, ((0, -1, 1), (1, 0, 1), (0, 0, 1)))
        self.assertEqual(project(transform, 1, 2), (-1, 2))

    def test_three_points_spread_the_error(self):
        source = ((0, 0), (4, 0), (2, 3))
        exact = fit_similarity(source, tuple((2 * x + 1, 2 * y - 3) for x, y in source))
        for row, expected in zip(exact, ((2, 0, 1), (0, 2, -3), (0, 0, 1)), strict=True):
            np.testing.assert_allclose(row, expected, atol=1e-12)
        moved = ((0, 0), (4, 1), (2, 3))
        best = fit_similarity(source, moved)

        def total(transform):
            return sum(distance(project(transform, *p), q) ** 2 for p, q in zip(source, moved))

        (a, _, c), (b, _, f), last = best
        self.assertGreater(total(best), 0)
        for da, db, dc, df in ((.01, 0, 0, 0), (0, .01, 0, 0), (0, 0, .01, 0), (0, 0, 0, .01)):
            for sign in (-1, 1):
                x, y = a + sign * da, b + sign * db
                self.assertGreater(total(((x, -y, c + sign * dc), (y, x, f + sign * df), last)),
                                   total(best))

    def test_repeated_points_are_rejected(self):
        for source in (((1, 1),), ((1, 1), (1, 1))):
            with self.assertRaises(ValueError):
                fit_similarity(source, source)

    def test_patch_samples_and_repeats_the_border(self):
        plane = np.array([[0, 10], [20, 30]], dtype=np.uint8)
        self.assertEqual(aligned_patch(plane, ((.5, 0, 0), (0, .5, 0), (0, 0, 1)), 3),
                         [0, 5, 10, 10, 15, 20, 20, 25, 30])
        self.assertEqual(aligned_patch(plane, ((1, 0, 1), (0, 1, 1), (0, 0, 1)), 2), [30] * 4)

    def test_plane_by_hand(self):
        self.assertEqual(remove_plane([1, 2, 3, 4], 2), [2.5] * 4)
        values = [3 + 2 * (i % 5) - i // 5 for i in range(25)]
        np.testing.assert_allclose(remove_plane(values, 5), [5] * 25)
        with self.assertRaises(ValueError):
            remove_plane([1, 2, 3], 2)


class DecisionTests(unittest.TestCase):
    pairs = Pairs((.2, .3, .6), (.4, .5, .7, .9))

    def test_limit_and_errors_by_hand(self):
        limit = verification_limit(self.pairs, .25)
        self.assertEqual(limit, .5)
        accepted, refused = error_rates(self.pairs, limit)
        self.assertEqual(accepted, 1 / 4)
        self.assertAlmostEqual(refused, 1 / 3)
        # Sin falsas aceptaciones admitidas, la pareja distinta más cercana queda fuera.
        self.assertEqual(error_rates(self.pairs, verification_limit(self.pairs, 0))[0], 0)
        with self.assertRaises(ValueError):
            verification_limit(self.pairs, 1)

    def test_every_pair_is_compared_once(self):
        pairs = pair_distances(((0, 0), (3, 4), (0, 1)), (0, 1, 0))
        self.assertEqual(pairs.same, (1,))
        np.testing.assert_allclose(pairs.different, (sqrt(18), 5))


class FaceTests(unittest.TestCase):
    def test_photo_is_reproducible_and_marks_the_eyes(self):
        def shoot(noise):
            source = Random(3)
            who = invent(source)
            for value, (low, high) in zip(who, RANGES, strict=True):
                self.assertTrue(low <= value <= high)
            return photograph(who, 0, pose(source, 0), noise, source)

        photo = shoot(0)
        np.testing.assert_array_equal(photo.plane, shoot(0).plane)
        self.assertEqual((photo.plane.shape, photo.plane.dtype), ((SIDE, SIDE), np.uint8))
        self.assertTrue((photo.plane != shoot(8).plane).any())
        # El iris es más oscuro que la piel entre los ojos.
        (ax, ay), (bx, by), _ = photo.points
        middle = photo.plane[round((ay + by) / 2), round((ax + bx) / 2)]
        for x, y in photo.points[:2]:
            self.assertLess(photo.plane[round(y), round(x)] + 40, middle)


class LabTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.field = lab.prepare(.4, 5)
        cls.result = lab.detect(cls.field, .5, "plane", 2, .01)

    def refused(self, *settings):
        return {name: e.refused for name, e in lab.detect(self.field, *settings).estimates.items()}

    def test_more_points_reject_fewer_right_pairs(self):
        found = {name: e.refused for name, e in self.result.estimates.items()}
        self.assertLess(found["mouth"], found["eyes"] - .1)
        self.assertLess(found["eyes"], found["fixed"] - .3)
        self.assertTrue(all(e.accepted < .03 for e in self.result.estimates.values()))
        self.assertEqual(lab.totals(self.field), (120, 3040))

    def test_plane_correction_removes_the_side_light(self):
        self.assertLess(self.refused(0, "plane", 2, .01)["mouth"], .03)
        self.assertGreater(self.refused(0, "mean", 2, .01)["mouth"], .3)

    def test_rates_move_in_opposite_directions(self):
        rates = self.result.estimates["mouth"].rates
        for before, after in zip(rates, rates[1:]):
            self.assertLessEqual(before[1], after[1])
            self.assertGreaterEqual(before[2], after[2])
        self.assertEqual(rates[0][1:], (0, 1))

    def test_comparison_of_one_photo(self):
        found = lab.compare(self.field, self.result.estimates["mouth"], 5)
        self.assertEqual({i for _, i in found.same}, {4, 6, 7})
        self.assertEqual(len(found.different), 76)
        self.assertEqual(list(found.different), sorted(found.different))

    def test_raw_patch_keeps_its_levels(self):
        photo = self.field.test[0]
        vector = lab.describe(photo, photo.points, "eyes", "raw", 0)
        picture = lab.patch_picture(vector, "raw")
        x, y = (round(v) for v in photo.points[0])
        self.assertLessEqual(abs(int(picture[11, 10]) - int(photo.plane[y, x])), 40)

    def test_settings_and_cancellation(self):
        with self.assertRaises(ValueError):
            lab.prepare(1, 5)
        with self.assertRaises(ValueError):
            lab.detect(self.field, 0, "otra", 2, .01)
        for job in (lambda: lab.prepare(0, 0, cancelled=lambda: True),
                    lambda: lab.detect(self.field, 0, "plane", 2, .01, cancelled=lambda: True)):
            with self.assertRaises(CancelledError):
                job()


if __name__ == "__main__":
    unittest.main()
