"""Comprobaciones de la práctica 7C con controles reales y datos sintéticos."""

import os
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import numpy as np
from PyQt6.QtWidgets import QApplication

from image_processing.app.kernel_detail import KernelDetail
from image_processing.app.window import MainWindow
from image_processing.operations.convolution import Kernel
from validation.reference import apply, select


class SequenceWindowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.win = MainWindow()
        self.addCleanup(self.win.close)
        self.win.show()
        self.app.processEvents()

    def open(self, image):
        self.win._loaded("Sintética", image.copy())
        self.win.signals_button.click()
        self.win.signals.explore.click()
        self.app.processEvents()
        return self.win.signals.sequence

    def test_negative_lags_and_support(self):
        d = self.open(np.array([[1, 2, 3]], np.uint8))
        self.assertEqual(d.data.result.series[0], (1, 4, 10, 12, 9))
        select(d.method, "correlation")
        self.assertEqual(d.data.result.series[0], (3, 8, 14, 8, 3))
        d.bottom.sampleSelected.emit(0)
        self.assertEqual((d.n, d.slider.value()), (-2, -2))
        self.assertIn("∅", d.table.text())
        self.assertEqual(tuple(t.source for t in d.data.products(-2)), (None, None, 0))
        d.top.sampleSelected.emit(2)
        self.assertEqual(d.slider.value(), 2)
        select(d.support, "same")
        self.assertEqual(d.data.result.series[0], (14, 8, 3))
        select(d.support, "periodic")
        self.assertEqual(d.data.result.series[0], (14, 11, 11))
        self.assertIn("3 → 0", d.table.text())
        self.assertEqual(d.n, 2)

    def test_single_pixel_longer_kernel_and_zero_weights(self):
        d = self.open(np.array([[255]], np.uint8))
        select(d.support, "periodic")
        select(d.kernel, "custom")
        self.assertEqual(d.data.result.series[0], (1530,))
        for box in d.weights:
            box.setValue(0)
        self.assertEqual(d.data.result.series[0], (0,))
        d.weights[1].setValue(-2)
        self.assertEqual(d.data.result.series[0], (-510,))
        d.peak.click()
        self.assertEqual(d.n, 0)

    def test_tied_peaks_and_impulse_orientation(self):
        d = self.open(np.array([[3]], np.uint8))
        select(d.scene, "ramp")
        self.assertEqual(d.data.peaks, (0, 5, 10, 15, 20))
        for n in (5, 10, 15, 20, 0):
            d.peak.click()
            self.assertEqual(d.n, n)
            self.assertEqual(sum(t.product for t in d.data.products(n)), 30)
        select(d.scene, "impulse")
        self.assertEqual(d.data.peaks, (8,))
        select(d.method, "correlation")
        self.assertEqual(d.data.peaks, (4,))
        self.assertEqual(d.data.result.series[0][6:9], (3, 2, 1))

    def test_profile_tracks_channel_segment_and_parent(self):
        image = np.zeros((96, 3, 3), np.uint8)
        for y in range(96):
            image[y, 1, 2] = y
        self.win._loaded("Rampa", image.copy())
        self.win.signals_button.click()
        s = self.win.signals
        select(s.profile.axis, "column")
        select(s.profile.channel, "b")
        s.profile.y.setValue(95)
        s.explore.click()
        d = s.sequence
        self.assertEqual((d.first, d.n), (63, 32))
        self.assertEqual(d.data.source.series[0], tuple(range(63, 96)))
        d.canvas.pixelSelected.emit(1, 70)
        self.assertEqual(d.n, 7)
        d.span.setCurrentIndex(1)
        self.assertEqual((d.first, d.n), (0, 95))
        self.assertEqual(d.data.source.series[0], tuple(range(96)))
        d.slider.setValue(1)
        d.reject()
        self.assertIsNone(s.sequence)
        self.assertEqual(s.profile.y.value(), 95)
        np.testing.assert_array_equal(self.win.session.original, image)
        select(s.mode, "system")
        self.assertFalse(s.explore.isVisible())

    def test_causal_and_periodic_response(self):
        d = self.open(np.array([[1]], np.uint8))
        select(d.scene, "causal")
        d.beta.setValue(0.5)
        direct, closed = d.data.result.series
        self.assertEqual(direct[:4], (1, 1, 0.75, 0.5))
        self.assertEqual(direct, closed)
        select(d.scene, "tone")
        real, imag = d.data.result.series
        self.assertAlmostEqual(real[0], 0.5)
        self.assertAlmostEqual(imag[0], -0.5)
        self.assertIn("-0.7854 rad", d.detail.text())
        d.harmonic.setValue(16)
        self.assertIn("indefinida", d.detail.text())
        for series in d.data.result.series:
            self.assertLess(max(map(abs, series)), 1e-12)
        self.assertFalse(d.peak.isVisible())

    def test_active_input_and_previous_result(self):
        self.win._loaded("Rampa", np.array([[3, 5, 7]], np.uint8))
        self.win.experiment_button.click()
        panel = self.win.experiment
        panel.delta.setValue(10)
        apply(panel)
        panel.promote_button.click()
        panel.delta.setValue(20)
        previous = apply(panel)
        self.win.signals_button.click()
        self.win.signals.explore.click()
        d = self.win.signals.sequence
        self.assertEqual(d.data.source.series[0], (13, 15, 17))
        d.reject()
        self.win.signals.reject()
        self.assertIs(panel.state.result, previous)
        self.assertEqual(panel.state.steps, 1)

    def test_signed_subtotals_in_plane_inspector(self):
        image = np.array([[1, 2, 3], [4, 5, 6], [7, 8, 9]], np.uint8)
        kernel = Kernel(((-1, 2, -3), (4, -5, 6), (-7, 8, -9)), 2, 128)
        d = KernelDetail(image, 1, 1, kernel, "convolution", "zero", self.win)
        self.assertEqual(d.summary.text().splitlines()[0].split(), ["Por", "filas", "-14", "+23", "-14"])
        self.assertIn("Suma de productos -5", d.summary.text())
        self.assertTrue(d.summary.text().endswith("Gris = 126"))
        d.reject()
