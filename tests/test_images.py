"""Pruebas de carga local y copia para la interfaz."""

from math import prod
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from zlib import crc32

import numpy as np
from PyQt6.QtGui import QImage

from image_processing.adapters.images import read_image, to_qimage


def _chunk(name: bytes, data: bytes) -> bytes:
    payload = name + data
    return len(data).to_bytes(4, "big") + payload + crc32(payload).to_bytes(4, "big")


class ImageAdapterTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / "prueba.png"

    def save(self, fmt=QImage.Format.Format_RGB888, codec="PNG"):
        image = QImage(3, 2, fmt)
        image.fill(0)
        self.assertTrue(image.save(str(self.path), codec))

    def read(self):
        return read_image(str(self.path))

    def test_png_round_trip_odd_width_and_noncontiguous_rows(self):
        for shape in ((2, 6), (2, 6, 3)):
            with self.subTest(shape=shape):
                image = np.arange(prod(shape), dtype=np.uint8).reshape(shape)
                view = image[::-1, ::2]
                expected = view.copy()
                view.flags.writeable = False
                displayed = to_qimage(view)
                image.fill(255)
                self.assertTrue(displayed.save(str(self.path)))
                actual = self.read()
                self.assertTrue(actual.flags.owndata)
                self.assertEqual(actual.dtype, np.uint8)
                np.testing.assert_array_equal(actual, expected)

    def test_red_and_blue_keep_channel_order(self):
        rgb = np.array([[[255, 0, 0]], [[0, 0, 255]]], dtype=np.uint8)
        shown = to_qimage(rgb)
        self.assertEqual(shown.pixelColor(0, 0).red(), 255)
        self.assertEqual(shown.pixelColor(0, 1).blue(), 255)
        self.assertTrue(shown.save(str(self.path)))
        np.testing.assert_array_equal(self.read(), rgb)

    def test_jpeg_by_content_including_gray(self):
        for shape in ((2, 3), (2, 3, 3)):
            with self.subTest(shape=shape):
                image = np.full(shape, 90, dtype=np.uint8)
                self.assertTrue(to_qimage(image).save(str(self.path), "JPEG"))
                np.testing.assert_allclose(self.read(), image, atol=1)

    def test_missing_or_wrong_codec(self):
        with self.assertRaisesRegex(ValueError, "abrir"):
            self.read()
        self.save(codec="BMP")
        with self.assertRaisesRegex(ValueError, "PNG"):
            self.read()

    def test_truncated_files(self):
        for codec in ("PNG", "JPEG"):
            with self.subTest(codec=codec):
                self.save(codec=codec)
                self.path.write_bytes(self.path.read_bytes()[:-2])
                with self.assertRaisesRegex(ValueError, "incompleta"):
                    self.read()

    def test_reject_alpha_and_high_depth(self):
        for fmt in (QImage.Format.Format_RGBA8888, QImage.Format.Format_Grayscale16):
            with self.subTest(fmt=fmt):
                self.save(fmt)
                with self.assertRaisesRegex(ValueError, "8 bits"):
                    self.read()

    def test_reject_animation_and_transparency_metadata(self):
        self.save()
        data = self.path.read_bytes()
        for chunk in (_chunk(b"acTL", (2).to_bytes(4, "big") + bytes(4)),
                      _chunk(b"tRNS", bytes(6))):
            with self.subTest(chunk=chunk):
                self.path.write_bytes(data[:33] + chunk + data[33:])
                with self.assertRaisesRegex(ValueError, "estático"):
                    self.read()

    def test_oversized_header_rejected_before_decoding(self):
        self.save()
        data = self.path.read_bytes()
        dimensions = (4001).to_bytes(4, "big") + (4000).to_bytes(4, "big")
        header = _chunk(b"IHDR", dimensions + data[24:29])
        self.path.write_bytes(data[:8] + header + data[33:])
        with self.assertRaisesRegex(ValueError, "16 megapíxeles"):
            self.read()


class ChannelImageTests(unittest.TestCase):
    def test_both_palettes_preserve_all_256_levels(self):
        from image_processing.adapters.images import channel_image

        plane = np.arange(256, dtype=np.uint8).reshape(16, 16)[:, ::-1]
        plane.flags.writeable = False
        for channel in range(3):
            for color in (True, False):
                image = channel_image(plane, channel, color)
                for y in range(16):
                    for x in range(16):
                        v = int(plane[y, x])
                        expected = tuple(v if i == channel or not color else 0 for i in range(3))
                        self.assertEqual(image.pixelColor(x, y).getRgb()[:3], expected)
        self.assertFalse(plane.flags.writeable)

    def test_invalid_palette_source(self):
        from image_processing.adapters.images import channel_image

        with self.assertRaises(ValueError):
            channel_image(np.zeros((1, 1, 3), dtype=np.uint8), 0, True)
        with self.assertRaises(ValueError):
            channel_image(np.zeros((1, 1), dtype=np.uint8), -1, True)
