"""Controles numéricos que atraviesan varias prácticas del laboratorio."""

import unittest

import numpy as np

from image_processing.adapters import jobs
from image_processing.lab.experiment import Experiment
from image_processing.lab.geometry import Geometry
from image_processing.operations.matrix import affine


class ValidationTests(unittest.TestCase):
    def test_half_ties_after_decimal_transformations(self):
        # Al ampliar 120 %, u = 3 + (x − 3) × 5/6. Los extremos son 0.5 y 5.5.
        ramp = np.array([[0, 3, 6, 9, 12, 15, 18]], dtype=np.uint8)
        for mode, expected in (
            ("nearest", [3, 3, 6, 9, 12, 15, 18]),
            ("bilinear", [2, 4, 7, 9, 12, 14, 17]),
        ):
            with self.subTest(mode=mode):
                scale = Geometry.create(7, 1, "scale", 120, mode)
                result = jobs.geometry(ramp, scale.direct, mode, 1)
                np.testing.assert_array_equal(result, [expected])

        # Sin empate entre índices, la intensidad 5 × (x + 0.1) sí termina en .5.
        ramp = np.array([[0, 5, 10, 15, 20, 25, 30]], dtype=np.uint8)
        shift = affine(7, 1, tx=-0.1, centered=False)
        result = jobs.geometry(ramp, shift, "bilinear", 1)
        np.testing.assert_array_equal(result, [[1, 6, 11, 16, 21, 26, 0]])

        # Las diferencias comprobables a ambos lados se siguen distinguiendo.
        for fraction, expected in ((0.499999, 0), (0.500001, 5)):
            shift = affine(7, 1, tx=-fraction, centered=False)
            result = jobs.geometry(ramp, shift, "nearest", 1)
            self.assertEqual(result[0, 0], expected)
        shift = affine(7, 1, tx=-0.099999, centered=False)
        result = jobs.geometry(ramp, shift, "bilinear", 1)
        np.testing.assert_array_equal(result, [[0, 5, 10, 15, 20, 25, 0]])

    def test_half_tie_with_maximum_contrast(self):
        # u = 256 + (1 − 256) × 5/6 = 43.5. El contraste amplifica el error.
        source = np.zeros((1, 513, 3), dtype=np.uint8)
        source[0, 43] = (0, 255, 1)
        source[0, 44] = (255, 0, 2)
        scale = affine(513, 1, sx=1.2, sy=1.2)
        result = jobs.geometry(source, scale, "bilinear", 1)
        np.testing.assert_array_equal(result[0, 1], [128, 128, 2])

    def test_rgb_impulse_between_preview_centers(self):
        rgb = np.zeros((3, 641, 3), dtype=np.uint8)
        rgb[1, 513] = (250, 0, 22)
        experiment = Experiment(rgb)
        step = experiment.stride
        self.assertEqual(step, 2)

        # El brillo satura el rojo. El gris del impulso es 317/3 → 106.
        for operation, amount in (("brightness", 20), ("gray", 0)):
            experiment.configure(operation, amount)
            token = experiment.begin(preview=False)
            result = jobs.transform(experiment.input, operation, amount)
            self.assertTrue(experiment.complete(token, result))
            self.assertTrue(experiment.promote())
        expected = np.full((3, 641), 20, dtype=np.uint8)
        expected[1, 513] = 106
        np.testing.assert_array_equal(experiment.input, expected)

        # El exceso de 86 se reparte con pesos 1, 2 y 4 sobre 16.
        expected[:, 512:515] = [[25, 31, 25], [31, 42, 31], [25, 31, 25]]
        experiment.configure("binomial", 3)
        for stride in (step, 1):
            token = experiment.begin(preview=stride != 1)
            result = jobs.neighborhood(experiment.input, "binomial", 3, "replicate", stride)
            self.assertTrue(experiment.complete(token, result))
            np.testing.assert_array_equal(result, expected[::stride, ::stride])
        self.assertTrue(experiment.promote())

        # Desplazar medio píxel mezcla columnas adyacentes del resultado cuantizado.
        shift = affine(641, 3, tx=0.5)
        expected[:, 0] = 0
        expected[:, 512:516] = [[23, 28, 28, 23], [26, 37, 37, 26], [23, 28, 28, 23]]
        preview = jobs.geometry(experiment.input, shift, "bilinear", step)
        full = jobs.geometry(experiment.input, shift, "bilinear", 1)
        np.testing.assert_array_equal(full, expected)
        np.testing.assert_array_equal(preview, expected[::step, ::step])
        (counts,), _ = jobs.histograms(preview, None)
        frequencies = {i: n for i, n in enumerate(counts) if n}
        self.assertEqual(frequencies, {0: 2, 20: 636, 23: 2, 28: 2})
