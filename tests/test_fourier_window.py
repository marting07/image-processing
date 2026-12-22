"""Análisis sobre la entrada del laboratorio y cierre con el proceso real."""

import os
from time import monotonic
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import numpy as np
from PyQt6.QtCore import QTimer
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication

from image_processing.app.window import MainWindow
from image_processing.lab.fourier import center_region, regions


class FourierWindowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.win = MainWindow()
        self.addCleanup(self.win.close)
        self.win.show()
        self.app.processEvents()
        self.assertFalse(self.win.fourier_button.isEnabled())

    def wait(self):
        deadline = monotonic() + 15
        while self.win.worker.future is not None and monotonic() < deadline:
            QTest.qWait(10)
        self.assertIsNone(self.win.worker.future)

    def open(self, image):
        self.win._loaded("Sintética", image)
        self.win.fourier_button.click()
        self.wait()
        return self.win.fourier

    def test_odd_rectangle_and_display_shift(self):
        image = np.full((3, 5), 9, dtype=np.uint8)
        dialog = self.open(image)
        self.assertEqual(dialog.method.currentData(), "dft")
        self.assertFalse(dialog.method.model().item(0).isEnabled())
        self.assertAlmostEqual(dialog.analysis.coefficients[0, 0], 135)
        np.testing.assert_array_equal(dialog.analysis.restored, image)
        dialog.phase.pixelSelected.emit(0, 0)
        self.assertEqual((dialog.u, dialog.v), (3, 2))
        self.assertIn("(-2, -1)", dialog.frequency.text())
        self.assertIn("indefinida", dialog.frequency.text())
        result = dialog.analysis
        dialog.center.click()
        self.wait()
        self.assertEqual((dialog.u_spin.value(), dialog.v_spin.value()), (3, 2))
        dialog.log.click()
        self.wait()
        self.assertIs(dialog.analysis, result)
        dialog.magnitude.pixelSelected.emit(0, 0)
        self.assertIn("Continua", dialog.frequency.text())

    def test_compare_region_and_channel(self):
        image = np.zeros((8, 16, 3), dtype=np.uint8)
        image[1, 5] = (3, 7, 11)
        self.win._loaded("RGB", image)
        self.win.modes["g"].click()
        self.wait()
        self.win.fourier_button.click()
        dialog = self.win.fourier
        self.assertEqual(dialog.channel.currentData(), "g")
        dialog.region.setCurrentIndex(1)
        dialog.method.setCurrentIndex(dialog.method.findData("compare"))
        self.assertIsNone(dialog.analysis)
        dialog.run.click()
        self.wait()
        self.assertLess(dialog.analysis.difference, 1e-9)
        self.assertLess(dialog.analysis.maximum, 1e-9)
        np.testing.assert_array_equal(dialog.analysis.restored, image[:, 4:12, 1])
        dialog.u_spin.setValue(2)
        dialog.restored.pixelSelected.emit(1, 1)
        readings = []

        def inspect():
            detail = self.app.activeModalWidget()
            readings.append((detail.intensity.text(), detail.total.text()))
            detail.reject()

        QTimer.singleShot(50, inspect)
        dialog.detail.click()
        self.assertIn("f(1, 1) = 7", readings[0][0])
        self.assertIn("F(2, 0)", readings[0][1])
        dialog.reject()
        self.assertEqual(self.win.session.mode, "g")

    def test_analysis_preserves_promoted_input_and_unpromoted_result(self):
        image = np.full((4, 4), 100, dtype=np.uint8)
        self.win._loaded("Gris", image)
        self.win.experiment_button.click()
        panel = self.win.experiment
        panel.delta.setValue(20)
        panel.apply_button.click()
        self.wait()
        panel.promote_button.click()
        panel.negative_button.click()
        panel.apply_button.click()
        self.wait()
        result = panel.state.result
        self.win.fourier_button.click()
        self.wait()
        dialog = self.win.fourier
        self.assertEqual(dialog.channel.count(), 1)
        self.assertEqual(dialog.analysis.plane[0, 0], 120)
        dialog.reject()
        self.assertIs(panel.state.result, result)
        self.assertTrue(panel.state.can_promote)
        self.assertEqual(result[0, 0], 135)
        np.testing.assert_array_equal(panel.state.original, image)

    def test_cancel_replace_and_close(self):
        self.win._loaded("Ceros", np.zeros((256, 256), dtype=np.uint8))
        self.win.fourier_button.click()
        dialog = self.win.fourier
        dialog.method.setCurrentIndex(dialog.method.findData("dft"))
        dialog.run.click()
        self.assertTrue(dialog.cancel.isEnabled())
        dialog.cancel.click()
        self.wait()
        self.assertIsNone(dialog.analysis)
        self.assertFalse(dialog.detail.isEnabled())
        dialog.run.click()
        dialog.region.setCurrentIndex(3)
        dialog.method.setCurrentIndex(0)
        dialog.run.click()
        self.wait()
        self.assertEqual(dialog.analysis.plane.shape, (32, 32))
        self.assertEqual(dialog.analysis.maximum, 0)
        dialog.run.click()
        dialog.reject()
        self.win.generate("bars", 9, 2)
        self.wait()
        self.assertIsNone(self.win.fourier)
        self.assertEqual(self.win.session.original.shape, (2, 9, 3))

    def test_missing_region_can_be_reselected(self):
        dialog = self.open(np.zeros((16, 16), dtype=np.uint8))
        dialog.region.setCurrentIndex(-1)
        self.assertIsNone(dialog.analysis)
        self.assertFalse(dialog.run.isVisible())
        dialog.region.setCurrentIndex(0)
        self.assertTrue(dialog.run.isVisible())
        dialog.run.click()
        self.wait()
        self.assertIsNotNone(dialog.analysis)

    def test_limits_and_odd_center(self):
        data = np.zeros((521, 831), dtype=np.uint8)
        data[4, 159] = 55
        center = center_region(data, regions(831, 521)[0])
        self.assertEqual(center.shape, (512, 512))
        self.assertEqual(center[0, 0], 55)
        with self.assertRaises(ValueError):
            center_region(data, (831, 521))
        self.assertIn((4, 2), regions(5, 3))
