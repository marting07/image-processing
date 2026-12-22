"""Casos de control del producto espectral y la inversa por frecuencia."""

import os
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import numpy as np
from PyQt6.QtWidgets import QApplication

from image_processing.app.filter_detail import FilterDetail


class FilterDetailTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_negative_response_and_inverse_rotation(self):
        f = np.zeros((2, 4), dtype=np.complex128)
        h = np.zeros((2, 4), dtype=np.float64)
        g = np.zeros_like(f)
        f[1, 3], h[1, 3], g[1, 3] = 12 - 16j, -0.5, -6 + 8j
        dialog = FilterDetail(f, h, g, 3, 1)
        self.addCleanup(dialog.close)
        self.assertTrue(dialog.isModal())
        self.assertEqual((dialog.x_spin.maximum(), dialog.y_spin.maximum()), (3, 1))
        self.assertIn("(-0.250000, -0.500000)", dialog.frequency.text())
        self.assertIn("0.559017 ciclos/píxel", dialog.frequency.text())
        self.assertIn("H ≈ -0.500000", dialog.factors.text())
        self.assertIn("-6.000000 + 8.000000 i", dialog.product.text())
        self.assertIn("|F| ≈ 20.000000", dialog.product.text())
        self.assertIn("|G| = |H| · |F| ≈ 10.000000", dialog.product.text())
        self.assertIn("-0.750000 + 1.000000 i", dialog.term.text())
        dialog.x_spin.setValue(1)
        self.assertIn("-1.570796 rad", dialog.angle.text())
        self.assertIn("1.000000 + 0.750000 i", dialog.term.text())
        dialog.y_spin.setValue(1)
        self.assertIn("-1.000000 − 0.750000 i", dialog.term.text())

    def test_single_blocked_dc(self):
        f = np.array([[90 + 0j]])
        dialog = FilterDetail(f, np.array([[0.0]]), np.zeros_like(f), 0, 0)
        self.addCleanup(dialog.close)
        self.assertEqual((dialog.x_spin.maximum(), dialog.y_spin.maximum()), (0, 0))
        self.assertIn("0.000000 + 0.000000 i", dialog.term.text())
