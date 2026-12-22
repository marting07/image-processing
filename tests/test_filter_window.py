"""El filtrado parte del análisis vigente y solo encadena por acción explícita."""

import os
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import numpy as np
from PyQt6.QtCore import QTimer
from PyQt6.QtWidgets import QApplication

from image_processing.app.window import MainWindow
from validation.checks import wait


class FilterWindowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.win = MainWindow()
        self.addCleanup(self.win.close)
        self.win.show()
        self.image = np.zeros((8, 16, 3), dtype=np.uint8)
        self.image[1, 5] = (250, 100, 10)
        self.win._loaded("RGB", self.image)

    def open(self, experiment=True):
        if experiment:
            self.win.experiment_button.click()
        self.win.fourier_button.click()
        wait(self.win.worker, "Fourier")
        self.f = self.win.fourier
        self.f.filter_button.click()
        wait(self.win.worker, "filtrado")
        return self.f.filter_dialog

    def test_inspect_negative_gain_from_viewer(self):
        p = self.open(False)
        self.assertFalse(p.promote.isVisible())
        p.family.setCurrentIndex(p.family.findData("mean"))
        p.size.setCurrentIndex(p.size.findData(3))
        self.assertIsNone(p.data)
        self.assertFalse(p.detail.isEnabled())
        p.run.click()
        wait(self.win.worker, "media")
        p.compare.click()
        self.assertIn("espacial", p.first.text())
        p.mask.pixelSelected.emit(0, 4)
        self.assertEqual((p.u, p.v), (8, 0))
        self.assertIn("-0.333333", p.frequency.text())
        p.output.pixelSelected.emit(5, 1)
        readings = []

        def inspect():
            detail = self.app.activeModalWidget()
            readings.append((detail.factors.text(), detail.term.text()))
            detail.reject()

        QTimer.singleShot(50, inspect)
        p.detail.click()
        self.assertIn("-0.333333", readings[0][0])
        self.assertIn("(5, 1)", readings[0][1])
        p.reject()
        self.assertIsNone(self.f.filter_dialog)
        self.assertTrue(self.f.filter_button.isEnabled())

    def test_promote_only_displayed_image_and_restore_rgb(self):
        p = self.open()
        panel = self.win.experiment
        p.band.setCurrentIndex(1)
        self.assertFalse(p.promote.isEnabled())
        p.run.click()
        wait(self.win.worker, "altas")
        output = p.data.output.copy()
        self.assertEqual(output[7, 15], 128)
        self.assertEqual(panel.state.steps, 0)
        p.promote.click()
        wait(self.win.worker, "encadenamiento")
        self.assertIsNone(self.win.fourier)
        self.assertEqual(panel.state.steps, 1)
        np.testing.assert_array_equal(panel.state.input, output)
        self.assertFalse(panel.state.input.flags.writeable)
        panel.reset_button.click()
        np.testing.assert_array_equal(panel.state.input, self.image)

    def test_crop_cancel_and_replace_do_not_change_chain(self):
        p = self.open()
        p.reject()
        self.f.region.setCurrentIndex(1)
        self.assertFalse(self.f.filter_button.isEnabled())
        self.f.channel.setCurrentIndex(self.f.channel.findData("g"))
        self.f.method.setCurrentIndex(self.f.method.findData("compare"))
        self.f.run.click()
        wait(self.win.worker, "región")
        self.f.filter_button.click()
        p = self.f.filter_dialog
        self.assertFalse(p.promote.isVisible())
        p.cancel.click()
        wait(self.win.worker, "cancelación")
        self.assertIsNone(p.data)
        p.run.click()
        p.family.setCurrentIndex(p.family.findData("butterworth"))
        self.assertFalse(p.compare.isVisible())
        self.assertTrue(p.order.isVisible())
        p.order.setValue(5)
        p.run.click()
        wait(self.win.worker, "reemplazo")
        self.assertIsNone(p.data.spatial)
        self.assertEqual(p.data.filtered[0, 0], 100)
        p.run.click()
        self.f.reject()
        wait(self.win.worker, "cierre")
        self.assertIsNone(self.win.fourier)
        self.assertEqual(self.win.experiment.state.steps, 0)
        np.testing.assert_array_equal(self.win.experiment.state.input, self.image)
