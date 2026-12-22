"""Controles del giro, la suma con signo y el muestreo de núcleos 2D."""

from concurrent.futures import CancelledError
from dataclasses import FrozenInstanceError
import unittest

import numpy as np

from image_processing.operations.convolution import Kernel, apply_kernel, pixel_terms
from image_processing.operations.detail import Term
from image_processing.operations.neighborhood import filter_image


class ConvolutionTests(unittest.TestCase):
    def test_asymmetric_impulse(self):
        image = np.zeros((3, 3), dtype=np.uint8)
        image[1, 1] = 1
        kernel = Kernel(((1, 2, 3), (4, 5, 6), (7, 8, 9)))
        rotated = ((9, 8, 7), (6, 5, 4), (3, 2, 1))
        self.assertEqual(kernel.effective("convolution"), rotated)
        self.assertEqual(kernel.effective("correlation"), kernel.weights)
        for operation, expected in (("convolution", kernel.weights), ("correlation", rotated)):
            result = apply_kernel(image, kernel, operation, "zero")
            np.testing.assert_array_equal(result, expected)

    def test_signed_rounding_offset_and_clipping(self):
        kernel = Kernel(((-1,),), 2, 128)
        self.assertEqual([kernel.rounded(t) for t in (-3, -1, 1, 3)], [127, 128, 129, 130])
        self.assertEqual(kernel.rounded(-999), -371)
        self.assertEqual(kernel.quantize(-999), 0)
        self.assertEqual(kernel.quantize(999), 255)
        image = np.array([[[1, 3, 255]]], dtype=np.uint8)
        result = apply_kernel(image, kernel, "convolution", "reflect")
        np.testing.assert_array_equal(result, [[[128, 127, 1]]])

    def test_inspection(self):
        image = np.array([[[1, 2, 30], [4, 5, 10]]], dtype=np.uint8)
        kernel = Kernel(((0, 0, 0), (-1, 0, 1), (0, 0, 0)), 2, 128)
        for operation, sign in (("correlation", 1), ("convolution", -1)):
            for border, left in (("zero", None), ("reflect", 1), ("replicate", 0)):
                terms = pixel_terms(image, 0, 0, kernel, operation, border, 2)
                source = None if left is None else (left, 0)
                value = {None: 0, 1: 10, 0: 30}[left]
                self.assertEqual(terms[1][0], Term(source, value, -sign))
                self.assertEqual(terms[1][2], Term((1, 0), 10, sign))
                total = sum(term.product for row in terms for term in row)
                self.assertEqual(total, sign * (10 - value))
                result = apply_kernel(image, kernel, operation, border)
                self.assertEqual(kernel.quantize(total), result[0, 0, 2])

    def test_separable_equivalence_and_stride(self):
        data = np.empty((4, 7, 3), dtype=np.uint8)
        for i in range(data.size):
            data.flat[i] = i * 31 % 256
        mean = Kernel(((1, 1, 1),) * 3, 9)
        binomial = Kernel(((1, 2, 1), (2, 4, 2), (1, 2, 1)), 16)
        for image in (data[::-1, :, ::-1], data[:, ::-1, 0]):
            image.flags.writeable = False
            for kind, kernel in (("mean", mean), ("binomial", binomial)):
                for border in ("zero", "reflect", "replicate"):
                    expected = filter_image(image, kind, 3, border)
                    for step in (1, 2, 10):
                        result = apply_kernel(image, kernel, "convolution", border, stride=step)
                        self.assertEqual(result.dtype, np.uint8)
                        self.assertFalse(np.shares_memory(image, result))
                        np.testing.assert_array_equal(result, expected[::step, ::step])

    def test_large_window_singleton(self):
        kernel = Kernel(((999,) * 15,) * 15, 99999, -255)
        image = np.array([[255]], dtype=np.uint8)
        for border, expected in (("zero", 0), ("reflect", 255), ("replicate", 255)):
            result = apply_kernel(image, kernel, "correlation", border)
            self.assertEqual(result[0, 0], expected)

    def test_kernel_validation(self):
        valid = ((1,),)
        kernel = Kernel(valid)
        with self.assertRaises(FrozenInstanceError):
            kernel.offset = 1
        for weights in ((), ((1, 2),), ((1, 2),) * 2, ((0,) * 17,) * 17, ((1000,),), ((-1000,),)):
            with self.assertRaises(ValueError):
                Kernel(weights)
        for weights in ([(1,)], ([1],), ((True,),), ((1.0,),), ((np.int64(1),),)):
            with self.assertRaises(TypeError):
                Kernel(weights)
        for divisor, offset in ((0, 0), (100000, 0), (1, -256), (1, 256)):
            with self.assertRaises(ValueError):
                Kernel(valid, divisor, offset)
        for divisor, offset in ((True, 0), (1, False), (1.0, 0), (1, 1.0)):
            with self.assertRaises(TypeError):
                Kernel(valid, divisor, offset)

    def test_operation_validation(self):
        image = np.array([[0]], dtype=np.uint8)
        kernel = Kernel(((1,),))
        for operation, border, step in (("x", "zero", 1), ("correlation", "x", 1),
                                        ("convolution", "zero", 0)):
            with self.assertRaises(ValueError):
                apply_kernel(image, kernel, operation, border, stride=step)
        with self.assertRaises(TypeError):
            apply_kernel(image, kernel, "correlation", "zero", stride=True)
        with self.assertRaises(TypeError):
            apply_kernel(image, ((1,),), "correlation", "zero")
        for x, y, channel in ((-1, 0, 0), (0, 1, 0), (0, 0, 1)):
            with self.assertRaises(ValueError):
                pixel_terms(image, x, y, kernel, "correlation", "zero", channel)

    def test_blocks_and_cancellation(self):
        image = np.zeros((1, 513), dtype=np.uint8)
        image[0, 512] = 123
        args = (image, Kernel(((1,),)), "convolution", "zero")
        np.testing.assert_array_equal(apply_kernel(*args), image)
        checks = iter((False, False, True))
        with self.assertRaises(CancelledError):
            apply_kernel(*args, cancelled=lambda: next(checks))
