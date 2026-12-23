"""Prácticas de 8C desde Fourier sobre un plano sintético."""

from math import pi
import os
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import numpy as np
from PyQt6.QtWidgets import QApplication

from image_processing.adapters.waves import waves
from image_processing.app.window import MainWindow
from validation.checks import wait
from validation.reference import select


class SamplingWindowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.win = MainWindow()
        self.addCleanup(self.win.close)
        self.win.show()
        self.win._loaded("Ondas", waves(64, 64))
        self.win.fourier_button.click()
        self.f = self.win.fourier
        wait(self.win.worker, "FFT")

    def open(self):
        self.f.sampling.click()
        return self.f.study

    def test_grid_replacement_and_return(self):
        result = self.f.analysis
        before = result.plane.copy()
        d = self.open()
        select(d.factor, 8)
        d.offset.setValue(7)
        select(d.size, 32)
        d.canvas.pixelSelected.emit(63, 0)
        wait(d.worker, "recorte")
        self.assertEqual((d.left, d.top), (32, 0))
        np.testing.assert_array_equal(d.data.values.raw, before[7:32:8, 39:64:8])
        d.images[0].pixelSelected.emit(0, 0)
        self.assertIn("(39, 7)", d.readout.text())
        d.images[1].pixelSelected.emit(3, 3)
        self.assertIn("(63, 31)", d.readout.text())
        select(d.factor, 2)
        self.assertEqual(d.offset.value(), 1)
        d.reject()
        wait(self.win.worker, "salida")
        self.assertIs(self.f.analysis, result)
        self.assertIsNone(self.f.study)
        np.testing.assert_array_equal(result.plane, before)

    def test_active_channel_and_small_region(self):
        select(self.f.channel, "g")
        self.assertFalse(self.f.sampling.isEnabled())
        self.f.run.click()
        wait(self.win.worker, "canal verde")
        d = self.open()
        wait(d.worker, "rejilla")
        np.testing.assert_array_equal(d.data.values.raw, self.win.session.original[::2, ::2, 1])
        d.reject()
        select(self.f.region, (8, 8))
        self.f.run.click()
        wait(self.win.worker, "plano pequeño")
        d = self.open()
        self.assertEqual(d.topic.currentData(), "nyquist")
        self.assertEqual(d.topic.findData("image"), -1)

    def test_profile_and_sparse_spectrum(self):
        d = self.open()
        select(d.topic, "profile")
        select(d.factor, 8)
        d.plots[0].sampleSelected.emit(10)
        self.assertIn("—", d.legends[1].text())
        d.plots[1].sampleSelected.emit(2)
        self.assertIn("= 3", d.legends[0].text())
        select(d.topic, "rebuild")
        d.offset.setValue(5)
        x, y = d.data.first.series
        self.assertEqual(x[5::8], y[5::8])
        wait(d.worker, "descarte del mapa")
        self.assertEqual(d.data.first.series[0], x)

    def test_alias_and_phase(self):
        d = self.open()
        select(d.topic, "nyquist")
        original, alias = d.data.first.series
        self.assertNotAlmostEqual(original[8], alias[8])
        for i in d.data.marks:
            self.assertAlmostEqual(original[i], alias[i])
        select(d.step, 10)
        self.assertAlmostEqual(d.data.second.series[0][0], 1)
        select(d.phase, pi/2)
        self.assertLess(max(d.data.second.series[0]), 1e-9)
        select(d.step, 6)
        self.assertAlmostEqual(d.data.second.series[0][20], 0.5)

    def test_combs_and_copies(self):
        d = self.open()
        select(d.topic, "comb")
        select(d.period, 15)
        self.assertAlmostEqual(d.data.second.series[0][10], 10)
        select(d.topic, "lines")
        select(d.rate, 16)
        self.assertEqual(d.data.second.axis, (-32, -16, 0, 16, 32))
        self.assertEqual(d.data.first.series[1], (0.5, 0, 0, 0, -0.5))
        select(d.topic, "copies")
        for rate, expected in ((24, .25), (16, .25), (12, .5)):
            select(d.rate, rate)
            self.assertEqual(d.data.second.series[0][168], expected)

    def test_sinc_window(self):
        d = self.open()
        select(d.topic, "sinc")
        select(d.radius, 384)
        self.assertAlmostEqual(d.data.first.series[1][24], .927394630)
        select(d.truncation, "book")
        self.assertFalse(d.radius.isVisible())
        self.assertAlmostEqual(d.data.first.series[1][24], .928864338)
        self.assertEqual(max(d.data.second.series[0][::16]), 0)
        select(d.topic, "rebuild")
        self.assertTrue(d.radius.isVisible())

    def test_failure_and_close(self):
        d = self.open()
        self.win.worker.failed.emit("Error simulado")
        self.assertIsNone(d.data)
        self.assertIn("Error simulado", d.status.text())
        self.assertIsNotNone(self.f.analysis)
        select(d.factor, 4)
        self.f.reject()
        self.assertIsNone(self.win.fourier)
