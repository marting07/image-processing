"""Controles del paso afín y de la detección de rango."""

import unittest

from image_processing.operations.normal_equations import solve


def diagonal(values):
    return [[v if i == j else 0 for j in range(6)] for i, v in enumerate(values)]


class NormalEquationsTests(unittest.TestCase):
    def test_coupled_system_with_and_without_damping(self):
        matrix = diagonal([4, 9, 1, 1, 1, 1])
        matrix[0][1] = matrix[1][0] = 2
        original = [row.copy() for row in matrix]
        for damping, gradient in (
            (0, [-6, 5, 0, -1, 2, -3]),
            (1, [-14, 14, 0, -2, 4, -6]),
        ):
            with self.subTest(damping=damping):
                before = gradient.copy()
                result = solve(matrix, gradient, damping)
                self.assertEqual(matrix, original)
                self.assertEqual(gradient, before)
                self.assertIsInstance(result, tuple)
                for x, expected in zip(result, (2, -1, 0, 1, -2, 3), strict=True):
                    self.assertAlmostEqual(x, expected, delta=1e-9)

    def test_independent_parameter_scales(self):
        values = (1e-200, 1e-20, 1, 2, 1e20, 1e200)
        matrix = tuple(map(tuple, diagonal(values)))
        for x in solve(matrix, values):
            self.assertAlmostEqual(x, -1, delta=1e-9)

    def test_damping_cannot_restore_rank(self):
        matrix = diagonal([1] * 6)
        for coupling in (1, 1 - 1e-14, 2):
            matrix[1][0] = matrix[0][1] = coupling
            with self.subTest(coupling=coupling), self.assertRaisesRegex(ValueError, "Rango"):
                solve(matrix, [0] * 6, 10)
        with self.assertRaisesRegex(ValueError, "Rango"):
            solve(diagonal([0] * 6), [0] * 6, 1)

    def test_shape_symmetry_and_finiteness(self):
        matrix = diagonal([1] * 6)
        gradient = [1] * 6
        for h, g, damping in (
            (matrix[:-1], gradient, 0),
            (matrix[:-1] + [[1]], gradient, 0),
            (matrix, gradient[:-1], 0),
            (matrix, gradient, -1),
            (matrix, gradient, float("inf")),
            (matrix, [float("nan")] * 6, 0),
            (diagonal([float("inf")] * 6), gradient, 0),
            (diagonal([1e-300] * 6), [1e100] * 6, 0),
        ):
            with self.subTest(h=h, g=g, damping=damping), self.assertRaises(ValueError):
                solve(h, g, damping)
        matrix[0][1] = 0.1
        with self.assertRaisesRegex(ValueError, "simétrica"):
            solve(matrix, gradient)
        with self.assertRaises(TypeError):
            solve(matrix, gradient, True)
