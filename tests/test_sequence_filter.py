import unittest

from image_processing.operations.sequence_filter import (
    convolve, correlate, indices, maxima, reconstruct, terms,
)


class SequenceFilterTests(unittest.TestCase):
    def test_complex_correlation(self):
        x, h = (1+2j, 3-1j), (2j, 1)
        self.assertEqual(indices(2, 2, "correlation"), range(-1, 2))
        self.assertEqual(correlate(x, h), (1+2j, 7-3j, -2-6j))
        left, right = terms(x, h, -1, "correlation")
        self.assertEqual(left, (0, -1, None, 0, -2j, 0))
        self.assertEqual(right, (1, 0, 0, 1+2j, 1, 1+2j))
        self.assertEqual(convolve(x, h), (-4+2j, 3+8j, 3-1j))

    def test_correlation_symmetry(self):
        x, h = (1+2j, 3-1j), (2j, 1, -2)
        reverse = correlate(h, x)
        self.assertNotEqual(reverse, correlate(x, h))
        self.assertEqual(correlate(x, h), tuple(z.conjugate() for z in reversed(reverse)))
        self.assertEqual(correlate(x, x), (1+7j, 15, 1-7j))
        self.assertEqual(correlate((1, 3), (1, 3)), (3, 10, 3))

    def test_correlation_shifts(self):
        x, h = (0, 1, 2, 0), (1, 2)
        # Dos ceros de margen permiten desplazar sin perder ninguna muestra.
        base = correlate(x, h)
        self.assertEqual(base, (0, 2, 5, 2, 0))
        for a, b in ((2, 0), (0, 2), (2, 2)):
            moved = correlate((0,) * a + x, (0,) * b + h)
            axis = indices(len(x) + a, len(h) + b, "correlation")
            self.assertEqual(maxima(moved, axis.start), (1 + a - b,))
            for n, score in zip(axis, moved, strict=True):
                i = n - a + b + 1
                self.assertEqual(score, base[i] if 0 <= i < len(base) else 0)

    def test_correlation_linearity(self):
        x, y, h = (1, 3), (4, 2), (2j, 1)
        combined = tuple(2j * a - b for a, b in zip(x, y))
        a, b = correlate(x, h), correlate(y, h)
        self.assertEqual(correlate(combined, h), tuple(2j*u-v for u, v in zip(a, b)))
        a, b = correlate(h, x), correlate(h, y)
        self.assertEqual(correlate(h, combined), tuple(-2j*u-v for u, v in zip(a, b)))

    def test_ramp_repetitions(self):
        h = (0, 1, 2, 3, 4)
        x = h * 5
        r = correlate(x, h)
        self.assertEqual(maxima(r, -4), (0, 5, 10, 15, 20))
        self.assertEqual(correlate(x, h, "periodic"), (30, 20, 15, 15, 20) * 5)
        self.assertEqual(correlate(x, h, "same"), r[4:])
        amplified = correlate(x + (0, 2, 4, 6, 8), h)
        self.assertEqual(maxima(amplified, -4), (25,))
        self.assertEqual(amplified[25 + 4], 60)
        self.assertEqual(maxima((-3, -2, -2), -2), (-1, 0))

    def test_impulse_reconstruction(self):
        for x in ((0,), (-2, 0, 3.25), (2j, 1, -4j, 0, 7)):
            self.assertEqual(reconstruct(x), x)
            self.assertEqual(convolve(x, (1,)), x)

    def test_support_and_products(self):
        x, h = (1, 2, 3), (2, -1)
        self.assertEqual(convolve(x, h), (2, 3, 4, -3))
        self.assertEqual(convolve(x, h, "same"), (2, 3, 4))
        self.assertEqual(convolve(x, h, "periodic"), (-1, 3, 4))
        self.assertEqual(terms(x, h, 0, "convolution", "periodic")[1],
                         (1, -1, 2, 3, -1, -3))
        self.assertEqual(correlate(x, h), (-1, 0, 1, 6))
        self.assertEqual(correlate(x, h, "periodic"), (0, 1, 5))
        self.assertEqual(convolve((1, 2), (1, 2, 3, 4), "periodic"), (16, 14))
        for method, operation in (("convolution", convolve), ("correlation", correlate)):
            for mode in ("full", "same", "periodic"):
                axis = indices(len(x), len(h), method, mode)
                for n, value in zip(axis, operation(x, h, mode), strict=True):
                    row = terms(x, h, n, method, mode)
                    self.assertEqual(value, sum(t.product for t in row))

    def test_convolution_properties(self):
        x, h, g = (200, -2, 3), (2, 1), (1, -1)
        y = convolve(x, h)
        self.assertEqual(y, (400, 196, 4, 3))
        self.assertEqual(y, convolve(h, x))
        self.assertEqual(convolve(y, g), (400, -204, -192, -1, -3))
        self.assertEqual(convolve(y, g), convolve(x, convolve(h, g)))
        self.assertEqual(convolve((0, 0) + x, h), (0, 0) + y)
        for a, b in ((1, 1), (2, -3)):
            combined = tuple(a*u + b*v for u, v in zip(h, g))
            expected = tuple(a*u + b*v for u, v in zip(y, convolve(x, g)))
            self.assertEqual(convolve(x, combined), expected)
        self.assertNotEqual(convolve(x, h, "same"), convolve(h, x, "same"))

    def test_invalid_inputs(self):
        for values in ((), (float("inf"),), (complex(1, float("nan")),)):
            with self.assertRaises(ValueError):
                convolve(values, (1,))
            with self.assertRaises(ValueError):
                correlate((1,), values)
        with self.assertRaises(ValueError):
            convolve((1e308,), (2,))
        with self.assertRaises(TypeError):
            maxima((1j,))
        with self.assertRaises(TypeError):
            correlate((True,), (1,))
        with self.assertRaises(ValueError):
            terms((1,), (1,), -1, "convolution")
        with self.assertRaises(TypeError):
            terms((1,), (1,), 0.5, "correlation")
        for args in ((1, 1, "bad"), (1, 1, "convolution", "bad"), (0, 1, "correlation")):
            with self.assertRaises(ValueError):
                indices(*args)
