"""Controles y lectura de las gráficas de bandas 1D."""

import os
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PyQt6.QtWidgets import QApplication

from image_processing.app.band_signals import BandSignals


class BandSignalsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.panel = BandSignals()
        self.addCleanup(self.panel.close)
        self.panel.resize(1080, 595)
        self.panel.show()

    def test_select_and_retune(self):
        panel = self.panel
        self.assertEqual(panel.case.currentData(), "mix")
        self.assertFalse(panel.rate.isVisible())
        panel.time.sampleSelected.emit(12)
        panel.frequency.sampleSelected.emit(32 - 4)
        self.assertIn("k = -4 · -4 Hz", panel.frequency_label.text())
        self.assertIn("-4 → 0.5,", panel.frequency.accessibleDescription())
        panel.center.setValue(4)
        self.assertIn("-4 → 0.5, 1, 0", panel.frequency.accessibleDescription())
        self.assertIn("n = 12", panel.time_label.text())

    def test_adjust_and_restore(self):
        panel = self.panel
        panel.case.setCurrentIndex(panel.case.findData("gaussian"))
        self.assertAlmostEqual(panel.center.value(), 5.092958)
        self.assertIn("Paso 0.15354", panel.metrics.text())
        panel.sigma.setValue(2)
        self.assertIn("Paso 0.17923", panel.metrics.text())
        panel.reset.click()
        self.assertEqual(panel.sigma.value(), .5)
        self.assertIn("Paso 0.15354", panel.metrics.text())

    def test_sampling_and_switch_to_shorter_example(self):
        panel = self.panel
        panel.case.setCurrentIndex(panel.case.findData("tuning"))
        self.assertTrue(panel.rate.isVisible())
        self.assertEqual(panel.center.value(), 16)
        panel.rate.setCurrentIndex(panel.rate.findData(1600))
        self.assertEqual(panel.center.value(), 8)
        self.assertIn("k = 8 · 100 Hz", panel.frequency_label.text())
        panel.frequency.sampleSelected.emit(127)
        panel.time.sampleSelected.emit(127)
        panel.center.setValue(64)
        panel.case.setCurrentIndex(panel.case.findData("mix"))
        self.assertEqual(panel.center.maximum(), 32)
        self.assertEqual(panel.center.value(), 12)
        self.assertIn("k = 12 · 12 Hz", panel.frequency_label.text())
