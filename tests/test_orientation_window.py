"""Interacción, selección y vigencia de resultados de 9B."""

import os
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import numpy as np
from PyQt6.QtWidgets import QApplication

from image_processing.adapters.waves import waves
from image_processing.app.window import MainWindow
from validation.checks import wait
from validation.reference import select


class OrientationWindowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.win = MainWindow()
        self.addCleanup(self.win.close)
        self.win.show()
        self.win._loaded("Ondas", waves(64, 64))
        self.worker = self.win.worker

    def open(self, experiment=False, crop=False):
        if experiment:
            self.win.experiment_button.click()
        self.win.fourier_button.click()
        wait(self.worker, "Fourier")
        self.f = self.win.fourier
        select(self.f.channel, "g")
        if crop:
            select(self.f.region, (8, 8))
        self.assertFalse(self.f.bands.isEnabled())
        self.f.run.click()
        wait(self.worker, "canal")
        self.f.bands.click()
        wait(self.worker, "bandas")
        return self.f.study

    def test_defaults_and_rotation(self):
        d = self.open()
        self.assertFalse(d.can_chain)
        self.assertEqual((d.frequency.value(), d.width_band.value()), (.125, .025))
        np.testing.assert_array_equal(d.analysis.plane, self.win.session.original[:, :, 1])
        self.assertAlmostEqual(d.data.gain[0, 8], 1)
        d.images[1].pixelSelected.emit(40, 32)
        self.assertIn("(8, 0)", d.readout.text())
        d.angle.setValue(45)
        d.angle.setValue(90)
        wait(self.worker, "último ángulo")
        self.assertAlmostEqual(d.data.gain[8, 0], 1)
        self.assertLess(d.data.gain[0, 8], 1e-8)
        d.images[3].pixelSelected.emit(3, 5)
        self.assertIn("Rechazo", d.readout.text())
        d.images[3].zoom_in()
        self.assertEqual(d.images[0].zoom_factor, d.images[3].zoom_factor)
        self.assertNotEqual(d.images[0].zoom_factor, d.images[1].zoom_factor)

    def test_gabor_and_reference(self):
        d = self.open(True)
        before = self.win.experiment.state.input.copy()
        select(d.topic, "gabor")
        wait(self.worker, "Gabor")
        self.assertFalse(d.promote.isEnabled())
        self.assertIsNone(d.data.gain)
        d.images[1].pixelSelected.emit(5, 6)
        self.assertIn("Imaginaria", d.readout.text())
        d.width_gabor.setValue(5)
        select(d.topic, "signals")
        wait(self.worker, "descarte")
        self.assertIsNone(d.data)
        select(d.signals.case, "tuning")
        select(d.signals.rate, 1600)
        self.assertEqual(d.signals.center.value(), 8)
        d.reject()
        self.assertIsNone(self.f.study)
        np.testing.assert_array_equal(self.win.experiment.state.input, before)

    def test_promote_current_notch_only(self):
        d = self.open(True)
        self.assertTrue(d.promote.isEnabled())
        d.frequency.setValue(.25)
        self.assertFalse(d.promote.isEnabled())
        d.cancel.click()
        wait(self.worker, "cancelar")
        self.assertIsNone(d.data)
        d.retry.click()
        wait(self.worker, "recalcular")
        expected = d.data.images[2].copy()
        d.promote.click()
        wait(self.worker, "encadenar")
        np.testing.assert_array_equal(self.win.experiment.state.input, expected)
        self.assertIsNone(self.win.fourier)

    def test_crop_failure_and_close(self):
        d = self.open(True, True)
        self.assertFalse(d.promote.isEnabled())
        d.angle.setValue(135)
        self.win._error("simulado")
        self.assertIn("simulado", d.summary.text())
        d.retry.click()
        self.f.reject()
        wait(self.worker, "salida")
        self.assertIsNone(self.win.fourier)
