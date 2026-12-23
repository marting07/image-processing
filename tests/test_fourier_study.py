"""Práctica 8B sobre datos sintéticos, sin depender de imágenes externas."""

import os
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import numpy as np
from PyQt6.QtWidgets import QApplication

from image_processing.adapters.waves import waves
from image_processing.app.window import MainWindow
from image_processing.lab.fourier_study import patch, planes, profile
from image_processing.operations.fourier_identities import IDENTITIES
from image_processing.operations.fourier_pairs import PAIRS
from validation.checks import wait
from validation.reference import select


class FourierStudyTests(unittest.TestCase):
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
        self.active = self.f.analysis
        self.f.explore.click()
        self.d = self.f.study

    def test_profile_and_coefficients(self):
        d = self.d
        d.canvas.pixelSelected.emit(63, 0)
        self.assertEqual(d.data.source, tuple(self.active.plane[0, 48:]))
        self.assertLess(d.data.error, 1e-9)
        d.count.setValue(0)
        self.assertEqual(d.data.left, (0j,) * 16)
        select(d.case, "four")
        d.count.setValue(2)
        self.assertAlmostEqual(d.data.left[0], 1.75-.75j)
        d.plots[1].sampleSelected.emit(1)
        self.assertIn("X[1]", d.readout.text())
        self.assertIn("Re X[k]", d.table.text())
        select(d.case, "pulse")
        self.assertEqual(d.count.value(), 9)
        self.assertLess(d.data.error, 1e-9)

    def test_small_planes(self):
        one = np.array([[71]], dtype=np.uint8)
        self.assertEqual(profile(one, 0, 0), (0, (71,)*16))
        self.assertEqual(patch(one, 0, 0).shape, (1, 1))
        odd = np.array([[1, 2, 3], [4, 5, 6]], dtype=np.uint8)
        result = planes("patch", odd, 1, 1)
        self.assertEqual(result.result[0, 0], 21)
        self.assertEqual(result.source.shape, (2, 3))

    def test_butterflies(self):
        d = self.d
        select(d.group, "fft")
        d.stage.setValue(0)
        self.assertEqual(d.bottom, (3, 9, 1, 7, 2, 4, 5, 6))
        d.stage.setValue(3)
        d.slider.setValue(2)
        self.assertIn("Mariposa (2, 6)", d.readout.text())
        self.assertAlmostEqual(d.bottom[2], 4+5j)
        select(d.case, "profile")
        self.assertEqual(d.stage.value(), 4)
        self.assertLess(d.data.error, 1e-9)

    def test_pairs_and_undefined_phase(self):
        d = self.d
        select(d.group, "pairs")
        select(d.view, "phase")
        for key in PAIRS:
            select(d.case, key)
            self.assertLess(d.data.error, 1e-9, key)
        select(d.case, "sine")
        d.slider.setValue(1)
        self.assertIn("indefinida", d.plots[1].accessibleDescription())
        d.slider.setValue(5)
        self.assertIn("-1.5708 rad", d.readout.text())
        select(d.view, "parts")
        self.assertNotIn("indefinida", d.plots[1].accessibleDescription())

    def test_identities_and_singleton(self):
        d = self.d
        d.slider.setValue(15)
        select(d.group, "identities")
        for key in IDENTITIES:
            select(d.case, key)
            self.assertLess(d.data.error, 1e-3 if key.endswith("11b") else 1e-8, key)
        select(d.case, "5.5.13")
        self.assertEqual(d.slider.maximum(), 0)
        self.assertEqual(d.data.left, (sum(x*x for x in d.data.source),))

    def test_matrix_and_replacement(self):
        d = self.d
        select(d.group, "planes")
        select(d.case, "cosine")
        select(d.case, "matrix")
        wait(d.worker, "matriz")
        d.images[1].pixelSelected.emit(1, 1)
        self.assertIn("[1, 1]", d.readout.text())
        self.assertAlmostEqual(d.data.intermediate[1, 1], 2-2j)
        self.assertAlmostEqual(d.data.result[1, 1], -4+4j)
        select(d.case, "diagonal")
        select(d.group, "harmonics")
        wait(d.worker, "cambio de familia")
        self.assertEqual(len(d.data.source), 16)

    def test_convolution_and_return(self):
        d = self.d
        select(d.group, "convolution")
        select(d.case, "delay")
        wait(d.worker, "impulso")
        self.assertAlmostEqual(d.data.result[0, 0], d.data.source[-1, -1])
        select(d.support, "linear")
        wait(d.worker, "cola lineal")
        self.assertEqual(d.data.result.shape, (17, 17))
        np.testing.assert_allclose(d.data.result[1:, 1:], d.data.source, rtol=0, atol=1e-9)
        d.images[1].pixelSelected.emit(16, 16)
        self.assertNotIn("Entrada", d.table.text())
        d.reject()
        self.assertIsNone(self.f.study)
        self.assertIs(self.f.analysis, self.active)
        select(self.f.channel, "r")
        self.assertFalse(self.f.explore.isEnabled())

    def test_failure_and_close(self):
        d = self.d
        select(d.group, "planes")
        self.win.worker.failed.emit("Error de prueba")
        self.assertIsNone(d.data)
        self.assertIn("Error de prueba", d.status.text())
        self.assertIs(self.f.analysis, self.active)
        select(d.case, "cosine")
        self.f.reject()
        self.assertIsNone(self.win.fourier)
