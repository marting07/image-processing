"""Lectura desplazada, ampliación del campo y refinamiento de grueso a fino."""

from concurrent.futures import CancelledError
import unittest

import numpy as np

from image_processing.lab import multiscale_flow as lab
from image_processing.operations.horn_flow import conjugate, build_system, derivatives
from image_processing.operations.multiscale_flow import enlarge, linearize, multiscale, warp_back


OPTIONS = {"alpha": 10, "levels": 3, "warps": 2, "passes": 2, "tolerance": 1e-3, "limit": 400}


class StepTests(unittest.TestCase):
    def test_warp_interpolates_and_marks_the_outside(self):
        rows = [[0., 10., 20.], [30., 40., 50.]]
        flow = [.5, 1, 1] + [-1, 0, 0] + [.5, 0, 0] + [0, 0, .5]
        moved, inside = warp_back(rows, flow)
        # (0, 0) lee en (0,5, 0,5) y el último píxel, en (2, 1,5).
        self.assertEqual(moved, [[20, 20, 20], [30, 40, 50]])
        self.assertEqual(inside, [True, True, False, False, True, False])

    def test_enlarge_hand_example(self):
        self.assertEqual(enlarge([1, 2, 0, -1], (1, 2), (1, 4)), [2, 3, 4, 4, 0, -1, -2, -2])
        # Con lado impar el nivel fino termina en un píxel par.
        self.assertEqual(enlarge([1, 3, 0, 0], (2, 1), (3, 1)), [2, 4, 6, 0, 0, 0])

    def test_linearize_hand_example(self):
        first = [[10. * x for x in range(8)] for _ in range(2)]
        second = [[v - 20 for v in row] for row in first]
        d = linearize(first, second, [1.] * 16 + [0.] * 16)
        self.assertEqual((d.x[3], d.y[3], d.t[3]), (10, 0, -20))
        # La última columna lee fuera del cuadro.
        self.assertEqual((d.x[7], d.t[7], d.x[15]), (0, 0, 0))


class MultiscaleTests(unittest.TestCase):
    def setUp(self):
        generator = np.random.default_rng(5)
        self.first, self.second = generator.integers(0, 256, (2, 12, 10), dtype=np.uint8)

    def test_one_level_and_pass_is_16a(self):
        stage, = multiscale(self.first, self.second, **{**OPTIONS, "levels": 1, "warps": 1})
        system = build_system(derivatives(self.first, self.second, 2), 10)
        run = conjugate(system, [0.] * 240, 1e-3, 400)
        np.testing.assert_allclose(stage.flow, run.values)
        self.assertEqual((stage.level, stage.shape), (0, (12, 10)))

    def test_small_images_use_fewer_levels(self):
        stages = multiscale(self.first, self.second, **OPTIONS)
        self.assertEqual([s.level for s in stages], [0, 0])
        plane = np.zeros((33, 40), dtype=np.uint8)
        stages = multiscale(plane, plane, **OPTIONS)
        self.assertEqual([(s.level, s.shape) for s in stages[1:3]], [(1, (17, 20)), (0, (33, 40))])
        self.assertFalse(any(stages[-1].flow))

    def test_errors_and_cancel(self):
        for name, value in (("levels", 0), ("levels", 5), ("warps", 0), ("alpha", 0), ("passes", -1)):
            with self.assertRaises(ValueError):
                multiscale(self.first, self.second, **{**OPTIONS, name: value})
        with self.assertRaises(ValueError):
            multiscale(self.first, self.second[:-1], **OPTIONS)
        with self.assertRaises(CancelledError):
            multiscale(self.first, self.second, **OPTIONS, cancelled=lambda: True)


class LabTests(unittest.TestCase):
    def test_large_motion_needs_the_pyramid(self):
        image = np.zeros((8, 8), dtype=np.uint8)
        field = lab.prepare(image, "figures", (), 0, (8, -5, 2))
        self.assertEqual(field.plane.shape, (192, 192))
        d = lab.detect(field, 10, 3, 2, 2, 1e-3, 400)
        self.assertEqual([s.level for s in d.stages], [2, 2, 1, 1, 0, 0])
        self.assertLess(d.progress[-1], .06 * d.still)
        self.assertLess(d.progress[-1], d.progress[0])
        single = lab.detect(field, 10, 1, 1, 2, 1e-2, 400)
        self.assertGreater(single.progress[-1], 10 * d.progress[-1])

    def test_real_pair_measures_brightness(self):
        first = np.full((40, 40), 60, dtype=np.uint8)
        first[12:28, 10:26] = 180
        second = np.full((40, 40), 60, dtype=np.uint8)
        second[12:28, 13:29] = 180
        field = lab.prepare(first, "frames", (first, second), 0, (0, 0, 0))
        d = lab.detect(field, 10, 2, 2, 1, 1e-3, 400)
        self.assertEqual(d.progress[:2], (None, None))
        self.assertLess(d.progress[-1], .5 * d.still)
        u, v = d.flow[20 * 40 + 18]
        self.assertAlmostEqual(u, 3, delta=.3)
        self.assertAlmostEqual(v, 0, delta=.1)
        with self.assertRaises(ValueError):
            lab.prepare(first, "otra", (), 0, (0, 0, 0))


if __name__ == "__main__":
    unittest.main()
