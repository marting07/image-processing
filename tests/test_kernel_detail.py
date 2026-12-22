"""Lectura del desglose con núcleos asimétricos y muestras sintéticas."""

import os
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import numpy as np
from PyQt6.QtWidgets import QApplication

from image_processing.app.kernel_detail import KernelDetail
from image_processing.operations.convolution import Kernel


class KernelDetailTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def dialog(self, *args):
        dialog = KernelDetail(*args)
        self.addCleanup(dialog.close)
        return dialog

    def test_rotation_products_and_rounding(self):
        image = np.arange(1, 10, dtype=np.uint8).reshape(3, 3)
        kernel = Kernel(((-2, 0, 0), (0, 0, 0), (0, 0, 1)), divisor=2, offset=10)
        for operation, weight, total, result in (
            ("correlation", "-2", "+7", 14),
            ("convolution", "+1", "-17", 2),
        ):
            with self.subTest(operation=operation):
                dialog = self.dialog(image, 1, 1, kernel, operation, "zero")
                self.assertFalse(dialog.channel.isEnabled())
                self.assertEqual(dialog.values[0][0].text(), "1")
                self.assertEqual(dialog.weights[0][0].text(), weight)
                self.assertEqual(dialog.products[0][0].text(), weight)
                self.assertIn(f"{total} ÷ 2 +10", dialog.summary.text())
                self.assertTrue(dialog.summary.text().endswith(f"Gris = {result}"))

    def test_rgb_recomputes_signed_products_and_saturation(self):
        image = np.array([[[255, 0, 2], [0, 255, 3]]], dtype=np.uint8)
        kernel = Kernel(((0, 0, 0), (0, -2, 2), (0, 0, 0)))
        dialog = self.dialog(image, 0, 0, kernel, "correlation", "replicate")
        for channel, product, rounded, result in (
            (0, "-510", -510, "R = 0"),
            (1, "+0", 510, "G = 255"),
            (2, "-4", 2, "B = 2"),
        ):
            with self.subTest(channel=channel):
                dialog.channel.setCurrentIndex(channel)
                self.assertEqual(dialog.products[1][1].text(), product)
                self.assertIn(f"arriba) {rounded}\n", dialog.summary.text())
                self.assertTrue(dialog.summary.text().endswith(result))

    def test_tooltips_resolve_border_coordinates(self):
        image = np.array([[5, 9], [12, 33]], dtype=np.uint8)
        kernel = Kernel(((1, 0, 0), (0, 0, 0), (0, 0, 0)))
        for border, value, source in (
            ("zero", "0", "Cero exterior"),
            ("reflect", "33", "Entrada (1, 1)"),
            ("replicate", "5", "Entrada (0, 0)"),
        ):
            with self.subTest(border=border):
                dialog = self.dialog(image, 0, 0, kernel, "correlation", border)
                self.assertEqual(dialog.values[0][0].text(), value)
                self.assertIn(f"(-1, -1) ← {source}", dialog.values[0][0].toolTip())
                self.assertIn("Entrada (1, 0)", dialog.products[1][2].toolTip())
