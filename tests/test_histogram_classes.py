"""Valles, Otsu multiclase, mezcla de gaussianas y escena de cuatro clases."""

from concurrent.futures import CancelledError
from itertools import combinations
from math import exp, sqrt
import random
import unittest

import numpy as np

from image_processing.lab import histogram_classes as lab
from image_processing.operations.histogram_classes import (
    Class, best_mixture, bic, mixture, mixture_table, partition, posteriors, step,
    threshold_table, valleys,
)
from image_processing.operations.otsu import otsu


def counts_of(pairs):
    counts = [0] * 256
    for level, count in pairs:
        counts[level] = count
    return counts


class PartitionTests(unittest.TestCase):
    def test_hand_example(self):
        # El grupo {10, 20} aporta 50 y los otros dos, 0.
        fit = partition(counts_of(((10, 1), (20, 1), (60, 1), (100, 1))), 3)
        self.assertEqual(fit.thresholds, (41, 81))
        self.assertEqual([c.mean for c in fit.classes], [15, 60, 100])
        self.assertEqual([c.deviation for c in fit.classes], [5, 0, 0])
        self.assertAlmostEqual(fit.separability, 1 - 50 / 5075)

    def test_two_classes_match_otsu(self):
        source = random.Random(4)
        for _ in range(8):
            counts = [source.randrange(40) if source.random() < .5 else 0 for _ in range(256)]
            expected, fit = otsu(counts), partition(counts, 2)
            self.assertEqual(fit.thresholds, (expected.level,))
            self.assertAlmostEqual(fit.separability, expected.separability)

    def test_three_classes_match_exhaustive_search(self):
        source = random.Random(7)
        counts = counts_of((v, source.randint(1, 30)) for v in source.sample(range(256), 12))
        values = [v for v, count in enumerate(counts) for _ in range(count)]

        def spread(low, high):
            part = [v for v in values if low <= v < high]
            mean = sum(part) / len(part)
            return sum((v - mean) ** 2 for v in part)

        levels = sorted(set(values))
        best = min(spread(0, a) + spread(a, b) + spread(b, 256)
                   for a, b in combinations(levels[1:], 2))
        fit = partition(counts, 3)
        self.assertAlmostEqual(best, sum(c.weight * len(values) * c.deviation ** 2
                                         for c in fit.classes), places=6)

    def test_invalid_input(self):
        with self.assertRaisesRegex(ValueError, "2 niveles"):
            partition(counts_of(((1, 5), (9, 5))), 3)
        for counts, size in (([1] * 10, 2), ([1] * 256, 0), ([-1] * 256, 2)):
            with self.assertRaises(ValueError):
                partition(counts, size)
        with self.assertRaises(TypeError):
            partition([1.0] * 256, 2)


class ValleyTests(unittest.TestCase):
    def test_hand_example(self):
        counts = counts_of(((10, 4), (12, 4)))
        two = valleys(counts, 2)
        self.assertEqual((two.modes, two.thresholds, two.passes), ((10, 12), (11,), 0))
        # Una pasada deja 1, 2, 2, 2, 1. La meseta es un solo modo.
        one = valleys(counts, 1)
        self.assertEqual((one.modes, one.thresholds, one.passes), ((11,), (), 1))
        self.assertEqual(one.smoothed[9:14], (1, 2, 2, 2, 1))
        self.assertEqual(sum(one.smoothed), 8)

    def test_wide_valley_and_ends(self):
        fit = valleys(counts_of(((0, 3), (255, 3))), 2)
        self.assertEqual((fit.modes, fit.thresholds), ((0, 255), (128,)))
        self.assertEqual([c.mean for c in fit.classes], [0, 255])
        with self.assertRaises(CancelledError):
            valleys([1, 5] * 128, 2, cancelled=lambda: True)


