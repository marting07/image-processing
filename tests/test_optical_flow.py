"""Comprobaciones de flujo local con traslaciones y texturas conocidas."""

import unittest
from concurrent.futures import CancelledError
from math import hypot, sin, cos

import numpy as np

from image_processing.operations.optical_flow import Step, lucas_kanade


def texture(x, y):
    return round(128 + 50 * sin(x / 4) + 45 * cos(y / 5) + 25 * sin((x + y) / 3))


def frame(motion=lambda x, y: (x, y)):
    image = np.empty((96, 112), dtype=np.uint8)
    for y in range(96):
        for x in range(112):
            image[y, x] = texture(*motion(x, y))
    return image


class OpticalFlowTests(unittest.TestCase):
    def test_quadratic_patch_and_exact_normal_equations(self):
        first = np.zeros((32, 32), dtype=np.uint8)
        second = first.copy()
        for y in range(-4, 5):
            for x in range(-4, 5):
                first[16 + y, 16 + x] = x*x + y*y
                second[16 + y, 16 + x] = (x-1)**2 + (y+1)**2
        vector, = lucas_kanade(first, second, size=5, levels=1)
        self.assertEqual(vector.history[0], Step(0, 1, 0, 0, 200, 0, 200, 200, -200, 1, -1))
        self.assertEqual((vector.status, vector.eigen, vector.rmse), ("ok", 8, 0))
        self.assertEqual((vector.u, vector.v), (1, -1))
        failed, = lucas_kanade(first, second, size=5, levels=1, iterations=1)
        self.assertEqual((failed.status, failed.u, failed.v), ("unsteady", 0, 0))

    def test_centered_identity_on_readonly_view(self):
        image = frame()[:65, ::-1]
        image.flags.writeable = False
        vectors = lucas_kanade(image, image, levels=4)
        self.assertEqual([(p.x, p.y) for p in vectors],
                         [(x, y) for y in (16, 32, 48) for x in range(8, 105, 16)])
        for p in vectors:
            self.assertEqual((p.status, p.u, p.v, p.rmse), ("ok", 0, 0, 0))
        self.assertEqual([s.level for s in vectors[0].history], [0])

    def test_translation_and_scale(self):
        vectors = lucas_kanade(frame(), frame(lambda x, y: (x-4, y+3)))
        good = [p for p in vectors if p.status == "ok"]
        self.assertEqual(len(good), 30)  # Los cinco centros en x = 104 salen del soporte.
        self.assertTrue(all(p.x != 104 for p in good))
        for p in good:
            self.assertLess(hypot(p.u - 4, p.v + 3), 0.1)
        center = next(p for p in good if (p.x, p.y) == (56, 48))
        self.assertEqual({s.level for s in center.history}, {2, 1, 0})
        for a, b in zip(center.history, center.history[1:]):
            factor = 2 if b.level != a.level else 1
            self.assertEqual((b.u, b.v), (factor * (a.u + a.du), factor * (a.v + a.dv)))

    def test_fractional_displacement_and_opposing_motions(self):
        first = frame()
        split = frame(lambda x, y: (x - 2 if x < 56 else x + 2, y))
        fractional = frame(lambda x, y: (x - 0.5, y + 0.75))
        for image in (split, fractional):
            field = lucas_kanade(first, image, levels=1)
            # Ventanas lejos de la discontinuidad de movimiento.
            probes = [p for p in field if p.x in (24, 88)]
            self.assertEqual(len(probes), 10)
            for p in probes:
                u, v = (0.5, -0.75) if image is fractional else (2 if p.x < 56 else -2, 0)
                self.assertEqual(p.status, "ok")
                self.assertLess(hypot(p.u - u, p.v - v), 0.06)

    def test_small_rotation(self):
        c, s = cos(0.02), sin(0.02)
        second = frame(lambda x, y: (56+c*(x-56)+s*(y-48), 48-s*(x-56)+c*(y-48)))
        good = [p for p in lucas_kanade(frame(), second) if p.status == "ok"]
        self.assertGreater(len(good), 25)
        for p in good:
            u = (c-1)*(p.x-56) - s*(p.y-48)
            v = s*(p.x-56) + (c-1)*(p.y-48)
            self.assertLess(hypot(p.u-u, p.v-v), 0.3)

    def test_border_and_aperture(self):
        vectors = lucas_kanade(frame(), frame(lambda x, y: (x-4, y)), step=16)
        self.assertTrue(any(p.status == "border" and p.x == 104 for p in vectors))
        first = np.zeros((32, 32), dtype=np.uint8)
        for value in (0, 255):
            first[:, 16:] = value
            p, = lucas_kanade(first, first)
            self.assertEqual((p.status, p.eigen, p.history), ("texture", 0, ()))

    def test_parameters_and_cancellation(self):
        a = frame()
        for options in (dict(size=6), dict(size=23), dict(step=7), dict(step=65),
                        dict(levels=True), dict(levels=5), dict(iterations=0),
                        dict(iterations=31)):
            with self.assertRaises(ValueError):
                lucas_kanade(a, a, **options)
        for bad in (a[:31], np.zeros((513, 32), np.uint8), np.zeros((32, 32, 3), np.uint8)):
            with self.assertRaises(ValueError):
                lucas_kanade(bad, bad)
        with self.assertRaises(ValueError):
            lucas_kanade(a, a[1:])
        with self.assertRaises(TypeError):
            lucas_kanade(a, a.astype(float))
        checks = iter([False, True])
        with self.assertRaises(CancelledError):
            lucas_kanade(a, a, levels=1, cancelled=lambda: next(checks))
