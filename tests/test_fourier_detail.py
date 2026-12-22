"""Comprobación del aporte individual con muestras sintéticas."""

import os
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import numpy as np
from PyQt6.QtWidgets import QApplication

from image_processing.app.fourier_detail import FourierDetail


class FourierDetailTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_negative_phase_and_fixed_total(self):
        plane = np.array([[3, 7, 0, 0], [0, 5, 0, 0]], dtype=np.uint8)
        dialog = FourierDetail(plane, 1, 1, 3 - 2j)
        self.addCleanup(dialog.close)
        self.assertTrue(dialog.isModal())
        self.assertEqual((dialog.x_spin.maximum(), dialog.y_spin.maximum()), (3, 1))
        self.assertIn("3.000000 + 0.000000 i", dialog.term.text())
        dialog.x_spin.setValue(1)
        self.assertIn("−2π", dialog.angle.text())
        self.assertIn("-1.570796 rad", dialog.angle.text())
        self.assertIn("sen θ ≈ -1.000000", dialog.weights.text())
        self.assertIn("0.000000 − 7.000000 i", dialog.term.text())
        dialog.y_spin.setValue(1)
        self.assertEqual(dialog.intensity.text(), "f(1, 1) = 5")
        self.assertIn("0.000000 + 5.000000 i", dialog.term.text())
        self.assertIn("3.000000 − 2.000000 i", dialog.total.text())

    def test_single_sample(self):
        dialog = FourierDetail(np.array([[255]], dtype=np.uint8), 0, 0, 255 + 0j)
        self.addCleanup(dialog.close)
        self.assertEqual((dialog.x_spin.maximum(), dialog.y_spin.maximum()), (0, 0))
        self.assertIn("255.000000 + 0.000000 i", dialog.term.text())
        self.assertNotIn("-0.000000", dialog.weights.text())