class MixtureTests(unittest.TestCase):
    def test_step_hand_example(self):
        counts = counts_of(((10, 2), (20, 2)))
        classes, _ = step(counts, (Class(.5, 10, 5), Class(.5, 20, 5)))
        share = 1 / (1 + exp(-2))
        self.assertAlmostEqual(share, .8808, places=4)
        self.assertAlmostEqual(classes[0].mean, 10 * share + 20 * (1 - share))
        self.assertAlmostEqual(classes[0].mean, 11.192, places=3)
        self.assertAlmostEqual(classes[0].deviation, 3.240, places=3)
        self.assertAlmostEqual(classes[0].weight, .5)

    def test_likelihood_never_decreases(self):
        source = random.Random(2)
        counts = [0] * 256
        for _ in range(4000):
            wide = source.random() < .7
            counts[min(255, max(0, round(source.gauss(80, 20) if wide else source.gauss(170, 6))))] += 1
        fit = best_mixture(counts, 2)
        self.assertTrue(fit.converged)
        for a, b in zip(fit.history, fit.history[1:]):
            self.assertGreaterEqual(b, a - 1e-6)
        low, high = fit.classes
        self.assertAlmostEqual(low.weight, .7, delta=.03)
        self.assertAlmostEqual(low.deviation, 20, delta=1)
        self.assertAlmostEqual(high.mean, 170, delta=1)
        self.assertGreater(bic(mixture(counts, partition(counts, 1).classes).history[-1], 1, 4000),
                           bic(fit.history[-1], 2, 4000))

    def test_wide_class_can_take_both_ends(self):
        table, doubt = mixture_table((Class(.5, 100, 30), Class(.5, 120, 5)))
        self.assertEqual((table[20], table[120], table[220]), (0, 1, 0))
        self.assertLessEqual(max(doubt), .5)

    def test_far_levels_and_flat_input(self):
        chance, logarithm = posteriors((Class(.5, 0, .3), Class(.5, 10, .3)), 255)
        self.assertEqual(chance, (0, 1))
        self.assertTrue(np.isfinite(logarithm))
        fit = mixture(counts_of(((40, 9),)), (Class(1, 40, 0),))
        self.assertAlmostEqual(fit.classes[0].deviation, sqrt(1 / 12))
        with self.assertRaises(CancelledError):
            mixture(counts_of(((40, 9),)), (Class(1, 40, 0),), cancelled=lambda: True)


class SceneTests(unittest.TestCase):
    def test_clean_scene_is_recovered(self):
        field = lab.prepare(None, "gray", "figures", 0, 1)
        self.assertAlmostEqual(sum(c.weight for c in field.real), 1)
        data = lab.detect(field, 4, 300)
        for estimate in data.estimates.values():
            self.assertEqual((estimate.scores, estimate.wrong), ((1, 1, 1, 1), 0))
        self.assertEqual(len(data.criteria), 4)

    def test_large_background_misleads_otsu(self):
        data = lab.detect(lab.prepare(None, "gray", "figures", 12, 1), 4, 300)
        score = {name: sum(e.scores) / 4 for name, e in data.estimates.items()}
        self.assertLess(score["otsu"], .5)
        self.assertGreater(score["mixture"], .9)
        self.assertAlmostEqual(score["mixture"], score["ideal"], delta=.01)
        self.assertEqual(data.criteria.index(min(data.criteria)) + 1, 4)

    def test_pairing(self):
        partners, scores = lab.pair_classes([[8, 2, 0], [0, 0, 5]])
        self.assertEqual((partners, scores), ((0, 2), (.8, 1)))
        self.assertEqual(lab.pair_classes([[4], [1]]), ((0, None), (.8, 0)))

    def test_image_without_truth(self):
        image = np.array([[10, 10, 200], [10, 90, 200]], dtype=np.uint8)
        data = lab.detect(lab.prepare(image, "gray", "image", 0, 1), 2, 50)
        self.assertNotIn("ideal", data.estimates)
        self.assertEqual(data.estimates["otsu"].detail_view[0, 2].tolist(), [200] * 3)
        self.assertEqual(threshold_table((5, 9))[4:10], (0, 1, 1, 1, 1, 2))
        with self.assertRaises(ValueError):
            lab.prepare(image, "gray", "other", 0, 1)
        with self.assertRaises(CancelledError):
            lab.prepare(image, "gray", "figures", 0, 1, cancelled=lambda: True)


if __name__ == "__main__":
    unittest.main()
