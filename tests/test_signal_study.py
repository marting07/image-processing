"""Perfil espacial, correspondencia de ejes y prácticas discretas."""

import unittest

import numpy as np

from image_processing.lab.signal_study import probe, transform, wave
from image_processing.operations.profile import profile


class SignalStudyTests(unittest.TestCase):
    def test_profile_axes_and_channels(self):
        image = np.array([[[10, 51, 14], [2, 1, 2], [0, 0, 1]],
                          [[3, 2, 1], [201, 44, 2], [7, 12, 92]]], dtype=np.uint8)
        image.flags.writeable = False
        self.assertEqual(profile(image, "row", 0, 0, 3), (25, 2, 0))
        self.assertEqual(profile(image, "column", 1, 0, 2, "r"), (2, 201))
        self.assertEqual(profile(image, "row", 1, 1, 2, "g"), (44, 12))
        self.assertEqual(profile(image[:, ::-1], "column", 0, 1, 1, "b"), (92,))
        self.assertEqual(profile(image[:, :, 0], "row", 1, 0, 2), (3, 201))

    def test_profile_contract(self):
        image = np.zeros((2, 3), np.uint8)
        for args in (("row", 2, 0, 1), ("column", 0, 0, 3), ("row", 0, -1, 2),
                     ("row", 1, 0, 0), ("x", 1, 0, 1), ("row", 1, 0, 1, "g")):
            with self.assertRaises(ValueError):
                profile(image, *args)
        with self.assertRaises(TypeError):
            profile(image, "row", 0, 1.0, 1)

    def test_signed_profiles_and_initial_state(self):
        x = (255, 255, 0)
        self.assertEqual(transform(x, "difference").result.series[0], (255, 0, -255))
        self.assertEqual(transform(x, "mean").result.series[0], (85, 170, 170))
        self.assertEqual(transform(x, "recurrence").result.series[0], (255, 318.75, 79.6875))
        self.assertEqual(transform(x, "threshold").result.series[0], (1, 1, 0))
        self.assertEqual(transform(x, "parity").result.axis, (-1, 0, 1))

    def test_common_axes_and_sample_mass(self):
        studies = [wave(key, 100) for key in ("cos", "complex", "impulse", "step")]
        for study in studies:
            self.assertEqual(study.source.axis, studies[0].source.axis)
            self.assertEqual(study.result.axis, tuple(range(-20, 21)))
            for i, n in enumerate(study.result.axis):
                self.assertAlmostEqual(study.source.axis[study.stride * i], n / 10)
        self.assertEqual(studies[0].result.series[0], studies[1].result.series[0])
        self.assertEqual(studies[2].source.series[0][20 * studies[2].stride], 10)
        self.assertEqual(studies[2].result.series[0], studies[3].result.series[1])
        self.assertEqual(sum(studies[3].result.series[1]), 1)

    def test_parallels_and_counterexamples(self):
        for key in ("difference", "moving", "linear", "series", "matrix"):
            a, b = probe(key).result.series
            self.assertEqual(a, b, key)
        for key in ("fixed", "nonlinear", "repeat"):
            a, b = probe(key).result.series
            self.assertNotEqual(a, b, key)
        for key in ("gain", "clip"):
            study = probe(key)
            self.assertEqual(study.result.series[1] == study.source.series[0], key == "gain")
        self.assertEqual(probe("stability", 64).result.series[1][-1], 64)
