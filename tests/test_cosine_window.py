"""Pruebas del laboratorio de coseno desde Fourier y Experimentos."""

import os
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import numpy as np
from PyQt6.QtWidgets import QApplication

from image_processing.adapters.waves import waves
from image_processing.app.window import MainWindow
from image_processing.lab.dct_study import render
from image_processing.operations.dct_compression import prepare
from validation.checks import wait
from validation.reference import select


class CosineWindowTests(unittest.TestCase):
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

    def open(self, dialog):
        dialog.cosine.click()
        wait(self.worker, "coseno")
        d = dialog.study
        self.assertIsNotNone(d.data, d.summary.text())
        return d

    def test_comparison_and_figure(self):
        f = self.fourier()
        source = f.analysis.plane.copy()
        d = self.open(f)
        self.assertFalse(d.can_chain)
        self.assertEqual([v.result.count for v in d.data], [384, 384])
        cached = d.prepared
        d.images[0].zoom_in()
        self.assertEqual(d.images[0].zoom_factor, d.images[1].zoom_factor)
        select(d.mode, "mask")
        d.images[1].pixelSelected.emit(10, 17)
        self.assertIn("Bloque [1, 2]", d.readout.text())
        self.assertIn(f"{cached.global_coefficients[17, 10]:+.6g}", d.readout.text())
        select(d.mode, "error")
        self.assertIn("(10, 17)", d.readout.text())
        select(d.topic, "figure")
        wait(self.worker, "figura 6.17")
        self.assertEqual(len(d.data), 1)
        self.assertEqual(d.data[0].result.count, 410)
        select(d.topic, "compare")
        d.percent.setValue(80)
        d.percent.setValue(100)
        wait(self.worker, "última máscara")
        self.assertIs(d.prepared, cached)
        for view in d.data:
            np.testing.assert_array_equal(view.image, source)
            self.assertFalse(view.error.any())
        d.reject()
        self.assertIsNone(f.study)
        np.testing.assert_array_equal(f.analysis.plane, source)

    def test_cancel_retry_and_close(self):
        f = self.fourier(True)
        original = self.win.experiment.state.input.copy()
        f.cosine.click()
        d = f.study
        d.cancel.click()
        wait(self.worker, "cancelación")
        self.assertIsNone(d.data)
        d.retry.click()
        wait(self.worker, "reintento")
        self.assertTrue(d.promote[0].isEnabled())
        d.percent.setValue(25)
        self.assertFalse(d.promote[0].isEnabled())
        select(d.topic, "profile")
        wait(self.worker, "descarte")
        self.assertIsNone(d.data)
        select(d.topic, "compare")
        self.win._error("prueba")
        self.assertIn("prueba", d.summary.text())
        self.assertFalse(d.promote[1].isEnabled())
        d.retry.click()
        f.reject()
        wait(self.worker, "cierre")
        np.testing.assert_array_equal(self.win.experiment.state.input, original)

    def test_complete_channel_only(self):
        f = self.fourier(True)
        select(f.channel, "g")
        self.assertFalse(f.cosine.isEnabled())
        f.run.click()
        wait(self.worker, "verde")
        d = self.open(f)
        np.testing.assert_array_equal(d.plane, self.win.session.original[:, :, 1])
        for mode in ("mask", "error"):
            select(d.mode, mode)
            self.assertFalse(any(b.isEnabled() for b in d.promote))
        select(d.mode, "image")
        expected = d.data[1].image.copy()
        d.promote[1].click()
        self.assertIsNone(self.win.fourier)
        wait(self.worker, "histograma")
        np.testing.assert_array_equal(self.win.experiment.state.input, expected)

    def test_crop_cannot_replace_input(self):
        f = self.fourier(True)
        select(f.region, (8, 8))
        f.run.click()
        wait(self.worker, "recorte")
        d = self.open(f)
        self.assertFalse(d.can_chain)
        self.assertFalse(any(b.isEnabled() for b in d.promote))
        select(d.topic, "noise")
        self.assertIsNone(d.data)

    def test_display_error_and_single_pixel(self):
        for shape in ((1, 1), (9, 13)):
            source = np.zeros(shape, dtype=np.uint8)
            source[0, 0] = 255
            views = render(prepare(source), 10, False)
            for view in views:
                self.assertEqual(view.image.shape, shape)
                for y, x in np.ndindex(shape):
                    delta = abs(float(view.result.restored[y, x]) - int(source[y, x]))
                    self.assertEqual(view.error[y, x], min(255, int(4*delta + .5)))
