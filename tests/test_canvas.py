"""Pruebas del visor con imágenes sintéticas."""

import os
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PyQt6.QtCore import QPoint, QPointF, Qt
from PyQt6.QtGui import QColor, QImage, QWheelEvent
from PyQt6.QtTest import QSignalSpy, QTest
from PyQt6.QtWidgets import QApplication

from image_processing.app.canvas import ImageCanvas


class CanvasTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.canvas = ImageCanvas()
        self.addCleanup(self.canvas.close)
        self.canvas.resize(320, 240)
        self.canvas.show()
        self.app.processEvents()
        self.selected = QSignalSpy(self.canvas.pixelSelected)
        self.zooms = QSignalSpy(self.canvas.zoomChanged)
        self.image = QImage(80, 40, QImage.Format.Format_RGB32)
        self.image.fill(Qt.GlobalColor.red)
        self.canvas.set_image(self.image)

    def click(self, x, y):
        QTest.mouseClick(self.canvas, Qt.MouseButton.LeftButton, pos=QPoint(x, y))

    def test_click_at_fit_and_actual_size(self):
        self.assertEqual(self.zooms[-1], [4.0])
        self.click(18, 70)
        self.assertEqual(self.selected[-1], [4, 7])
        self.canvas.actual_size()
        self.assertEqual(self.zooms[-1], [1.0])
        self.click(124, 107)
        self.assertEqual(self.selected[-1], [4, 7])
        self.click(199, 139)
        self.assertEqual(self.selected[-1], [79, 39])

    def test_click_outside_does_not_select(self):
        self.click(10, 39)
        self.click(10, 200)
        self.canvas.actual_size()
        self.click(119, 100)
        self.click(200, 100)
        self.assertEqual(len(self.selected), 0)

    def test_wheel_keeps_pixel_under_cursor(self):
        cursor = QPointF(18, 70)
        event = QWheelEvent(
            cursor, cursor, QPoint(), QPoint(0, 120),
            Qt.MouseButton.NoButton, Qt.KeyboardModifier.NoModifier,
            Qt.ScrollPhase.NoScrollPhase, False,
        )
        self.app.sendEvent(self.canvas, event)
        self.assertEqual(self.zooms[-1], [5.0])
        self.click(18, 70)
        self.assertEqual(self.selected[-1], [4, 7])

    def test_pan_and_refresh_preserve_position(self):
        self.canvas.zoom_in()
        button = Qt.MouseButton.LeftButton
        QTest.mousePress(self.canvas, button, pos=QPoint(160, 120))
        QTest.mouseMove(self.canvas, QPoint(200, 136))
        QTest.mouseRelease(self.canvas, button, pos=QPoint(200, 136))
        self.assertEqual(len(self.selected), 0)
        self.canvas.set_image(self.image.copy(), reset=False)
        self.assertEqual(self.zooms[-1], [8.0])
        self.click(164, 124)
        self.assertEqual(self.selected[-1], [35, 18])

    def test_select_offscreen_pixel_silently_recenters(self):
        self.canvas.zoom_in()
        self.canvas.select_pixel(0, 0)
        self.assertEqual(len(self.selected), 0)
        self.click(160, 120)
        self.assertEqual(self.selected[-1], [0, 0])

    def test_resize_only_refits_in_fit_mode(self):
        self.canvas.resize(160, 120)
        self.assertEqual(self.zooms[-1], [2.0])
        self.canvas.zoom_out()
        self.canvas.resize(320, 240)
        self.assertEqual(self.zooms[-1], [1.0])
        self.canvas.fit_image()
        self.assertEqual(self.zooms[-1], [4.0])

    def test_render_preserves_sharp_color_boundary_and_background(self):
        self.image.setPixelColor(1, 0, Qt.GlobalColor.blue)
        self.canvas.set_image(self.image)
        frame = self.canvas.grab().toImage()
        ratio = frame.devicePixelRatio()

        def color(x, y):
            return frame.pixelColor(int(x * ratio), int(y * ratio)).name()

        self.assertEqual(color(2, 20), "#10151d")
        self.assertEqual(color(3, 42), "#ff0000")
        self.assertEqual(color(4, 42), "#0000ff")

    def test_reduced_image_click_matches_rendered_sample(self):
        for x in range(self.image.width()):
            for y in range(self.image.height()):
                self.image.setPixelColor(x, y, QColor(x, y, 0))
        self.canvas.resize(20, 10)
        self.canvas.set_image(self.image)
        frame = self.canvas.grab().toImage()
        ratio = frame.devicePixelRatio()
        expected = frame.pixelColor(int(3 * ratio), int(ratio))
        self.click(3, 1)
        self.assertEqual(self.selected[-1], [expected.red(), expected.green()])

    def test_actual_size_odd_dimensions_matches_display(self):
        image = QImage(81, 41, QImage.Format.Format_RGB32)
        for y in range(image.height()):
            for x in range(image.width()):
                image.setPixelColor(x, y, QColor(x, y, 0))
        self.canvas.resize(40, 42)
        self.canvas.set_image(image)
        self.canvas.actual_size()
        frame = self.canvas.grab().toImage()
        ratio = frame.devicePixelRatio()
        sample = frame.pixelColor(int(20 * ratio), int(21 * ratio))
        self.click(20, 21)
        self.assertEqual(self.selected[-1], [sample.red(), sample.green()])
