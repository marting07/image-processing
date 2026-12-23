"""Interacción, selección y vigencia de resultados de 9C."""

import os
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import numpy as np
from PyQt6.QtWidgets import QApplication

from image_processing.adapters.waves import waves
from image_processing.app.window import MainWindow
from validation.checks import wait
from validation.reference import select


class RestorationWindowTests(unittest.TestCase):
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
        self.assertFalse(self.f.wiener.isEnabled())
        self.f.run.click()
        wait(self.worker, "canal")
        self.f.wiener.click()
        wait(self.worker, "Wiener")
        return self.f.study

    def test_observation_and_selection(self):
        d = self.open()
        self.assertFalse(d.can_chain)
        ex = d.experiment
        np.testing.assert_array_equal(ex.original, self.win.session.original[:, :, 1])
        d.images[2].pixelSelected.emit(6, 3)
        select(d.mode, "gain")
        d.images[1].pixelSelected.emit(30, 32)
        self.assertIn("(-2, 0)", d.readout.text())
        d.images[1].zoom_in()
        self.assertEqual(d.images[0].zoom_factor, d.images[1].zoom_factor)
        select(d.operator, "constant")
        d.strength.setValue(.1)
        wait(self.worker, "última ganancia")
        self.assertIs(ex, d.experiment)
        self.assertAlmostEqual(d.data.gain[0, 0], 1/1.1)
        self.assertEqual(d.frequency, (30, 32))
        select(d.mode, "error")
        self.assertIn("(6, 3)", d.readout.text())
        d.seed.setValue(77)
        wait(self.worker, "otra semilla")
        self.assertFalse(np.array_equal(ex.observed, d.experiment.observed))
        d.seed.setValue(76)
        wait(self.worker, "repetición")
        np.testing.assert_array_equal(ex.observed, d.experiment.observed)

    def test_promote_only_current_reconstruction(self):
        d = self.open(True)
        self.assertTrue(d.promote.isEnabled())
        select(d.mode, "error")
        self.assertFalse(d.promote.isEnabled())
        select(d.mode, "image")
        d.sigma.setValue(0)
        self.assertFalse(d.promote.isEnabled())
        d.cancel.click()
        wait(self.worker, "cancelar")
        self.assertIsNone(d.data)
        d.retry.click()
        wait(self.worker, "reintentar")
        expected = d.data.evaluation.image.copy()
        d.promote.click()
        wait(self.worker, "encadenar")
        np.testing.assert_array_equal(self.win.experiment.state.input, expected)
        self.assertIsNone(self.win.fourier)

    def test_crop_and_failure(self):
        d = self.open(True, True)
        self.assertFalse(d.promote.isEnabled())
        select(d.kind, "mean")
        self.win._error("simulado")
        self.assertIsNone(d.data)
        self.assertIn("simulado", d.summary.text())
        d.retry.click()
        self.f.reject()
        wait(self.worker, "salida")
        self.assertIsNone(self.win.fourier)
