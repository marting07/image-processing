"""Componentes principales e identificación de rostros sintéticos en una galería."""

from concurrent.futures import CancelledError
from math import sqrt
from random import Random
import unittest

import numpy as np

from image_processing.lab import face_identification as lab
from image_processing.operations.principal_components import (
    principal_components, project, symmetric_eigen,
)


class ComponentTests(unittest.TestCase):
    def test_eigenvectors_by_hand(self):
        values, vectors = symmetric_eigen(((2, 1), (1, 2)))
        np.testing.assert_allclose(values, (3, 1))
        half = sqrt(.5)
        np.testing.assert_allclose(np.abs(vectors), ((half, half), (half, half)))
        self.assertGreater(vectors[0][0] * vectors[0][1], 0)
        self.assertLess(vectors[1][0] * vectors[1][1], 0)

    def test_eigenvectors_satisfy_their_definition(self):
        source = Random(2)
        a = np.array([[source.gauss(0, 1) for _ in range(9)] for _ in range(9)])
        a += a.T
        values, vectors = symmetric_eigen(a.tolist())
        vectors = np.array(vectors)
        self.assertEqual(list(values), sorted(values, reverse=True))
        np.testing.assert_allclose(a @ vectors.T, vectors.T * values, atol=1e-10)
        np.testing.assert_allclose(vectors @ vectors.T, np.eye(9), atol=1e-12)

    def test_invalid_matrices(self):
        for rows in ((), ((1, 2),), ((1, 2), (3, 1))):
            with self.assertRaises(ValueError):
                symmetric_eigen(rows)
        with self.assertRaises(CancelledError):
            symmetric_eigen(((2, 1), (1, 2)), cancelled=lambda: True)

    def test_components_by_hand(self):
        found = principal_components(((0, 0), (2, 2), (4, 4)))
        self.assertEqual(found.mean, (2, 2))
        self.assertEqual(len(found.axes), 1)
        np.testing.assert_allclose(np.abs(found.axes[0]), (sqrt(.5), sqrt(.5)))
        self.assertAlmostEqual(found.variances[0], 16 / 3)
        ends = [project(found, p)[0] for p in ((0, 0), (2, 2), (4, 4))]
        self.assertAlmostEqual(abs(ends[0]), 2 * sqrt(2))
        np.testing.assert_allclose((ends[0] + ends[2], ends[1]), (0, 0), atol=1e-12)
        with self.assertRaises(ValueError):
            principal_components(((1, 1), (1, 1)))

    def test_all_the_components_keep_the_distances(self):
        source = Random(6)
        samples = [[source.random() for _ in range(12)] for _ in range(5)]
        found = principal_components(samples)
        self.assertEqual(len(found.axes), 4)
        a, b = (project(found, samples[i]) for i in (0, 3))
        self.assertAlmostEqual(lab.between(a, b), lab.between(samples[0], samples[3]))


class SearchTests(unittest.TestCase):
    def test_gallery_by_hand(self):
        # Una sola medida. La persona 0 está en 0 y la 1, en 10 y 7.
        vectors = [(1000.0,)] * (2 * lab.HALF * lab.SHOTS)
        vectors[0] = vectors[1] = (0.0,)
        vectors[lab.SHOTS], vectors[lab.SHOTS + 1] = (10.0,), (7.0,)
        vectors[lab.SHOTS + 2] = (8.0,)
        answer = next(a for a in lab.search(vectors, 5, 2) if a.place == lab.SHOTS + 2)
        self.assertEqual(answer.nearest[:2], ((1, 1, lab.SHOTS + 1), (8, 0, 0)))
        self.assertEqual(lab.outcome(answer, 1.5), lab.RIGHT)
        self.assertEqual(lab.outcome(answer, 1), lab.LOST)

    def test_absent_people_are_wrong_when_accepted(self):
        absent = lab.Answer(lab.HALF * lab.SHOTS + 2, ((.5, 3, 15),))
        self.assertEqual(lab.outcome(absent, 1), lab.WRONG)
        self.assertEqual(lab.outcome(absent, .5), lab.AWAY)


class LabTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.field = lab.prepare(.4, 5, .5)
        cls.result = lab.detect(cls.field, 20, 2, 40, .05)

    def test_counts_add_up(self):
        d = self.result
        self.assertEqual((d.known, d.strange, d.plane.shape), (60, 60, (640, 768)))
        for e in d.estimates.values():
            self.assertEqual(len(e.answers), 120)
            self.assertLessEqual(e.right, e.first)
            self.assertLessEqual(e.first + e.confused, d.known)
            self.assertEqual(e.view.shape, (640, 768, 3))
            self.assertEqual(e.rates[0], (0, 1, 0))
            self.assertAlmostEqual(e.rates[-1][1], 1 - e.first / d.known, delta=.02)

    def test_weighting_and_enrolment_help(self):
        whole, weighted = (self.result.estimates[n] for n in ("whole", "weighted"))
        self.assertGreater(weighted.right, whole.right)
        self.assertGreaterEqual(weighted.first, 54)
        single = lab.detect(self.field, 20, 1, 40, .05).estimates["whole"]
        self.assertGreater(whole.first, single.first)

    def test_smaller_gallery_and_photos_reused(self):
        small = lab.detect(self.field, 5, 2, 10, .05)
        self.assertEqual((small.known, small.strange), (15, 60))
        self.assertEqual(len(small.estimates["whole"].answers[0].nearest), 5)
        exact = lab.prepare(.4, 5, 0, self.field.scene)
        self.assertIs(exact.scene, self.field.scene)
        best = lab.detect(exact, 20, 2, 40, .05).estimates["weighted"]
        self.assertEqual(best.first, 60)

    def test_portraits(self):
        images = lab.portraits(self.field.components, 9)
        self.assertEqual([p.shape for p in images], [(32, 32)] * 10)

    def test_settings_and_cancellation(self):
        with self.assertRaises(ValueError):
            lab.prepare(1, 5, 0)
        with self.assertRaises(ValueError):
            lab.detect(self.field, 7, 2, 40, .05)
        for job in (lambda: lab.prepare(.4, 5, 0, self.field.scene, cancelled=lambda: True),
                    lambda: lab.detect(self.field, 5, 1, 5, 0, cancelled=lambda: True)):
            with self.assertRaises(CancelledError):
                job()


if __name__ == "__main__":
    unittest.main()
