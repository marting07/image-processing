"""Bordes conservados desde Regularización."""

import os
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import numpy as np
from PyQt6.QtWidgets import QApplication

from image_processing.app.window import MainWindow
from validation.checks import wait
from validation.reference import select


class EdgePreservingWindowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_links_models_and_errors(self):
        image = np.full((32, 32), 40, dtype=np.uint8)
        image[:, 16:] = 200
        win = MainWindow()
        self.addCleanup(win.close)
        win.show()
        win._loaded("Escalón", image)
        win.regularization_action.trigger()
        parent = win.regularization
        wait(win.worker, "regularización")
        parent.preserving.click()
        d = parent.study
        wait(win.worker, "bordes conservados")
        d.frames[1].pixelSelected.emit(15, 10)
        self.assertEqual(len(d.plot.jumps), 4)
        self.assertGreater(max(d.plot.jumps), 100)
        self.assertNotIn("RMSE", d.summary.text())
        field = d.field
        select(d.model, "redescending")
        wait(win.worker, "no convexo")
        self.assertIs(d.field, field)
        self.assertLess(int(d.data.link_view[10, 15]), 5)
        self.assertFalse(d.grab().isNull())
        select(d.model, "quadratic")
        self.assertFalse(d.scale.isEnabled())
        wait(win.worker, "cuadrático")
        self.assertEqual(int(d.data.link_view[10, 15]), 255)
        d.frames[1].pixelSelected.emit(0, 0)
        self.assertEqual(len(d.plot.jumps), 2)
        win._error("prueba")
        self.assertIn("prueba", d.summary.text())
        self.assertIsNotNone(parent.data)
        d.retry.click()
        wait(win.worker, "reintento")
        self.assertIsNotNone(d.data)
        d.back.click()
        self.assertIsNone(parent.study)


if __name__ == "__main__":
    unittest.main()
