"""Comprobaciones de los apartados 7.11.1–7.11.5 de Calderón."""

from math import log, pi
import unittest

from image_processing.operations.probability import (
    bayes, events, gaussian_estimate, log_likelihood,
)


class EventTests(unittest.TestCase):
    def test_figure_727_and_partition(self):
        p = events(2, 2, 3, 0)
        self.assertEqual(p.total, 7)
        self.assertEqual((p.a, p.b, p.joint), (4/7, 5/7, 2/7))
        self.assertAlmostEqual(p.joint + (p.a - p.joint) + (p.b - p.joint), 1)
        self.assertEqual((p.a_given_b, p.b_given_a), (2/5, 1/2))
        self.assertFalse(p.independent)
        self.assertNotAlmostEqual(p.joint, p.a * p.b)

    def test_null_condition_is_distinct_from_zero_probability(self):
        p = events(0, 2, 0, 1)
        self.assertIsNone(p.a_given_b)
        self.assertEqual(p.b_given_a, 0)
        self.assertTrue(p.independent)
        self.assertIsNone(events(0, 0, 1, 1).b_given_a)

    def test_independence_and_exact_counts(self):
        p = events(2, 1, 4, 2)
        self.assertTrue(p.independent)
        self.assertAlmostEqual(p.joint, p.a * p.b)
        self.assertEqual((p.a_given_b, p.b_given_a), (p.a, p.b))
        n = 10**18
        self.assertFalse(events(n, n, n, n + 1).independent)

    def test_invalid_table(self):
        for count in (True, 2.0):
            with self.assertRaises(TypeError):
                events(1, 0, count, 0)
        with self.assertRaises(ValueError):
            events(1, -1, 1, 1)
        with self.assertRaises(ValueError):
            events(0, 0, 0, 0)


class BayesTests(unittest.TestCase):
    def test_reconstruct_conditional_and_three_hypotheses(self):
        p = events(2, 2, 3, 0)
        posterior = bayes((p.b, 1 - p.b), (p.a_given_b, 1))
        self.assertAlmostEqual(posterior[0], p.b_given_a, delta=1e-9)
        posterior = bayes((0.5, 0.3, 0.2), (0.2, 0.5, 0))
        self.assertAlmostEqual(sum(posterior), 1, delta=1e-9)
        for actual, expected in zip(posterior, (0.4, 0.6, 0), strict=True):
            self.assertAlmostEqual(actual, expected, delta=1e-9)

    def test_small_positive_evidence(self):
        self.assertEqual(bayes((1e-200, 1), (1e-200, 0)), (1, 0))

    def test_undefined_posterior_and_invalid_probabilities(self):
        for priors, likelihoods in (
            ((), ()), ((1,), (0,)), ((1, 0), (0, 1)), ((1,), (1, 0)),
            ((0.8,), (1,)), ((1.1, -0.1), (1, 1)), ((1,), (1.1,)),
            ((1,), (float("nan"),)),
        ):
            with self.subTest(priors=priors, likelihoods=likelihoods):
                with self.assertRaises(ValueError):
                    bayes(priors, likelihoods)


class GaussianTests(unittest.TestCase):
    def test_grid_maxima_match_ml_and_map(self):
        samples = (1, 2, 6)
        result = gaussian_estimate(samples, 0.5, 0, 0.5)
        self.assertEqual(result.ml, 3)
        self.assertEqual(result.map, 2.25)
        grid = [i / 4 for i in range(-4, 25)]

        def likelihood(mean):
            return log_likelihood(samples, mean, 0.5)

        self.assertAlmostEqual(likelihood(3), -1.5 * log(pi) - 14, delta=1e-9)
        self.assertEqual(max(grid, key=likelihood), result.ml)
        self.assertEqual(max(grid, key=lambda m: likelihood(m) - m*m), result.map)

    def test_different_variances_and_nonzero_prior_mean(self):
        result = gaussian_estimate((2, 4), 4, 6, 1)
        self.assertAlmostEqual(result.map, 5, delta=1e-9)
        self.assertAlmostEqual(log_likelihood([4], 2, 4), -0.5 * (log(8*pi) + 1))

    def test_invalid_gaussian_inputs(self):
        for samples in ((), (float("inf"),)):
            with self.assertRaises(ValueError):
                gaussian_estimate(samples, 1, 0, 1)
            with self.assertRaises(ValueError):
                log_likelihood(samples, 1, 1)
        for variance in (0, -1, float("nan")):
            with self.assertRaises(ValueError):
                gaussian_estimate((1,), variance, 0, 1)
            with self.assertRaises(ValueError):
                gaussian_estimate((1,), 1, 0, variance)
            with self.assertRaises(ValueError):
                log_likelihood((1,), 0, variance)
