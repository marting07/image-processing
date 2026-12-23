"""La selección se comparte y solo se promueven resultados completos y vigentes."""

import os
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import numpy as np
from PyQt6.QtWidgets import QApplication

from image_processing.adapters.waves import waves
from image_processing.app.window import MainWindow
from validation.checks import wait
from validation.reference import select


class MembraneWindowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.win = MainWindow()
        self.addCleanup(self.win.close)
        self.win.show()
        self.worker = self.win.worker

    def open(self, experiment=False, crop=False):
        self.win._loaded("Ondas", waves(64, 64))
        if experiment:
            self.win.experiment_button.click()
        self.win.fourier_button.click()
        wait(self.worker, "Fourier")
        self.f = self.win.fourier
        select(self.f.channel, "g")
        if crop:
            select(self.f.region, (8, 8))
            select(self.f.method, "dft")
        self.assertFalse(self.f.membrane.isEnabled())
        self.f.run.click()
        wait(self.worker, "canal")
        self.f.membrane.click()
        wait(self.worker, "membrana")
        return self.f.study

    def test_pixel_frequency_and_cache(self):
        d = self.open()
        self.assertFalse(d.can_chain)
        np.testing.assert_array_equal(d.plane, self.win.session.original[:, :, 1])
        self.assertIs(d.spectrum, self.f.analysis.coefficients)
        d.frames[1].pixelSelected.emit(9, 5)
        d.frames[3].pixelSelected.emit(31, 32)
        self.assertEqual(d.pixel, (9, 5))
        self.assertIn("(-1, 0)", d.gain.text())
        d.frames[2].zoom_in()
        self.assertEqual(d.frames[0].zoom_factor, d.frames[2].zoom_factor)
        first = d.data
        select(d.mode, "signal")
        select(d.mode, "image")
        self.assertIs(d.data, first)
        d.weight.setValue(10)
        d.weight.setValue(0)
        wait(self.worker, "identidad")
        np.testing.assert_array_equal(d.data.image, d.plane)
        self.assertEqual(d.frequency, (31, 32))
        self.assertIn("(9, 5)", d.sample.text())

    def test_signal_and_explicit_promotion(self):
        d = self.open(True)
        self.assertTrue(d.promote.isEnabled())
        d.weight.setValue(1000)
        select(d.mode, "signal")
        wait(self.worker, "descartar cálculo anterior")
        self.assertFalse(d.promote.isEnabled())
        self.assertAlmostEqual(d.signal.gains[2][0], 1/4001)
        select(d.signal.scene, "row")
        d.signal.row.setValue(7)
        np.testing.assert_array_equal(d.signal.traces[0], d.plane[7])
        d.weight.setValue(.1)
        select(d.mode, "image")
        wait(self.worker, "restablecer solución")
        self.assertEqual(d.computed_weight, .1)
        expected = d.data.image.copy()
        d.promote.click()
        wait(self.worker, "encadenar")
        np.testing.assert_array_equal(self.win.experiment.state.input, expected)
        self.assertIsNone(self.win.fourier)

    def test_events_and_gaussian_updates(self):
        d = self.open(True)
        select(d.mode, "probability")
        p = d.probability
        self.assertFalse(d.promote.isEnabled())
        self.assertEqual(p.result.a_given_b, .4)
        self.assertAlmostEqual(p.post[0], .5)
        p._preset((1, 1, 1, 1))
        self.assertTrue(p.result.independent)
        p._preset((0, 2, 0, 1))
        self.assertIsNone(p.result.a_given_b)
        self.assertEqual(p.post, (0, 1))
        p._preset((0, 0, 1, 1))
        self.assertIsNone(p.post)
        p._preset((0, 0, 0, 0))
        self.assertIsNone(p.result)
        self.assertEqual(p.estimate, (3, 2.25))
        p.prior.setValue(3)
        self.assertEqual(p.estimate, (3, 3))
        self.assertAlmostEqual(p.traces[0][520], 1)
        self.assertAlmostEqual(p.traces[1][520], 1)

    def test_crop_cancel_and_failure(self):
        d = self.open(True, True)
        self.assertFalse(d.promote.isEnabled())
        self.assertEqual(d.method, "dft")
        d.weight.setValue(1000)
        d.cancel.click()
        wait(self.worker, "cancelar")
        self.assertIsNone(d.data)
        d.retry.click()
        wait(self.worker, "reintentar")
        self.assertLess(d.data.solution.max_residual, 1e-7)
        d.weight.setValue(0)
        self.win._error("simulado")
        self.assertIn("simulado", d.summary.text())
        self.assertIsNone(d.data)
        d.retry.click()
        self.f.reject()
        wait(self.worker, "salir")
        self.assertIsNone(self.win.fourier)
