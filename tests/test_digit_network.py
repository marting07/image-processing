"""Perceptrón multicapa, sus gradientes y el reconocimiento de dígitos."""

from concurrent.futures import CancelledError
from math import log
from random import Random
import unittest

from image_processing.adapters.digits import read_digits
from image_processing.lab import digit_network as lab
from image_processing.lab.digit_recognition import prepare
from image_processing.operations.perceptron import (
    Network, Pass, deltas, descend, forward, gradient_gap, initial, loss, softmax,
)


class PerceptronTests(unittest.TestCase):
    # Una entrada, una neurona oculta y dos clases.
    network = Network(((2.0, 0.0),), ((1.0, 0.0), (-1.0, 4.0)))

    def test_hand_example(self):
        state = forward(self.network, (1.0, 1.0))
        self.assertEqual(state, Pass([2.0, 1.0], [.5, .5]))
        self.assertAlmostEqual(loss(state.shares, 0), log(2))
        self.assertEqual(deltas(self.network, state, 0), ([-.5, .5], [-1.0]))
        after, shares = descend(self.network, (1.0, 1.0), 0, .1)
        self.assertEqual(shares, [.5, .5])
        for row, expected in zip((*after.hidden, *after.output),
                                 ((2.1, .1), (1.1, .05), (-1.1, 3.95)), strict=True):
            for value, wanted in zip(row, expected, strict=True):
                self.assertAlmostEqual(value, wanted)
        self.assertAlmostEqual(forward(after, (1.0, 1.0)).shares[0], .7191, places=4)

    def test_silent_neuron_does_not_learn(self):
        network = Network(((-2.0, 0.0),), self.network.output)
        after, _ = descend(network, (1.0, 1.0), 0, .1)
        self.assertEqual(after.hidden, network.hidden)
        self.assertNotEqual(after.output, network.output)

    def test_gradient_matches_finite_differences(self):
        source = Random(4)
        for kind in range(3):
            network = initial(5, 4, 3, source)
            point = (*(source.random() for _ in range(5)), 1.0)
            self.assertLess(gradient_gap(network, point, kind), 1e-8)

    def test_gap_reveals_a_wrong_gradient(self):
        original = deltas.__globals__["deltas"]
        self.addCleanup(deltas.__globals__.__setitem__, "deltas", original)
        # Olvidar los pesos de salida es un error típico de retropropagación.
        deltas.__globals__["deltas"] = lambda n, s, k: (
            original(n, s, k)[0], [sum(original(n, s, k)[0])] * len(n.hidden))
        self.assertGreater(gradient_gap(self.network, (1.0, 1.0), 0), .5)

    def test_softmax_does_not_overflow(self):
        self.assertEqual(softmax([1000.0, 1000.0]), [.5, .5])
        self.assertEqual(softmax([1000.0, -1000.0]), [1.0, 0.0])
        self.assertGreater(loss([1.0, 0.0], 1), 600)

    def test_sizes(self):
        network = initial(64, 32, 10, Random(1))
        self.assertEqual(sum(map(len, (*network.hidden, *network.output))), 2410)
        self.assertTrue(all(row[-1] == 0 for row in network.hidden))
        with self.assertRaises(ValueError):
            initial(64, 0, 10, Random(1))


class LabTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = read_digits()
        cls.settings = lab.Settings(300, 16, .03, False)
        cls.field = cls.prepared()
        cls.result = lab.detect(cls.field, cls.settings)

    @classmethod
    def prepared(cls, shift=0):
        return prepare(*cls.data, None, "gray", "figures", shift)

    def test_learns_and_keeps_the_best_epoch(self):
        trained, estimate = self.result
        self.assertLess(trained.gap, 1e-8)
        self.assertEqual(len(trained.epochs), lab.EPOCHS)
        self.assertLess(trained.epochs[-1].loss, trained.epochs[0].loss / 5)
        missed = [e.validation for e in trained.epochs]
        self.assertEqual(trained.best, missed.index(min(missed)) + 1)
        self.assertGreater(estimate.test, .85)
        self.assertEqual(sum(map(sum, estimate.table)), 1797)
        self.assertAlmostEqual(sum(estimate.table[k][k] for k in range(10)) / 1797, estimate.test)
        self.assertEqual(len(estimate.found), len(self.field.digits))
        self.assertAlmostEqual(sum(estimate.shares[0]), 1)

    def test_same_settings_reuse_the_network(self):
        trained, estimate = self.result
        moved = lab.detect(self.prepared(1), self.settings, trained)
        self.assertIs(moved.trained, trained)
        self.assertLess(moved.estimate.test, estimate.test - .3)

    def test_moved_samples_resist_a_shift(self):
        settings = self.settings._replace(moved=True)
        trained = lab.learn(self.field, settings)
        fixed = lab.detect(self.prepared(1), self.settings, self.result.trained).estimate.test
        self.assertGreater(lab.detect(self.prepared(1), settings, trained).estimate.test, fixed + .2)

    def test_contributions_add_up_to_the_score(self):
        network, values = self.result.trained.network, self.field.digits[0].values
        parts = lab.contributions(network, values, 0)
        hidden = forward(network, lab.entry(values)).hidden
        score = sum(w * h for w, h in zip(network.output[0], hidden))
        self.assertAlmostEqual(sum(v for v, _ in parts) + network.output[0][-1], score)
        self.assertEqual(parts, tuple(sorted(parts, reverse=True)))

    def test_overflow_stops_the_training(self):
        original = lab.descend
        self.addCleanup(setattr, lab, "descend", original)
        lab.descend = lambda network, *rest: (network, [float("nan")] * 10)
        trained = lab.learn(self.field, self.settings)
        self.assertEqual((trained.best, trained.epochs), (0, ()))

    def test_settings_and_cancellation(self):
        with self.assertRaises(ValueError):
            lab.learn(self.field, self.settings._replace(neurons=7))
        with self.assertRaises(CancelledError):
            lab.learn(self.field, self.settings, cancelled=lambda: True)


if __name__ == "__main__":
    unittest.main()
