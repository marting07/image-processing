"""Comprueba el campo sobre un fotograma sintético sin modificar sus muestras."""

import os
import unittest
from collections import namedtuple

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PyQt6.QtCore import QPoint, QPointF, Qt
from PyQt6.QtGui import QColor, QImage
from PyQt6.QtTest import QSignalSpy, QTest
from PyQt6.QtWidgets import QApplication

from image_processing.app.flow_canvas import FlowCanvas


Vector = namedtuple("Vector", "x y u v status")


class FlowCanvasTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.canvas = FlowCanvas()
        self.addCleanup(self.canvas.close)
        self.canvas.resize(320, 240)
        self.canvas.show()
        self.image = QImage(100, 80, QImage.Format.Format_Grayscale8)
        self.image.fill(160)
        self.canvas.set_image(self.image)
        self.canvas.sync_viewport(2, QPointF(40, 30), False)

    def color(self, x, y):
        image = self.canvas.grab().toImage()
        ratio = image.devicePixelRatio()
        return image.pixelColor(int(x * ratio), int(y * ratio))

    def test_scale_click_and_selection_preserve_viewport(self):
        vectors = (Vector(40, 30, 5, 0, "ok"),)
        self.canvas.set_field(vectors)
        self.assertGreater(self.color(183, 121).green(), 190)
        self.canvas.set_field(vectors, scale=1, background=False)
        self.assertEqual(self.canvas.zoom_factor, 2)
        self.assertLess(self.color(183, 121).green(), 60)
        selected = QSignalSpy(self.canvas.pixelSelected)
        QTest.mouseClick(self.canvas, Qt.MouseButton.LeftButton, pos=QPoint(161, 121))
        self.assertEqual(selected[-1], [40, 30])
        self.assertGreater(self.color(164, 121).red(), 200)
        self.canvas.set_field(())
        self.assertEqual(self.color(164, 121), QColor(160, 160, 160))
        self.assertEqual(self.image.pixelColor(42, 30), QColor(160, 160, 160))

    def test_zero_rejection_and_clipping(self):
        vectors = (
            Vector(40, 30, 0, 0, "ok"),
            Vector(60, 30, 0, 0, "flat"),
            Vector(98, 30, 5, 0, "ok"),
        )
        self.canvas.set_field(vectors)
        self.assertGreater(self.color(161, 121).green(), 190)
        self.assertEqual(self.color(201, 121), QColor(160, 160, 160))
        self.assertEqual(self.color(282, 121), self.color(0, 0))
        self.canvas.set_field(vectors, rejected=True)
        self.assertGreater(self.color(201, 121).red(), 200)

    def test_reduced_view_points_right_and_up(self):
        self.canvas.sync_viewport(0.6, QPointF(40.5, 30.5), False)
        self.canvas.set_field((Vector(40, 30, 4, -3, "ok"),), background=False)
        self.assertGreater(self.color(166, 115).green(), 160)
        self.assertLess(self.color(166, 125).green(), 60)
