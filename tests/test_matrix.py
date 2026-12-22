"""Controles escalares con coordenadas de píxeles conocidas."""

import math
import unittest

from image_processing.operations.matrix import (
    IDENTITY, affine, inverse, matrix, multiply, project,
)


class MatrixTests(unittest.TestCase):
    def test_matrix_preserves_scale_and_copies_rows(self):
        rows = [[2, 0, 0], [0, 2, 0], [0, 0, 2]]
        h = matrix(rows)
        rows[0][0] = 10
        self.assertEqual(h[0], (2.0, 0.0, 0.0))
        self.assertIsInstance(h[0][0], float)

    def test_invalid_matrix(self):
        for rows in ((), IDENTITY[:2], (*IDENTITY, IDENTITY[0]),
                     (*IDENTITY[:2], (0, 1)), (*IDENTITY[:2], (1, 2, math.inf))):
            with self.subTest(rows=rows), self.assertRaises(ValueError):
                matrix(rows)
        for value in (True, "1", None):
            with self.subTest(value=value), self.assertRaises(TypeError):
                matrix((*IDENTITY[:2], (0, 0, value)))

    def test_homogeneous_scale_and_inverse(self):
        rows = ((2, 1, 3), (-1, 4, 2), (0.5, 0, 1))
        for k in (1, -1e-200, 1e200):
            with self.subTest(k=k):
                h = matrix([[k * x for x in row] for row in rows])
                u, v = project(h, 2, 1)
                self.assertAlmostEqual(u, 4)
                self.assertAlmostEqual(v, 2)
                back = inverse(h)
                for actual, expected in zip(multiply(back, h), IDENTITY):
                    for x, y in zip(actual, expected):
                        self.assertAlmostEqual(x, y, delta=1e-9)

    def test_horizon_and_overflow(self):
        h = matrix((*IDENTITY[:2], (1, 0, -1)))
        self.assertIsNone(project(h, 1, 2))
        self.assertIsNone(project(h, 1 + 1e-14, 2))
        self.assertEqual(project(h, 2, 3), (2, 3))
        self.assertIsNone(project(matrix((*IDENTITY[:2], (0, 0, 1e-310))), 1, 0))

    def test_singular(self):
        for h in (((0, 0, 0),) * 3, ((1, 2, 3), (2, 4, 6), (4, 2, 1)),
                  ((1, 1, 0), (1, 1 + 1e-14, 0), IDENTITY[2])):
            with self.subTest(h=h), self.assertRaises(ValueError):
                inverse(h)

    def test_quarter_turns_about_half_pixel_center(self):
        for angle, target in ((90, (3, 0)), (-90, (0, 3)), (180, (3, 3)),
                              (360, (0, 0)), (450, (3, 0))):
            with self.subTest(angle=angle):
                h = affine(4, 4, angle=angle)
                self.assertEqual(project(h, 0, 0), target)
                self.assertEqual(project(inverse(h), *target), (0, 0))
        self.assertEqual(project(affine(5, 3, angle=90), 3, 1), (2, 2))

    def test_composition_order(self):
        h = affine(5, 3, shear_x=45, sx=2, sy=3, angle=90, tx=5, ty=-2,
                   centered=False)
        # (1,2) → (3,2) → (6,6) → (−6,6) → (−1,4)
        u, v = project(h, 1, 2)
        self.assertAlmostEqual(u, -1)
        self.assertAlmostEqual(v, 4)

    def test_invalid_affine(self):
        for options in (dict(sx=0), dict(sy=0), dict(shear_y=270),
                        dict(shear_x=45, shear_y=45, angle=45), dict(tx=math.nan)):
            with self.subTest(options=options), self.assertRaises(ValueError):
                affine(3, 2, **options)
        with self.assertRaises(ValueError):
            affine(0, 1)
        with self.assertRaises(TypeError):
            affine(1, 1, angle=True)
