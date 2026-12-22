"""Prácticas integradas con un proceso de cálculo real y sin pantalla."""

import os
from pathlib import Path
from tempfile import TemporaryDirectory
from time import monotonic
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import numpy as np
from PyQt6.QtCore import QTimer
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication

from image_processing.adapters.images import to_qimage
from image_processing.app.pattern_dialog import PatternDialog
from image_processing.app.window import MainWindow
from image_processing.lab.session import Session


class SessionTests(unittest.TestCase):
    def test_source_and_position_remain_independent_of_view(self):
        source = np.zeros((2, 3, 3), dtype=np.uint8)
        session = Session.open("test", source)
        session.select(2, 0)
        source[0, 2, 0] = 45
        self.assertEqual(session.original[0, 2, 0], 0)
        self.assertFalse(session.original.flags.writeable)
        with self.assertRaises(ValueError):
            session.select(-1, 0)
        with self.assertRaises(ValueError):
            session.set_view("gray", np.zeros((3, 2), dtype=np.uint8))
        self.assertIs(session.view, session.original)
        self.assertEqual((session.x, session.y), (2, 0))


class WindowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.win = MainWindow()
        self.addCleanup(self.win.close)
        self.win.show()
        self.app.processEvents()

    def wait_for_idle(self):
        deadline = monotonic() + 15
        while self.win.worker.future is not None and monotonic() < deadline:
            QTest.qWait(10)
        self.assertIsNone(self.win.worker.future, self.win.status.text())

    def test_real_worker_color_views_and_zoom(self):
        self.win.generate("bars", 9, 2)
        ticks = []
        QTimer.singleShot(0, lambda: ticks.append(True))
        self.wait_for_idle()
        self.assertTrue(ticks)
        session = self.win.session
        self.assertIsNotNone(session, self.win.status.text())
        self.win.inspector.x.setValue(0)
        self.win.canvas.actual_size()
        for mode, expected in (("gray", 85), ("r", 255), ("g", 0), ("b", 0)):
            self.win.modes[mode].click()
            self.wait_for_idle()
            self.assertEqual(session.mode, mode)
            self.assertEqual(session.view[1, 0], expected)
            self.assertEqual(self.win.inspector.cells[12].text(), str(expected))
            self.assertEqual(self.win.zoom.text(), "100 %")
        self.win.modes["original"].click()
        self.assertIs(session.view, session.original)
        self.assertEqual(self.win.inspector.cells[0].text(), "–")
        self.assertIn("#FF0000", self.win.inspector.sample.text())

    def test_png_and_invalid_file_preserve_session(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "gris.png"
            self.assertTrue(to_qimage(np.array([[42]], dtype=np.uint8)).save(str(path)))
            self.win.open_path(path)
            self.wait_for_idle()
            before = self.win.session
            self.assertIsNotNone(before, self.win.status.text())
            self.assertFalse(self.win.modes["r"].isEnabled())
            path.write_bytes(b"invalid")
            self.win.open_path(path)
            self.wait_for_idle()
            self.assertIs(self.win.session, before)
            self.assertEqual(before.original[0, 0], 42)
            self.assertIn("Error", self.win.status.text())

    def test_only_the_latest_request_can_replace_the_source(self):
        self.win.start_demo()
        self.win.generate("ramp", 12, 1)
        self.win.generate("impulse", 5, 5)
        self.wait_for_idle()
        self.assertEqual(self.win.session.name, "Impulso")
        self.assertEqual(self.win.inspector.cells[12].text(), "180")

    def test_dialog_and_demo_and_discard(self):
        dialog = PatternDialog(self.win)
        dialog.kind.setCurrentIndex(dialog.kind.findData("impulse"))
        self.assertEqual(dialog.parameters(), ("impulse", 5, 5))
        self.win.start_demo()
        self.wait_for_idle()
        self.assertEqual(self.win.session.view.shape, (448, 640, 3))
        self.win.show_mode("gray")
        self.win.show_mode("original")
        self.wait_for_idle()
        self.assertEqual(self.win.session.mode, "original")
        self.win.show_mode("gray")
        self.win.close()
        self.assertFalse(self.win.worker.timer.isActive())
        self.assertIsNone(self.win.worker.pool)

    def test_error_and_channel_change_keep_pan(self):
        from PyQt6.QtCore import QPoint, Qt

        self.win._loaded("barras", np.zeros((1000, 1000, 3), dtype=np.uint8))
        canvas = self.win.canvas
        canvas.zoom_in()
        canvas.zoom_in()
        button = Qt.MouseButton.LeftButton
        start, end = QPoint(50, 50), QPoint(canvas.width() - 50, 50)
        QTest.mousePress(canvas, button, pos=start)
        QTest.mouseMove(canvas, end)
        QTest.mouseRelease(canvas, button, pos=end)
        center = canvas._center
        self.win._error("fallo")
        self.assertEqual(canvas._center, center)
        self.win.show_mode("r")
        self.wait_for_idle()
        self.assertEqual(canvas._center, center)
