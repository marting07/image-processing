"""Etapa 1B. De las tripletas RGB a los operadores sobre un plano."""

import unittest

import numpy as np

from image_processing.operations.color import compose_rgb, extract_channel, to_grayscale
from image_processing.operations.neighborhood import filter_image
from image_processing.operations.point import linear_range, sigmoid


class RepresentationTests(unittest.TestCase):
    def test_rgb_round_trip_and_equal_gray_for_distinct_colors(self):
        rgb = np.array(
            [
                [[255, 0, 0], [30, 90, 135], [0, 0, 0]],
                [[127, 127, 127], [128, 128, 128], [255, 255, 255]],
            ],
            dtype=np.uint8,
        )
        original = rgb.copy()
        red, green, blue = (extract_channel(rgb, i) for i in range(3))
        np.testing.assert_array_equal(red, [[255, 30, 0], [127, 128, 255]])
        np.testing.assert_array_equal(green, [[0, 90, 0], [127, 128, 255]])
        np.testing.assert_array_equal(blue, [[0, 135, 0], [127, 128, 255]])

        rebuilt = compose_rgb(red, green, blue)
        np.testing.assert_array_equal(rebuilt, original)
        gray = to_grayscale(rebuilt)
        np.testing.assert_array_equal(gray, [[85, 85, 0], [127, 128, 255]])
        np.testing.assert_array_equal(rebuilt, original)
        np.testing.assert_array_equal(rgb, original)

    def test_range_and_sigmoid_on_the_same_gray_levels(self):
        gray = np.array([[85, 85, 0], [127, 128, 255]], dtype=np.uint8)
        original = gray.copy()
        scaled = linear_range(gray)
        np.testing.assert_array_equal(scaled, [[23, 23, 10], [30, 30, 50]])
        # 127 y 128 flanquean el punto medio continuo 127,5.
        curve = sigmoid(gray, 10)
        np.testing.assert_array_equal(curve, [[9, 9, 0], [125, 130, 255]])
        np.testing.assert_array_equal(sigmoid(gray, 0), 128)
        np.testing.assert_array_equal(gray, original)

    def test_point_and_window_support_and_order_on_one_impulse(self):
        impulse = np.zeros((5, 5), dtype=np.uint8)
        impulse[2, 2] = 180
        original = impulse.copy()

        point = sigmoid(impulse, 10)
        expected_point = np.zeros((5, 5), dtype=np.uint8)
        expected_point[2, 2] = 251
        np.testing.assert_array_equal(point, expected_point)

        window = filter_image(impulse, "mean", 3, "zero")
        expected_window = np.zeros((5, 5), dtype=np.uint8)
        expected_window[1:4, 1:4] = 20
        np.testing.assert_array_equal(window, expected_window)

        # La media de la sigmoide difiere de la sigmoide de la media.
        expected_chain = np.zeros((5, 5), dtype=np.uint8)
        expected_chain[1:4, 1:4] = 28
        np.testing.assert_array_equal(filter_image(point, "mean", 3, "zero"), expected_chain)
        np.testing.assert_array_equal(sigmoid(window, 10), 0)
        np.testing.assert_array_equal(impulse, original)
