"""Lectura, inspección y edición aislada de tripletas en el visor PyQt6."""

import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import numpy as np
from PyQt6.QtCore import QPoint, Qt, QTimer
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication

from image_processing.adapters.images import read_image
from image_processing.app.representation import RepresentationDialog
from image_processing.app.window import MainWindow
from image_processing.lab.representation import EXAMPLE_P3, patch_text
from validation.checks import wait


class RepresentationWindowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / "colores.ppm"
        self.path.write_bytes(EXAMPLE_P3.encode("ascii"))
        self.win = MainWindow()
        self.addCleanup(self.win.close)
        self.win.show()
        self.app.processEvents()

    def load(self):
        self.win.open_path(self.path)
        wait(self.win.worker, "carga P3")
        return self.win.session

    def test_six_pixels_at_zoom_match_inspector(self):
        session = self.load()
        canvas = self.win.canvas
        canvas.actual_size()
        for _ in range(5):
            canvas.zoom_in()
        self.assertEqual(canvas.zoom_factor, 32)
        expected = ("#FF0000", "#00FF00", "#0000FF", "#000000", "#808080", "#FFFFFF")
        for i, color in enumerate(expected):
            y, x = divmod(i, 3)
            pos = QPoint(canvas.width() // 2 + (x-1)*32, canvas.height() // 2 + y*32 - 16)
            QTest.mouseClick(canvas, Qt.MouseButton.LeftButton, pos=pos)
            self.assertEqual((session.x, session.y), (x, y))
            self.assertIn(color, self.win.inspector.sample.text())
        self.win.modes["gray"].click()
        wait(self.win.worker, "gris")
        np.testing.assert_array_equal(session.view, [[85, 85, 85], [0, 128, 255]])

    def test_edit_restore_and_reopen_without_changing_session(self):
        session = self.load()
        self.win.select_pixel(0, 0)
        before = session.original.copy()
        seen = []

        def change():
            d = self.app.activeModalWidget()
            try:
                d.channels[1].setValue(255)
                seen.extend((d.text, d.gray.text(), d.reset.isEnabled()))
                d.cells[5].click()
                seen.append(d.code.text())
                d.reset.click()
                seen.append(d.text)
            finally:
                d.reject()

        QTimer.singleShot(50, change)
        with patch.object(QApplication, "clipboard") as clipboard:
            self.win.inspector.representation.click()
            clipboard.assert_not_called()
        changed, gray, dirty, html, restored = seen
        self.assertIn("170", gray)
        self.assertTrue(dirty)
        self.assertIn(">255 255 255</span>", html)
        self.assertEqual(restored, patch_text(before))
        self.assertEqual((session.x, session.y), (0, 0))
        np.testing.assert_array_equal(session.original, before)
        self.path.write_bytes(changed.encode("ascii"))
        before[0, 0] = [255, 255, 0]
        np.testing.assert_array_equal(self.load().original, before)

    def test_narrow_source_and_example(self):
        image = np.array([[[7, 8, 9]], [[5, 6, 7]]], dtype=np.uint8)
        d = RepresentationDialog(image, 0, 1, self.win)
        self.addCleanup(d.close)
        d.show()
        self.assertEqual([i for i, cell in enumerate(d.cells) if cell.isVisible()], [0, 3])
        self.assertIn(">5 6 7</span>", d.code.text())
        d.example_button.click()
        self.assertEqual(d.pixels.shape, (2, 3, 3))
        d.cells[1].click()
        self.assertIn("#00FF00", d.gray.text())
        with patch.object(QApplication, "clipboard") as clipboard:
            d.copy.click()
            clipboard.return_value.setText.assert_called_once_with(d.text)
        d.original_button.click()
        self.assertEqual(d.text, patch_text(image))
        self.win._loaded("Gris", image[:, :, 0])
        self.assertFalse(self.win.inspector.representation.isEnabled())

    def test_truncated_file_preserves_experiment(self):
        session = self.load()
        self.win.experiment_button.click()
        panel = self.win.experiment
        panel.delta.setValue(20)
        panel.apply_button.click()
        wait(self.win.worker, "brillo")
        result = panel.state.result
        self.assertIsNotNone(result)
        self.path.write_bytes(b"P3 3 2 255 255 0")
        self.assertIs(self.load(), session)
        self.assertIn("incompletos", self.win.status.text())
        self.assertIs(panel.state.result, result)
        self.assertTrue(panel.state.can_promote)

    def test_signature_and_shared_pixel_limit(self):
        path = self.path.with_suffix(".png")
        path.write_bytes(b"P3 1 1 2 0 1 2")
        np.testing.assert_array_equal(read_image(str(path)), [[[0, 128, 255]]])
        for data in (b"P3 4001 4000 255", b"P6 1 1 255\n\x00\x00\x00"):
            self.path.write_bytes(data)
            with self.assertRaises(ValueError):
                read_image(str(self.path))
        for bad in (np.zeros((2, 3), np.uint8), np.zeros((2, 4, 3), np.uint8)):
            with self.assertRaises(ValueError):
                patch_text(bad)
