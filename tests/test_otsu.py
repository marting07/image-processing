"""Umbral de Otsu en casos resueltos a mano y contra una búsqueda directa."""

from fractions import Fraction
from random import Random
from unittest import TestCase

from image_processing.operations.otsu import otsu


def histogram(**levels):
    counts = [0] * 256
    for name, count in levels.items():
        counts[int(name[1:])] = count
    return counts


def between(counts, level):
    """Definición ω₀ ω₁ (μ₁ − μ₀)² con aritmética racional."""
    dark = sum(counts[:level])
    light = sum(counts[level:])
    if not dark or not light:
        return Fraction(0)
    first = Fraction(sum(v * counts[v] for v in range(level)), dark)
    second = Fraction(sum(v * counts[v] for v in range(level, 256)), light)
    return Fraction(dark * light, (dark + light)**2) * (second - first)**2


class OtsuTests(TestCase):
    def test_hand_calculation(self):
        # Seis píxeles en 10, 20, 90 y 100 con conteos 2, 1, 1 y 2.
        result = otsu(histogram(v10=2, v20=1, v90=1, v100=2))
        self.assertEqual((result.first, result.last, result.level), (21, 90, 56))
        self.assertEqual(result.counts, (3, 3))
        self.assertAlmostEqual(result.means[0], 40 / 3)
        self.assertAlmostEqual(result.means[1], 290 / 3)
        self.assertAlmostEqual(result.between[56], 15625 / 9)
        self.assertAlmostEqual(result.separability, 625 / 633)
        self.assertAlmostEqual(result.deviations[0], (200 / 9)**.5)

    def test_two_levels_are_fully_separable(self):
        result = otsu(histogram(v0=7, v255=1))
        self.assertEqual((result.first, result.last, result.level), (1, 255, 128))
        self.assertEqual(result.separability, 1)
        self.assertEqual(result.deviations, (0, 0))
        adjacent = otsu(histogram(v41=3, v42=5))
        self.assertEqual((adjacent.first, adjacent.level, adjacent.last), (42, 42, 42))

    def test_matches_direct_search(self):
        for seed in range(12):
            rng = Random(seed)
            counts = [rng.randrange(60) if rng.random() < .6 else 0 for _ in range(256)]
            values = [between(counts, level) for level in range(256)]
            result = otsu(counts)
            self.assertEqual(values[result.level], max(values))
            self.assertEqual(result.first, values.index(max(values)))
            for level in (0, 1, 64, result.level, 255):
                self.assertAlmostEqual(result.between[level], float(values[level]))

    def test_total_variance_splits_into_within_and_between(self):
        counts = [(v * 37) % 23 for v in range(256)]
        result = otsu(counts)
        size = sum(counts)
        mean = sum(v * n for v, n in enumerate(counts)) / size
        total = sum(n * (v - mean)**2 for v, n in enumerate(counts)) / size
        within = sum(n * s * s for n, s in zip(result.counts, result.deviations, strict=True)) / size
        self.assertAlmostEqual(within + result.between[result.level], total)
        self.assertAlmostEqual(result.separability, result.between[result.level] / total)

    def test_single_level_and_invalid_counts(self):
        self.assertIsNone(otsu(histogram(v80=9)))
        with self.assertRaises(ValueError):
            otsu([0] * 256)
        with self.assertRaises(ValueError):
            otsu([1] * 255)
        with self.assertRaises(ValueError):
            otsu([-1] + [1] * 255)
        with self.assertRaises(TypeError):
            otsu([1.0] * 256)
