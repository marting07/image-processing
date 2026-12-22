"""Práctica de convolución y correlación con el proceso real y datos sintéticos."""

import os
from time import monotonic
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import numpy as np
from PyQt6.QtCore import QTimer
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication

from image_processing.app.window import MainWindow
from image_processing.lab.kernels import RELIEF
from image_processing.operations.convolution import Kernel


class KernelWindowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def open_panel(self, image):
        self.window = MainWindow()
        self.addCleanup(self.window.close)
        self.window.show()
        self.window._loaded("Sintética", image)
        self.window.experiment_button.click()
        self.panel = self.window.experiment
        self.panel.kernel_button.click()
        self.controls = self.panel.kernel_controls
        self.assertTrue(self.controls.isVisible())
        self.assertFalse(self.panel.delta.isVisible())
        return self.panel

    def wait(self, ready):
        deadline = monotonic() + 15
        while monotonic() < deadline:
            if self.window.worker.future is None and ready():
                return
            QTest.qWait(10)
        self.fail(self.window.status.text())

    def apply(self):
        self.panel.apply_button.click()
        self.wait(lambda: self.panel.promote_button.isEnabled())
        return self.panel.state.result

    def test_impulse_changes_orientation_and_restores_chain(self):
        image = np.zeros((5, 5), dtype=np.uint8)
        image[2, 2] = 180
        panel = self.open_panel(image)
        panel.histogram_button.click()
        self.controls.preset.setCurrentText("Asimétrico")
        expected = [[4, 8, 12], [16, 20, 24], [28, 32, 36]]
        np.testing.assert_array_equal(self.apply()[1:4, 1:4], expected)
        self.assertEqual(panel.counts[1][0][0], 16)
        self.controls.method.setCurrentIndex(self.controls.method.findData("correlation"))
        self.assertFalse(panel.promote_button.isEnabled())
        self.assertFalse(panel.detail_button.isEnabled())
        self.wait(lambda: panel.state.preview is not None)
        self.assertFalse(panel.state.can_promote)
        rotated = [[36, 32, 28], [24, 20, 16], [12, 8, 4]]
        np.testing.assert_array_equal(panel.state.preview[1:4, 1:4], rotated)
        np.testing.assert_array_equal(self.apply()[1:4, 1:4], rotated)
        panel.promote_button.click()
        panel.intensity_button.click()
        panel.negative_button.click()
        self.assertEqual(self.apply()[1, 1], 219)
        panel.reset_button.click()
        panel.kernel_button.click()
        self.assertEqual(panel.state.kernel, RELIEF)
        self.assertEqual(panel.state.kernel_method, "convolution")
        np.testing.assert_array_equal(panel.state.input, image)

    def test_custom_editor_accept_cancel_and_reset(self):
        panel = self.open_panel(np.array([[[10, 20, 30]]], dtype=np.uint8))
        self.controls.preset.setCurrentText("Identidad")
        result = self.apply()

        def edit(accept):
            editor = self.app.activeModalWidget()
            editor.weights[4].setValue(-2)
            editor.divisor.setValue(2)
            editor.offset.setValue(100)
            (editor.confirm if accept else editor.cancel).click()

        QTimer.singleShot(50, lambda: edit(False))
        self.controls.edit_button.click()
        self.assertIs(panel.state.result, result)
        self.assertTrue(panel.state.can_promote)
        QTimer.singleShot(50, lambda: edit(True))
        self.controls.edit_button.click()
        self.assertFalse(panel.state.can_promote)
        self.assertEqual(self.controls.preset.currentText(), "Personalizado")
        np.testing.assert_array_equal(self.apply(), [[[90, 80, 70]]])
        self.controls.preset.setCurrentText("Binomial")
        self.controls.preset.setCurrentText("Personalizado")
        np.testing.assert_array_equal(self.apply(), [[[90, 80, 70]]])
        panel.reset_button.click()
        self.assertEqual(self.controls.preset.findText("Personalizado"), -1)

    def test_preview_center_uses_full_window_and_matches_detail(self):
        image = np.zeros((1, 641), dtype=np.uint8)
        image[0, 513] = 90
        panel = self.open_panel(image)
        self.controls.preset.setCurrentText("Media")
        self.controls.border.setCurrentIndex(self.controls.border.findData("zero"))
        self.wait(lambda: panel.state.preview is not None)
        preview = panel.state.preview
        self.assertEqual(preview[0, 256], 10)
        panel.right.pixelSelected.emit(256, 0)
        readings = []

        def read():
            dialog = self.app.activeModalWidget()
            readings.append((dialog.heading.text(), dialog.summary.text()))
            dialog.accept()

        QTimer.singleShot(50, read)
        panel.detail_button.click()
        self.assertIn("[0, 512]", readings[0][0])
        self.assertTrue(readings[0][1].endswith("Gris = 10"))
        np.testing.assert_array_equal(self.apply()[:, ::2], preview)

    def test_cancel_and_reject_stale_response(self):
        original = np.array([[10, 20, 30]], dtype=np.uint8)
        panel = self.open_panel(original)
        self.controls.preset.setCurrentText("Identidad")
        result = self.apply()
        self.controls.preset.setCurrentText("Media")
        panel.apply_button.click()
        panel.cancel_button.click()
        self.wait(lambda: not panel.cancel_button.isEnabled())
        self.assertIs(panel.state.result, result)
        self.assertFalse(panel.state.can_promote)
        state = panel.state
        token = state.begin(preview=False)
        state.configure_kernel("correlation", RELIEF, "reflect")
        self.assertFalse(state.complete(token, original))
        for args in (("invalid", RELIEF, "zero"), ("convolution", Kernel(((1,),)), "zero"),
                     ("convolution", RELIEF, "invalid")):
            with self.assertRaises(ValueError):
                state.configure_kernel(*args)
        self.assertEqual((state.kernel_method, state.border), ("correlation", "reflect"))
