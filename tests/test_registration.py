"""Pruebas sintéticas del registro afín."""

from concurrent.futures import CancelledError
from dataclasses import FrozenInstanceError
from math import dist, sin
import unittest

import numpy as np

from image_processing.operations.geometry import warp
from image_processing.operations.matrix import IDENTITY, affine, project
from image_processing.operations.registration import register


def texture(height=81, width=103):
    image = np.empty((height, width), dtype=np.uint8)
    for y in range(height):
        for x in range(width):
            image[y, x] = round(
                128 + 41*sin(x/4) + 32*sin(y/5) + 30*sin(x/8 + y/3)
            )
    return image


class RegistrationTests(unittest.TestCase):
    def test_identity_read_only_view(self):
        reference = texture(32, 32)[:, ::-1]
        reference.flags.writeable = False
        fit = register(reference, reference)
        self.assertEqual(fit.matrix, IDENTITY)
        self.assertEqual(fit.history[-1].rmse, 0)
        self.assertEqual(fit.reason, "Residuo nulo")
        with self.assertRaises(FrozenInstanceError):
            fit.history[-1].level = 5
        with self.assertRaises(FrozenInstanceError):
            fit.matrix = IDENTITY

    def test_recovers_reference_to_moving(self):
        reference = texture()
        for true_matrix, tolerance in (
            (affine(103, 81, tx=4, ty=-3), 0.01),
            (affine(103, 81, tx=2.5, ty=-1.75, angle=1.5,
                    sx=1.01, sy=0.98, shear_x=1), 0.1),
        ):
            moving = warp(reference, true_matrix)
            for method in ("gn", "lm"):
                with self.subTest(method=method, matrix=true_matrix):
                    fit = register(reference, moving, method)
                    for x, y in ((0, 0), (102, 0), (0, 80), (102, 80)):
                        self.assertLess(dist(project(fit.matrix, x, y),
                                             project(true_matrix, x, y)), tolerance)
                    self.assertGreater(fit.history[0].level, 0)
                    self.assertEqual(fit.history[-1].level, 0)
                    for before, after in zip(fit.history, fit.history[1:]):
                        self.assertEqual(after.damping > 0, method == "lm")
                        if before.level == after.level:
                            self.assertLess(after.rmse, before.rmse)
                            self.assertEqual(after.iteration, before.iteration + 1)
                        else:
                            self.assertEqual(after.iteration, 0)

    def test_iteration_limit_per_level(self):
        reference = texture()
        moving = warp(reference, affine(103, 81, tx=3))
        fit = register(reference, moving, iterations=1)
        self.assertTrue(all(step.iteration <= 1 for step in fit.history))
        self.assertEqual(fit.reason, "Límite de iteraciones")

    def test_insufficient_texture(self):
        image = texture()
        stripes = np.empty_like(image)
        for y in range(81):
            for x in range(103):
                stripes[y, x] = x
        for bad in (stripes, np.zeros_like(image)):
            for pair in ((image, bad), (bad, image)):
                with self.assertRaisesRegex(ValueError, "Rango insuficiente"):
                    register(*pair)

    def test_rejects_invalid_arguments(self):
        image = texture()
        for shape in ((81, 103, 3), (31, 40), (40, 513)):
            plane = np.zeros(shape, dtype=np.uint8)
            with self.assertRaises(ValueError):
                register(plane, plane)
        with self.assertRaises(TypeError):
            register(image, np.zeros(image.shape))
        with self.assertRaises(ValueError):
            register(image, image[:-1])
        with self.assertRaises(ValueError):
            register(image, image, "otro")
        for limit in (0, 101):
            with self.assertRaises(ValueError):
                register(image, image, iterations=limit)
        with self.assertRaises(TypeError):
            register(image, image, iterations=True)

    def test_cancellation_during_calculation(self):
        image = texture()
        calls = 0

        def cancelled():
            nonlocal calls
            calls += 1
            return calls == 100

        with self.assertRaises(CancelledError):
            register(image, image, cancelled=cancelled)
