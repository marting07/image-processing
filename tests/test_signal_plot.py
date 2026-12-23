"""Interacción y dibujo de señales sintéticas sin pantalla."""

import os
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PyQt6.QtCore import QEvent, QPoint, QPointF, Qt
from PyQt6.QtGui import QMouseEvent
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication

from image_processing.app.signal_plot import COLORS, SignalPlot


class SignalPlotTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.plot = SignalPlot()
        self.addCleanup(self.plot.close)
        self.plot.resize(380, 155)
        self.plot.show()
        self.events = []
        self.plot.sampleSelected.connect(self.events.append)

    def test_click_and_drag_use_abscissas_after_resize(self):
        self.plot.set_series((-10, -9, 0, 10), ((0, 1, 2, 3),), "n", stems=True)
        for width in (380, 780):
            self.plot.resize(width, 155)
            self.events.clear()
            QTest.mousePress(self.plot, Qt.MouseButton.LeftButton, pos=QPoint(2, 70))
            for x in (width // 2, width - 2):
                point = QPointF(x, 70)
                event = QMouseEvent(
                    QEvent.Type.MouseMove, point, self.plot.mapToGlobal(point),
                    Qt.MouseButton.NoButton, Qt.MouseButton.LeftButton,
                    Qt.KeyboardModifier.NoModifier,
                )
                self.app.sendEvent(self.plot, event)
            QTest.mouseRelease(self.plot, Qt.MouseButton.LeftButton)
            self.assertEqual(self.events, [0, 2, 3])

    def test_external_selection_is_visible_without_feedback(self):
        self.plot.set_series((-1, 0, 1), ((-2, 1, 2), (2, -1, -2)), "t")
        initial = self.plot.grab().toImage()
        self.plot.set_selected(1)
        self.assertIn("0 → 1, -1", self.plot.accessibleDescription())
        marked = self.plot.grab().toImage()
        self.assertNotEqual(marked, initial)
        self.plot.set_selected(2)
        self.assertNotEqual(self.plot.grab().toImage(), marked)
        self.plot.set_selected(None)
        self.assertEqual(self.plot.grab().toImage(), initial)
        self.assertEqual(self.events, [])

    def test_single_sample_and_zero_signal(self):
        self.plot.set_series((0,), ((0,),), "n")
        QTest.mouseClick(self.plot, Qt.MouseButton.LeftButton, pos=QPoint(180, 60))
        self.assertEqual(self.events, [0])
        self.assertIn("0 → 0", self.plot.accessibleDescription())
        self.assertFalse(self.plot.grab().isNull())

    def test_four_dense_constant_traces_share_scale(self):
        xs = tuple(range(1024))
        traces = tuple((y,) * len(xs) for y in (-1e-7, 0, 1e-7, 2e-7))
        for stems in (False, True):
            self.plot.set_series(xs, traces, "Píxel", stems=stems, selected=512)
            image = self.plot.grab().toImage()
            column = int(self.plot._plot().center().x() * image.devicePixelRatio())
            colors = {image.pixelColor(column, y).name() for y in range(image.height())}
            self.assertTrue(set(COLORS) <= colors)

    def test_reject_incomplete_trace_or_invalid_index(self):
        with self.assertRaises(ValueError):
            self.plot.set_series((0, 1), ((1,),), "t")
        self.plot.set_series((0, 1), ((1, 1),), "t")
        with self.assertRaises(IndexError):
            self.plot.set_selected(-1)
