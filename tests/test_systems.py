"""Controles del capítulo 3. Cada ensayo usa una ventana sintética."""

from functools import partial
import math
import unittest

from image_processing.operations.systems import (
    accumulate, apply_matrix, clip, commutes, difference, gain, geometric_sum,
    moving_sum, recurrence, shift, shift_paths, threshold,
)


X = (2, 5, 1)
DELTA = ((1, 0, 0), (-1, 1, 0), (0, -1, 1))
REPEAT = ((1, 0, 0), (1, 0, 0), (1, 0, 0))


def combine(x, y, a=1, b=1):
    return tuple(a * u + b * v for u, v in zip(x, y, strict=True))


class SystemsTests(unittest.TestCase):
    def test_connections(self):
        self.assertEqual(accumulate(X), (2, 7, 8))
        self.assertEqual(difference(accumulate(X)), X)
        self.assertEqual(combine(gain(X, 2), difference(X)), (6, 13, -2))
        self.assertEqual(accumulate((1, 5, 1))[1], 6)

    def test_inverse(self):
        self.assertEqual(gain(gain(X, -2), -0.5), X)
        for operator in (partial(clip, low=0, high=255), partial(gain, factor=0)):
            self.assertEqual(operator((260,)), operator((300,)))
        self.assertEqual(clip((-2, 40, 260), 0, 255), (0, 40, 255))

    def test_causality(self):
        other = (2, 5, 9)
        for operator in (shift, accumulate, difference, recurrence):
            self.assertEqual(operator(X)[:2], operator(other)[:2])
        self.assertEqual(shift(X, -1), (5, 1, 0))
        self.assertEqual(shift(other, -1), (5, 9, 0))

    def test_bounds(self):
        for size in (1, 8, 64):
            self.assertEqual(accumulate((1,) * size)[-1], size)
            alternating = (3, -3) * size
            self.assertEqual(max(map(abs, difference(alternating))), 6)
            self.assertLessEqual(max(map(abs, recurrence(alternating))), 4)
        fib = [1, 2]
        for _ in range(4):
            fib.append(fib[-1] + fib[-2])
        self.assertEqual(fib, [1, 2, 3, 5, 8, 13])
        squares = accumulate(tuple(1 / k**2 for k in range(1, 65)))
        self.assertLess(squares[-1], 2)
        self.assertAlmostEqual(squares[-1] - squares[-2], 1 / 64**2, delta=1e-9)

    def test_shift(self):
        def sine(x):
            return tuple(math.sin(value) for value in x)

        for delay in (-4, -1, 0, 1, 4):
            before, after = shift_paths(sine, X, delay)
            self.assertEqual(before, after)
        self.assertEqual(shift(X), (0, 2, 5))
        self.assertEqual(shift(X, 3), (0, 0, 0))
        self.assertEqual(shift_paths(lambda x: threshold(x, 0), X),
                         ((1, 1, 1), (0, 1, 1)))

    def test_superposition(self):
        y = (3, -1, 0)
        mixed = combine(X, y, 2, -1)
        self.assertEqual(difference(mixed), (1, 10, -9))
        self.assertEqual(difference(mixed), combine(difference(X), difference(y), 2, -1))
        u = (2,)
        self.assertEqual(threshold(combine(u, u), 3), (1,))
        self.assertEqual(combine(threshold(u, 3), threshold(u, 3)), (0,))
        self.assertEqual(threshold((3,), 3), (1,))

        def affine(x):
            return tuple(v * 2 + 1 for v in x)

        self.assertEqual(affine(combine(u, u)), (9,))
        self.assertEqual(combine(affine(u), affine(u)), (10,))

    def test_four_cases(self):
        y = (1, -1, 4)
        for operator in (difference, moving_sum, recurrence, partial(apply_matrix, REPEAT)):
            with self.subTest(operator=operator):
                self.assertEqual(operator(combine(X, y, 2, -1)),
                                 combine(operator(X), operator(y), 2, -1))
                before, after = shift_paths(operator, X)
                self.assertEqual(before == after, operator in (difference, moving_sum, recurrence))

    def test_difference(self):
        self.assertEqual(difference(X), (2, 3, -4))
        self.assertEqual(shift_paths(difference, X), ((0, 2, 3), (0, 2, 3)))
        self.assertEqual(shift_paths(difference, X, -1), ((5, -4, -1), (3, -4, 0)))
        self.assertEqual(difference((7,)), (7,))

    def test_lower_limit(self):
        self.assertEqual(moving_sum(X), (2, 7, 6))
        self.assertEqual(moving_sum(X, 0), X)
        self.assertEqual(moving_sum(X, 10), accumulate(X))
        self.assertEqual(shift_paths(moving_sum, X), ((0, 2, 7), (0, 2, 7)))
        self.assertEqual(shift_paths(accumulate, X), ((0, 2, 7), (0, 2, 7)))
        fixed = partial(accumulate, start=1)
        self.assertEqual(shift_paths(fixed, X), ((0, 2, 7), (0, 0, 5)))
        self.assertEqual(accumulate(X, 3), (0, 0, 0))

    def test_recurrence(self):
        for initial in (0, 4, -0.1):
            x = (0.1, 2.7, -1.3, 0, 1)
            for actual, expected in zip(recurrence(x, initial), geometric_sum(x, initial), strict=True):
                self.assertAlmostEqual(actual, expected, delta=1e-9)
        self.assertEqual(recurrence((1, 0, 0, 0)), (1, 1/4, 1/16, 1/64))
        self.assertEqual(recurrence((0, 1, 0, 0)), (0, 1, 1/4, 1/16))
        loaded = partial(recurrence, initial=4)
        self.assertEqual(loaded((0, 0)), (1, 0.25))
        self.assertEqual(shift_paths(loaded, (0, 0)), ((1, 0.25), (0, 1)))

    def test_commutation(self):
        self.assertTrue(commutes(DELTA))
        self.assertFalse(commutes(REPEAT))
        self.assertEqual(shift_paths(partial(apply_matrix, DELTA), X), ((0, 2, 3), (0, 2, 3)))
        self.assertEqual(shift_paths(partial(apply_matrix, REPEAT), X), ((0, 0, 0), (0, 2, 2)))
        basis = ((1, 0, 0), (0, 1, 0), (0, 0, 1))
        for matrix in (DELTA, REPEAT, basis, tuple(zip(*DELTA))):
            for delay in range(-3, 4):
                operator = partial(apply_matrix, matrix)
                paths = (shift_paths(operator, e, delay) for e in basis)
                self.assertEqual(commutes(matrix, delay), all(a == b for a, b in paths))

    def test_invalid_inputs(self):
        for operator, args in (
            (difference, ((),)), (shift, ((math.inf,),)), (threshold, (X, math.nan)),
            (gain, ((1e308,), 2)), (recurrence, (X, math.inf)), (clip, (X, 1, 0)),
            (accumulate, (X, -1)), (accumulate, (X, 4)), (moving_sum, (X, -1)),
            (commutes, ((),)), (commutes, (((1, 2),),)), (apply_matrix, (DELTA, (1,))),
            (shift_paths, (lambda x: x[1:], X)),
        ):
            with self.subTest(operator=operator), self.assertRaises(ValueError):
                operator(*args)
        for delay in (0.5, True):
            with self.assertRaises(TypeError):
                shift(X, delay)
