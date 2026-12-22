"""Prácticas integradas con un proceso de cálculo real y sin pantalla."""

import os
from pathlib import Path
from tempfile import TemporaryDirectory
from time import monotonic
import unittest
from unittest.mock import patch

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

    def test_demo_prefers_local_image(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "lena.jpg"
            frame = to_qimage(np.full((11, 7, 3), 55, dtype=np.uint8))
            self.assertTrue(frame.save(str(path)))
            with patch("image_processing.app.window.DEMO_PATH", path):
                self.win.start_demo()
                self.wait_for_idle()
            self.assertEqual(self.win.session.name, "lena.jpg")
            self.assertEqual(self.win.session.original.shape, (11, 7, 3))

    def test_only_the_latest_request_can_replace_the_source(self):
        with patch("image_processing.app.window.DEMO_PATH", Path("ausente.jpg")):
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
        with patch("image_processing.app.window.DEMO_PATH", Path("ausente.jpg")):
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

    def test_palette_on_single_channels_preserves_sample_and_zoom(self):
        pixel = (217, 238, 174)
        self.win._loaded("muestra", np.array([[pixel]], dtype=np.uint8))
        self.win.canvas.actual_size()
        for channel, mode in enumerate(("r", "g", "b")):
            self.win.modes[mode].click()
            self.wait_for_idle()
            plane = self.win.session.view
            self.assertTrue(self.win.palettes[True].isChecked())
            for color in (True, False, True):
                self.win.palettes[color].click()
                actual = self.win.canvas._image.pixelColor(0, 0).getRgb()[:3]
                expected = tuple(pixel[channel] if not color or i == channel else 0 for i in range(3))
                self.assertEqual(actual, expected)
                self.assertIs(self.win.session.view, plane)
                self.assertEqual(self.win.inspector.cells[12].text(), str(pixel[channel]))
                self.assertEqual(self.win.canvas.zoom_factor, 1.0)

    def test_comparison_keeps_all_panels_aligned_and_recomposes(self):
        from PyQt6.QtCore import Qt
        from image_processing.adapters.images import read_image

        original = np.arange(7 * 5 * 3, dtype=np.uint8).reshape(5, 7, 3)
        self.win._loaded("prueba", original)
        self.win.modes["compare"].click()
        self.wait_for_idle()
        panels = self.win.comparison.canvases
        self.assertEqual(self.win.session.mode, "compare")
        self.assertIs(self.win.views.currentWidget(), self.win.comparison)
        self.assertFalse(np.shares_memory(self.win.session.view, self.win.session.original))
        np.testing.assert_array_equal(self.win.session.view, original)
        panels[2].actual_size()
        self.assertEqual(self.win.zoom.text(), "100 %")
        self.assertTrue(all(panel.zoom_factor == 1.0 for panel in panels))
        self.win.select_pixel(0, 0)
        QTest.mouseClick(panels[1], Qt.MouseButton.LeftButton, pos=panels[1].rect().center())
        x, y = self.win.session.x, self.win.session.y
        self.assertNotEqual((x, y), (0, 0))
        self.assertTrue(all(panel._selected == panels[1]._selected for panel in panels))
        pixel = tuple(map(int, original[y, x]))
        self.assertEqual([item.text() for item in self.win.comparison.values],
                         list(map(str, (*pixel, pixel))))
        for color in (True, False):
            self.win.palettes[color].click()
            for channel, panel in enumerate(panels[:3]):
                actual = panel._image.pixelColor(x, y).getRgb()[:3]
                expected = tuple(pixel[channel] if not color or i == channel else 0 for i in range(3))
                self.assertEqual(actual, expected)
            self.assertEqual(panels[3]._image.pixelColor(x, y).getRgb()[:3], pixel)
            self.assertEqual((self.win.session.x, self.win.session.y), (x, y))
        with TemporaryDirectory() as directory:
            path = str(Path(directory) / "resultado.png")
            self.assertTrue(panels[3]._image.save(path))
            np.testing.assert_array_equal(read_image(path), original)
        self.win.modes["original"].click()
        self.assertIs(self.win.views.currentWidget(), self.win.canvas)
        self.assertTrue(all(panel._image.isNull() for panel in panels))
        self.assertIs(self.win.session.view, self.win.session.original)

    def test_gray_input_disables_rgb_and_drops_old_comparison(self):
        self.win._loaded("RGB", np.zeros((1, 1, 3), dtype=np.uint8))
        self.win.show_mode("compare")
        self.wait_for_idle()
        self.win.generate("impulse", 5, 5)
        self.wait_for_idle()
        self.assertIs(self.win.views.currentWidget(), self.win.canvas)
        self.assertFalse(self.win.modes["compare"].isEnabled())
        self.assertFalse(any(btn.isEnabled() for btn in self.win.palettes.values()))
        self.assertTrue(all(c._image.isNull() for c in self.win.comparison.canvases))
        self.assertEqual(self.win.inspector.cells[12].text(), "180")
