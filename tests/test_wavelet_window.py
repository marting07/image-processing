"""Visor 8E desde el plano activo de Fourier."""

import os
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import numpy as np
from PyQt6.QtWidgets import QApplication

from image_processing.adapters.waves import waves
from image_processing.app.window import MainWindow
from validation.checks import wait
from validation.reference import select


class WaveletWindowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.win = MainWindow()
        self.addCleanup(self.win.close)
        self.win.show()
        self.win._loaded("Ondas", waves(64, 64))
        self.worker = self.win.worker

    def fourier(self, experiment=False):
        if experiment:
            self.win.experiment_button.click()
        self.win.fourier_button.click()
        wait(self.worker, "FFT")
        return self.win.fourier

    def open(self, f):
        f.wavelets.click()
        wait(self.worker, "TDW")
        d = f.study
        self.assertIsNotNone(d.data, d.summary.text())
        return d

    def test_figure_and_details(self):
        f = self.fourier()
        analysis = f.analysis
        d = self.open(f)
        self.assertFalse(d.can_chain)
        self.assertEqual(d.data.views[0].result.count, 1024)
        d.levels.setValue(2)
        d.levels.setValue(3)
        wait(self.worker, "último nivel")
        self.assertEqual(d.data.views[0].result.count, 64)
        d.images[1].pixelSelected.emit(8, 0)
        self.assertIn("Hx · nivel 3", d.readout.text())
        self.assertIn("descartado", d.readout.text())
        select(d.keep, "Hx")
        wait(self.worker, "detalle horizontal")
        self.assertIn("retenido", d.readout.text())
        d.images[2].pixelSelected.emit(45, 22)
        self.assertEqual(d.position, (8, 0))
        self.assertEqual(d.pixel, (45, 22))
        d.reject()
        self.assertIs(f.analysis, analysis)
        self.assertIsNone(f.study)

    def test_comparison_and_chain(self):
        f = self.fourier(True)
        select(f.channel, "r")
        self.assertFalse(f.wavelets.isEnabled())
        f.run.click()
        wait(self.worker, "canal rojo")
        d = self.open(f)
        np.testing.assert_array_equal(d.plane, self.win.session.original[:, :, 0])
        select(d.topic, "compare")
        wait(self.worker, "Haar y coseno")
        cache = d.prepared
        self.assertIsNotNone(cache)
        d.images[2].zoom_in()
        self.assertEqual(d.images[0].zoom_factor, d.images[2].zoom_factor)
        for mode in ("mask", "error"):
            select(d.mode, mode)
            d.images[1].pixelSelected.emit(31, 18)
            self.assertIn("Bloques", d.readout.text())
            self.assertFalse(d.promote.isEnabled())
        select(d.mode, "image")
        d.levels.setValue(2)
        self.assertFalse(d.promote.isEnabled())
        wait(self.worker, "nuevo presupuesto")
        self.assertIs(cache, d.prepared)
        self.assertEqual([v.result.count for v in d.data.views], [256]*3)
        expected = d.data.views[0].image.copy()
        d.promote.click()
        wait(self.worker, "histograma")
        self.assertIsNone(self.win.fourier)
        np.testing.assert_array_equal(self.win.experiment.state.input, expected)

    def test_cancellation_and_signal(self):
        f = self.fourier(True)
        before = self.win.experiment.state.input.copy()
        f.wavelets.click()
        d = f.study
        d.cancel.click()
        wait(self.worker, "cancelación")
        self.assertIsNone(d.data)
        d.retry.click()
        wait(self.worker, "reintento")
        self.assertTrue(d.promote.isEnabled())
        select(d.topic, "compare")
        select(d.topic, "signal")
        wait(self.worker, "descarte")
        self.assertIsNone(d.data)
        self.assertFalse(d.promote.isEnabled())
        select(d.signal.ending, 10)
        self.assertEqual(d.signal.graph.series[1][-1], 10)
        select(d.topic, "figure")
        self.win._error("fallo simulado")
        self.assertIn("fallo simulado", d.summary.text())
        self.assertFalse(d.promote.isEnabled())
        d.retry.click()
        f.reject()
        wait(self.worker, "cierre")
        np.testing.assert_array_equal(self.win.experiment.state.input, before)

    def test_crop_cannot_be_chained(self):
        f = self.fourier(True)
        select(f.region, (8, 8))
        f.run.click()
        wait(self.worker, "recorte")
        d = self.open(f)
        self.assertFalse(d.can_chain)
        self.assertFalse(d.promote.isEnabled())
