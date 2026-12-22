"""Referencias pequeñas para los cuatro patrones del laboratorio."""

import unittest

import numpy as np

from image_processing.adapters.patterns import generate_pattern
from image_processing.core.image import validate_image


class PatternTests(unittest.TestCase):
    def test_impulse_center_and_background(self):
        for width, height in ((5, 5), (4, 2)):
            expected = np.zeros((height, width), dtype=np.uint8)
            expected[height // 2, width // 2] = 180
            np.testing.assert_array_equal(generate_pattern("impulse", width, height), expected)

    def test_horizontal_ramp_rounds_half_up(self):
        row = [0, 64, 128, 191, 255]
        np.testing.assert_array_equal(generate_pattern("ramp", 5, 2), [row, row])

    def test_checkerboard_origin_and_square_size(self):
        np.testing.assert_array_equal(
            generate_pattern("checkerboard", 3, 2), [[0, 255, 0], [255, 0, 255]]
        )
        image = generate_pattern("checkerboard", 24, 16)
        np.testing.assert_array_equal(
            image[:3, :3], [[0, 0, 255], [0, 0, 255], [255, 255, 0]]
        )

    def test_vertical_bars_and_uneven_width(self):
        red, green, blue = [255, 0, 0], [0, 255, 0], [0, 0, 255]
        row = [red, red, green, green, blue]
        np.testing.assert_array_equal(generate_pattern("bars", 5, 2), [row, row])

    def test_single_pixel_and_maximum_sides(self):
        for kind, pixel in (
            ("impulse", 180), ("ramp", 0), ("checkerboard", 0), ("bars", [255, 0, 0])
        ):
            with self.subTest(kind=kind):
                image = generate_pattern(kind, 1, 1)
                validate_image(image)
                np.testing.assert_array_equal(image, [[pixel]])
                for width, height in ((1024, 1), (1, 1024)):
                    image = generate_pattern(kind, width, height)
                    validate_image(image)
                    self.assertEqual(image.shape[:2], (height, width))

    def test_invalid_requests(self):
        with self.assertRaises(ValueError):
            generate_pattern("unknown", 1, 1)
        with self.assertRaises(TypeError):
            generate_pattern(None, 1, 1)
        for invalid in (0, -1, 1025, True, 1.0, "1"):
            error = ValueError if type(invalid) is int else TypeError
            with self.subTest(invalid=invalid):
                with self.assertRaises(error):
                    generate_pattern("bars", invalid, 1)
                with self.assertRaises(error):
                    generate_pattern("bars", 1, invalid)
