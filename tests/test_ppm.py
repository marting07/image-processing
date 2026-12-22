"""Casos sintéticos de lectura PPM P3 sin dependencias de Qt."""

from concurrent.futures import CancelledError
from io import BytesIO
import unittest
from unittest.mock import patch

import numpy as np

from image_processing.adapters import ppm


class PpmTests(unittest.TestCase):
    def test_six_rgb_triplets(self):
        source = (
            b"P3\n# tres columnas, dos filas\r\n3\t2\n255\n"
            b"255 0 0   0 255 0   0 0 255  # primarios\n"
            b"0 0 0   128 128 128   255 255 255\n"
        )
        image = ppm.read_p3(BytesIO(source), max_pixels=6)
        self.assertEqual(image.dtype, np.uint8)
        np.testing.assert_array_equal(image, [
            [[255, 0, 0], [0, 255, 0], [0, 0, 255]],
            [[0, 0, 0], [128, 128, 128], [255, 255, 255]],
        ])

    def test_whitespace_and_comments_across_blocks(self):
        source = b"P3\r1\v1\f# max\r255\t0001# rojo\n02 3 # fin"
        with patch.object(ppm, "_BLOCK_SIZE", 1):
            image = ppm.read_p3(BytesIO(source), max_pixels=1)
        np.testing.assert_array_equal(image, [[[1, 2, 3]]])

    def test_scale_to_uint8_and_round_half_up(self):
        for values, expected in (
            (b"1 0 1 0", [0, 255, 0]),
            (b"2 0 1 2", [0, 128, 255]),
            (b"10 1 2 3", [26, 51, 77]),
            (b"65535 32767 32768 65535", [127, 128, 255]),
        ):
            with self.subTest(values=values):
                image = ppm.read_p3(BytesIO(b"P3 1 1 " + values), max_pixels=1)
                np.testing.assert_array_equal(image, [[expected]])

    def test_invalid_header_before_allocation(self):
        for header in (
            b"", b"P6 1 1 255", b" P3 1 1 255", b"P31 1 255", b"P3 1 1",
            b"P3 0 1 255", b"P3 1 0 255", b"P3 -1 2 255", b"P3 3 3 255",
            b"P3 1 1 0", b"P3 1 1 65536", b"P3 99999999999999999999 1 1",
        ):
            with self.subTest(header=header), patch.object(ppm.np, "empty") as allocate:
                with self.assertRaises(ValueError):
                    ppm.read_p3(BytesIO(header), max_pixels=6)
                allocate.assert_not_called()

    def test_missing_extra_and_invalid_samples(self):
        for data in (
            b"", b"0 0 # falta azul", b"0 0 0 1", b"0 0 0 P3 1 1 1 1 0 1",
            b"1 0 256", b"-1 0 0", b"+1 0 0", b"1_0 0 0", b"1.0 0 0",
            b"1e1 0 0", b"0 1 \xff", b"0 1 2\x00",
        ):
            with self.subTest(data=data), self.assertRaises(ValueError):
                ppm.read_p3(BytesIO(b"P3 1 1 255 " + data), max_pixels=1)

    def test_token_limit_across_blocks(self):
        source = b"P3 1 1 1 0 0 " + b"0" * 32
        with patch.object(ppm, "_BLOCK_SIZE", 8):
            ppm.read_p3(BytesIO(source), max_pixels=1)
            with self.assertRaisesRegex(ValueError, "32 bytes"):
                ppm.read_p3(BytesIO(source + b"0"), max_pixels=1)

    def test_byte_budget_includes_trailing_comment(self):
        source = b"P3 1 1 1 0 0 0 # comentario"
        with patch.object(ppm, "_MAX_BYTES", len(source)):
            ppm.read_p3(BytesIO(source), max_pixels=1)
            excess = BytesIO(source + b"x" * 100)
            with self.assertRaisesRegex(ValueError, "256 MiB"):
                ppm.read_p3(excess, max_pixels=1)
            self.assertEqual(excess.tell(), len(source) + 1)

    def test_cancel_before_read_and_during_long_comment(self):
        for stop in (0, 2 * 65536):
            source = BytesIO(b"P3 #" + b"x" * 150000)
            with self.subTest(stop=stop), self.assertRaises(CancelledError):
                ppm.read_p3(source, max_pixels=1, cancelled=lambda: source.tell() >= stop)
            self.assertEqual(source.tell(), stop)
