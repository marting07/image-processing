"""Transiciones del laboratorio con respuestas sintéticas y sin Qt."""

import unittest

import numpy as np

from image_processing.lab.experiment import Experiment


def pixel(value):
    return np.array([[value]], dtype=np.uint8)


class ExperimentTests(unittest.TestCase):
    def setUp(self):
        self.exp = Experiment(pixel(100))

    def apply(self, operation, delta, value):
        self.exp.configure(operation, delta)
        token = self.exp.begin(preview=False)
        self.assertTrue(self.exp.complete(token, pixel(value)))

    def test_explicit_chain_and_reset(self):
        exp = self.exp
        self.assertFalse(exp.promote())
        self.apply("brightness", 20, 120)
        self.assertEqual(exp.input[0, 0], 100)
        self.assertTrue(exp.promote())
        self.assertEqual((exp.steps, exp.delta, exp.input[0, 0]), (1, 20, 120))
        self.assertIsNone(exp.result)
        self.assertFalse(exp.promote())
        self.apply("negative", 0, 135)
        self.assertEqual(exp.result_label, "Negativo")
        self.assertTrue(exp.promote())
        self.assertEqual((exp.steps, exp.input[0, 0]), (2, 135))
        pending = exp.begin(False)
        exp.reset()
        self.assertFalse(exp.complete(pending, pixel(120)))
        self.assertEqual((exp.steps, exp.operation, exp.delta), (0, "brightness", 0))
        self.assertIs(exp.input, exp.original)
        self.assertEqual(exp.input[0, 0], 100)
        self.assertEqual(exp.result_label, "")
        self.apply("negative", 0, 155)
        self.assertEqual(exp.result[0, 0], 155)

    def test_snapshots_do_not_share_writable_data(self):
        source = pixel(100)
        exp = Experiment(source)
        source[0, 0] = 25
        self.assertEqual(exp.input[0, 0], 100)
        exp.complete(exp.begin(False), source)
        source[0, 0] = 0
        self.assertEqual(exp.result[0, 0], 25)
        exp.promote()
        for image in (exp.original, exp.input, exp.sample()):
            with self.assertRaises(ValueError):
                image[0, 0] = 1

    def test_preview_does_not_replace_or_promote_old_result(self):
        exp = self.exp
        self.apply("brightness", 20, 120)
        exp.configure("brightness", 30)
        exp.complete(exp.begin(True), pixel(130))
        self.assertEqual(exp.preview[0, 0], 130)
        self.assertFalse(exp.promote())
        self.assertEqual(exp.result_label, "Brillo +20")
        self.assertEqual(exp.result[0, 0], 120)
        exp.configure("brightness", 20)
        self.assertIsNone(exp.preview)
        self.assertFalse(exp.can_promote)
        self.apply("brightness", 30, 130)
        self.assertTrue(exp.can_promote)
        self.assertIsNone(exp.preview)

    def test_sampling_boundaries_and_channels(self):
        for width, step in ((640, 1), (641, 2), (1280, 2), (1281, 3)):
            with self.subTest(width=width):
                rgb = np.zeros((5, width, 3), dtype=np.uint8)
                rgb[step, step] = (3, 5, 7)
                exp = Experiment(rgb)
                sample = exp.sample()
                self.assertTrue(np.shares_memory(sample, exp.input))
                self.assertEqual(exp.stride, step)
                self.assertLessEqual(sample.shape[1], 640)
                np.testing.assert_array_equal(sample[1, 1], [3, 5, 7])
                self.assertTrue(exp.complete(exp.begin(True), sample))
                self.assertFalse(exp.promote())
                self.assertIsNone(exp.result)
        tall = Experiment(np.zeros((641, 2), dtype=np.uint8))
        self.assertEqual(tall.sample().shape, (321, 1))
        with self.assertRaises(ValueError):
            tall.complete(tall.begin(True), tall.input)
        with self.assertRaises(ValueError):
            tall.complete(tall.begin(False), tall.sample())

    def test_late_duplicate_and_foreign_responses_are_ignored(self):
        exp = self.exp
        foreign = Experiment(pixel(5)).begin(False)
        old = exp.begin(True)
        current = exp.begin(False)
        self.assertFalse(exp.complete(foreign, pixel(5)))
        self.assertFalse(exp.complete(old, None))
        self.assertTrue(exp.complete(current, pixel(100)))
        self.assertFalse(exp.complete(current, pixel(15)))
        self.assertEqual(exp.result[0, 0], 100)
        pending = exp.begin(True)
        self.assertTrue(exp.promote())
        self.assertFalse(exp.complete(pending, pixel(15)))
        self.assertIsNone(exp.preview)

    def test_cancel_and_failure_preserve_valid_result(self):
        exp = self.exp
        self.apply("brightness", -15, 85)
        previous = exp.result
        pending = exp.begin(False)
        exp.cancel()
        self.assertFalse(exp.complete(pending, pixel(0)))
        for invalid, error in ((pixel(0).astype(float), TypeError),
                               (np.zeros((1, 1, 3), dtype=np.uint8), ValueError)):
            token = exp.begin(False)
            with self.assertRaises(error):
                exp.complete(token, invalid)
            self.assertFalse(exp.complete(token, pixel(0)))
            self.assertIs(exp.result, previous)
            self.assertTrue(exp.can_promote)
            self.assertEqual(exp.input[0, 0], 100)

    def test_only_valid_changes_invalidate_pending_work(self):
        exp = self.exp
        token = exp.begin(False)
        for operation, delta in (("other", 0), ("brightness", 256), ("negative", True)):
            with self.assertRaises(ValueError):
                exp.configure(operation, delta)
        exp.configure("brightness", 0)
        self.assertTrue(exp.complete(token, pixel(100)))
        token = exp.begin(False)
        exp.configure("negative", 0)
        self.assertFalse(exp.complete(token, pixel(100)))
        self.assertFalse(exp.can_promote)
