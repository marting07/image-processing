"""Datos incompletos desde Regularización."""

import os
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PyQt6.QtWidgets import QApplication

from image_processing.adapters.waves import waves
from image_processing.app.window import MainWindow
from validation.checks import wait
from validation.reference import select


class IncompleteWindowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_lost_pixels_methods_and_errors(self):
        win = MainWindow()
        self.addCleanup(win.close)
        win.show()
        win._loaded("Ondas", waves(64, 64))
        win.regularization_action.trigger()
        parent = win.regularization
        wait(win.worker, "regularización")
        parent.incomplete.click()
        d = parent.study
        wait(win.worker, "reconstrucción")
        self.assertIn(f"Perdidos {d.field.lost} de 4096", d.summary.text())
        mask, data = d.field.mask, d.data
        y, x = next((y, x) for y in range(64) for x in range(64) if not mask[y, x])
        d.frames[1].pixelSelected.emit(x, y)
        self.assertIn("Perdido", d.point.text())
        self.assertIn("Media de sus", d.readout.text())
        y, x = next((y, x) for y in range(64) for x in range(64) if mask[y, x])
        d.frames[1].pixelSelected.emit(x, y)
        self.assertIn("Observado", d.point.text())
        select(d.method, "fourier")
        self.assertIs(d.data, data)
        self.assertIn("Fourier", d.labels[2].text())
        d.fraction.setValue(0)
        wait(win.worker, "sin pérdida")
        self.assertIn("Perdidos 0 de", d.summary.text())
        self.assertNotIn("Media de los datos", d.summary.text())
        self.assertFalse(d.grab().isNull())
        win._error("prueba")
        self.assertIn("prueba", d.summary.text())
        self.assertIsNotNone(parent.data)
        d.retry.click()
        wait(win.worker, "reintento")
        self.assertIsNotNone(d.data)
        d.back.click()
        self.assertIsNone(parent.study)
        self.assertIsNotNone(parent.data)


if __name__ == "__main__":
    unittest.main()
