"""Concordancia entre el cálculo manual de un píxel y la salida completa."""

import os
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import numpy as np
from PyQt6.QtWidgets import QApplication

from image_processing.app.neighborhood import NeighborhoodDialog
from image_processing.app.style import STYLE
from image_processing.operations.detail import pixel_detail
from image_processing.operations.neighborhood import filter_image


class DetailTest(unittest.TestCase):
    def test_matches_full_filter(self):
        image = np.array([[[255, 3, 12], [14, 0, 7], [68, 45, 192]],
                          [[70, 164, 233], [5, 13, 4], [2, 210, 36]]], dtype=np.uint8)
        image.flags.writeable = False
        for size in range(1, 16, 2):
            for kind in ("mean", "binomial"):
                for border in ("zero", "reflect", "replicate"):
                    output = filter_image(image, kind, size, border)
                    for c in range(3):
                        detail = pixel_detail(image, 2, 1, kind, size, border, c)
                        self.assertEqual(detail.result, output[1, 2, c])

    def test_half_up_and_zero_padding(self):
        image = np.array([[2]], dtype=np.uint8)
        detail = pixel_detail(image, 0, 0, "binomial", 3, "zero")
        self.assertIsNone(detail.rows[0][0].source)
        self.assertEqual((detail.total, detail.divisor, detail.result), (8, 16, 1))


class NeighborhoodDialogTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def dialog(self, *args):
        dialog = NeighborhoodDialog(*args)
        self.addCleanup(dialog.close)
        dialog.setStyleSheet(STYLE)
        dialog.show()
        self.app.processEvents()
        return dialog

    def test_reflected_corner_and_channel(self):
        image = np.array([[[1, 2, 3], [4, 5, 6]]], dtype=np.uint8)
        dialog = self.dialog(image, 0, 0, "binomial", 3, "reflect")
        self.assertTrue(dialog.isModal())
        table = dialog.table
        self.assertEqual(table.item(0, 0).text(), "4")
        self.assertIn("Entrada (1, 0)", table.item(0, 0).toolTip())
        self.assertEqual(table.horizontalHeaderItem(0).text(), "-1")
        dialog.channel.setCurrentIndex(2)
        self.assertEqual(table.item(0, 0).text(), "6")
        self.assertIn("72 ÷ 16", dialog.summary.text())
        dialog.mode.setCurrentIndex(1)
        self.assertEqual(table.item(1, 1).text(), "4")
        dialog.mode.setCurrentIndex(2)
        self.assertEqual(table.item(1, 1).text(), "12")

    def test_large_gray_window(self):
        image = np.array([[255]], dtype=np.uint8)
        dialog = self.dialog(image, 0, 0, "binomial", 15, "replicate")
        self.assertFalse(dialog.channel.isEnabled())
        dialog.mode.setCurrentIndex(2)
        self.app.processEvents()
        self.assertLessEqual(dialog.width(), 920)
        self.assertLessEqual(dialog.height(), 640)
        self.assertEqual(dialog.table.item(7, 7).text(), str(255 * 3432**2))
        self.assertIn(f"{255 * 2**28} ÷ {2**28}", dialog.summary.text())
        self.assertGreater(dialog.table.horizontalScrollBar().maximum(), 0)
