"""Figuras desconocidas desde la práctica de reconocimiento."""

import os
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import numpy as np
from PyQt6.QtWidgets import QApplication

from image_processing.app.window import MainWindow
from image_processing.lab.segmentation import shapes
from validation.checks import wait
from validation.reference import select


class UnknownWindowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_shared_controls_methods_and_limit(self):
        win = MainWindow()
        self.addCleanup(win.close)
        win.show()
        win._loaded("Figuras", np.repeat(shapes(0, 0)[0][:, :, None], 3, axis=2))
        win.shapes_action.trigger()
        parent = win.shapes
        parent.turn.setValue(30)
        wait(win.worker, "las figuras")
        parent.unknown.click()
        d = parent.study
        wait(win.worker, "el rechazo en la imagen")
        self.assertEqual(d.turn.value(), 30)
        self.assertIn("Rechazadas 2", d.summary.text())
        d.frames[0].pixelSelected.emit(0, 0)
        self.assertIn("Fuera", d.readout.text())

        select(d.scene, "figures")
        wait(win.worker, "el rechazo en la escena")
        self.assertIn("576 × 576", d.info.text())
        d.frames[0].pixelSelected.emit(24, 312)
        self.assertIn("Verdadera · Anillo", d.readout.text())
        self.assertIn("Rechazada", d.readout.text())
        data, field = d.data, d.field
        select(d.model, "centers")
        self.assertIs(d.data, data)
        self.assertEqual(d.curves.limit, data.estimates["centers"].limit)
        self.assertEqual(len(d.confusion.table), 12)
        self.assertFalse(d.grab().isNull())
        d.lost.setValue(30)
        wait(win.worker, "un umbral más estricto")
        self.assertIs(d.field, field)
        self.assertLess(d.data.estimates["centers"].limit, data.estimates["centers"].limit)


if __name__ == "__main__":
    unittest.main()
