"""Superposiciones de la imagen integral sobre una matriz sintética de 7 × 5."""

import os
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import numpy as np
from PyQt6.QtCore import QPoint, Qt
from PyQt6.QtGui import QImage
from PyQt6.QtTest import QSignalSpy, QTest
from PyQt6.QtWidgets import QApplication

from image_processing.app.integral_canvas import IntegralCanvas


def color(frame, x, y):
    ratio = frame.devicePixelRatio()
    return frame.pixelColor(int(x * ratio), int(y * ratio)).name()


class IntegralCanvasTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.canvas = IntegralCanvas()
        self.addCleanup(self.canvas.close)
        self.canvas.resize(448, 320)
        self.canvas.show()
        self.app.processEvents()
        self.image = QImage(7, 5, QImage.Format.Format_RGB32)
        self.image.fill(Qt.GlobalColor.black)
        self.image.setPixelColor(1, 0, Qt.GlobalColor.white)
        self.canvas.set_image(self.image)

    def test_inclusive_rectangle_and_clear_preserve_original(self):
        original = self.canvas.grab().toImage()
        self.canvas.set_region((1, 0, 3, 2))
        frame = self.canvas.grab().toImage()
        for point in ((64, 32), (96, 0), (256, 32), (96, 192)):
            self.assertEqual(color(frame, *point), "#65e3cc")
        self.assertEqual(color(frame, 96, 32), "#ffffff")
        self.assertEqual(color(frame, 192, 32), "#000000")
        self.canvas.set_region(None)
        self.assertEqual(self.canvas.grab().toImage(), original)

    def test_prefix_marks_only_real_readings_with_their_sign(self):
        for rect, expected in (
            ((2, 2, 5, 4), {(5, 4): "#65e3cc", (5, 1): "#ff986e",
                             (1, 4): "#ff986e", (1, 1): "#65e3cc"}),
            ((0, 0, 5, 4), {(5, 4): "#65e3cc"}),
            ((0, 2, 5, 4), {(5, 4): "#65e3cc", (5, 1): "#ff986e"}),
        ):
            self.canvas.set_region(rect, prefix=True)
            frame = self.canvas.grab().toImage()
            for y in range(5):
                for x in range(7):
                    background = self.image.pixelColor(x, y).name()
                    self.assertEqual(color(frame, 64*x + 2, 64*y + 32),
                                     expected.get((x, y), background))

    def test_numbers_follow_background_and_zoom_threshold(self):
        self.canvas.resize(168, 120)
        self.assertEqual(self.canvas.zoom_factor, 24)
        self.canvas.set_region(None, numbers=np.full((5, 7), 8888))
        frame = self.canvas.grab().toImage()
        for x, background in ((0, "#000000"), (1, "#ffffff")):
            self.assertTrue(any(color(frame, x*24 + i, j) != background
                                for i in range(3, 21) for j in range(3, 21)))
        self.canvas.zoom_out()
        small = self.canvas.grab().toImage()
        self.canvas.set_region(None)
        self.assertEqual(self.canvas.grab().toImage(), small)

    def test_click_zoom_and_drag_keep_region_in_image_coordinates(self):
        self.canvas.set_region((3, 2, 3, 2), numbers=np.zeros((5, 7), dtype=int))
        selected = QSignalSpy(self.canvas.pixelSelected)
        button = Qt.MouseButton.LeftButton
        QTest.mouseClick(self.canvas, button, pos=QPoint(32, 32))
        self.canvas.zoom_in()
        QTest.mousePress(self.canvas, button, pos=QPoint(224, 160))
        QTest.mouseMove(self.canvas, QPoint(256, 176))
        QTest.mouseRelease(self.canvas, button, pos=QPoint(256, 176))
        self.assertEqual(color(self.canvas.grab().toImage(), 192, 176), "#65e3cc")
        QTest.mouseClick(self.canvas, button, pos=QPoint(256, 176))
        self.assertEqual(list(selected), [[0, 0], [3, 2]])

    def test_contribution_covers_only_its_prefix(self):
        original = self.canvas.grab().toImage()
        self.canvas.show_contribution((2, 1))
        frame = self.canvas.grab().toImage()
        self.assertNotEqual(color(frame, 160, 96), color(original, 160, 96))
        for point in ((224, 96), (160, 160)):
            self.assertEqual(color(frame, *point), color(original, *point))
        self.canvas.show_contribution((-1, 1), add=False)
        self.assertEqual(self.canvas.grab().toImage(), original)
