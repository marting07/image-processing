"""Integración del par rectificado con el proceso hijo y el encadenamiento."""

import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import numpy as np
from PyQt6.QtCore import QTimer
from PyQt6.QtWidgets import QApplication

from image_processing.adapters.images import to_qimage
from image_processing.adapters.waves import waves
from image_processing.app.window import MainWindow
from image_processing.lab.stereo import Search, analyze, prepare
from validation.checks import wait


class StereoAnalysisTests(unittest.TestCase):
    def test_known_disparity_is_only_for_evaluation(self):
        image = waves(96, 80)
        pair = prepare(image, None, "layers", 12)
        actual = prepare(image, pair.right, None, None)
        for maximum in (8, 16):
            search = Search(maximum=maximum)
            a, b = analyze(pair, search), analyze(actual, search)
            np.testing.assert_array_equal(a.matches.disparity, b.matches.disparity)
            np.testing.assert_array_equal(a.view, b.view)
            self.assertIsNone(b.mae)
            self.assertIsNone(b.expected)
            self.assertGreater(a.evaluated, 0)
            self.assertLess(a.evaluated, a.visible)
            self.assertLess(a.visible, image.shape[0] * image.shape[1])
            self.assertEqual(sum(a.counts), a.view.size)
            self.assertEqual(a.expected[40, 48], 1 + (254 * min(maximum, 12) + maximum // 2) // maximum)
        self.assertLess(a.mae, 0.1)

    def test_zero_disparity_and_missing_match_have_different_levels(self):
        pair = prepare(waves(80, 64), None, "flat", 0)
        result = analyze(pair, Search())
        self.assertEqual(result.view[0, 0], 0)
        self.assertEqual(result.view[32, 40], 1)
        self.assertEqual(result.mae, 0)
        with self.assertRaises(ValueError):
            prepare(pair.left, pair.right[:-1], None, None)


class StereoWindowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.win = MainWindow()
        self.addCleanup(self.win.close)
        self.win.show()
        self.assertFalse(self.win.stereo_button.isEnabled())
        self.source = waves(96, 80)
        self.win._loaded("Prueba", self.source)

    def open(self):
        self.win.stereo_button.click()
        wait(self.win.worker, "estéreo")
        return self.win.stereo

    def test_inspector_costs_and_calibration_reuse(self):
        p = self.open()
        self.assertFalse(p.promote.isVisible())
        a = p.data
        self.assertEqual(a.matches.disparity[40, 48], 12)
        self.assertEqual(p.depth.meters[40, 48], 3.5)
        p.right.pixelSelected.emit(36, 40)
        self.assertEqual((p.x, p.y), (48, 40))
        readings = []

        def inspect():
            detail = self.app.activeModalWidget()
            readings.append((detail.table.item(12, 2).text(), detail.result.text()))
            detail.reject()

        QTimer.singleShot(50, inspect)
        p.detail.click()
        self.assertEqual(readings[0][0], "0")
        self.assertIn("3.5 m", readings[0][1])
        p.baseline.setValue(120)
        wait(self.win.worker, "recalibración")
        self.assertIs(p.data, a)
        self.assertEqual(p.depth.meters[40, 48], 7)
        p.right.pixelSelected.emit(95, 0)
        self.assertFalse(p.detail.isEnabled())
        p.left.pixelSelected.emit(0, 0)
        self.assertIn("incompleta", p.sample.text())
        self.assertTrue(p.detail.isEnabled())

    def test_file_requires_calibration_and_rejects_mismatched_dimensions(self):
        p = self.open()
        with TemporaryDirectory() as tmp:
            path = str(Path(tmp) / "derecha.png")
            self.assertTrue(to_qimage(self.source[1:]).save(path))
            p.set_file(path)
            wait(self.win.worker, "tamaños distintos")
            self.assertIn("mismo ancho", p.status.text())
            self.assertIsNone(p.data)
            self.assertTrue(to_qimage(self.source).save(path))
            p.set_file(path)
            wait(self.win.worker, "par externo")
            self.assertIsNone(p.data.mae)
            self.assertFalse(p.truth.isVisible())
            self.assertIsNone(p.depth)
            p.calibrated.click()
            wait(self.win.worker, "disparidad cero")
            self.assertEqual(p.depth.count, 0)
            self.assertIn("sin valor finito", p.sample.text())
            p.reset.click()
            wait(self.win.worker, "simulación")
            self.assertIsNotNone(p.data.expected)

    def test_explicit_chain_uses_estimate_and_reset_restores_rgb(self):
        self.win.experiment_button.click()
        panel = self.win.experiment
        panel.apply_button.click()
        wait(self.win.worker, "brillo")
        old = panel.state.result
        p = self.open()
        p.truth.click()
        self.assertFalse(p.promote.isEnabled())
        self.assertIs(panel.state.result, old)
        p.truth.click()
        output = p.data.view.copy()
        p.promote.click()
        self.assertIsNone(self.win.stereo)
        self.assertEqual(panel.state.steps, 1)
        np.testing.assert_array_equal(panel.state.input, output)
        self.assertFalse(panel.state.input.flags.writeable)
        panel.reset_button.click()
        np.testing.assert_array_equal(panel.state.input, self.source)

    def test_cancel_replace_and_close(self):
        self.win.stereo_button.click()
        p = self.win.stereo
        p.cancel.click()
        wait(self.win.worker, "cancelación")
        self.assertIsNone(p.data)
        p.run.click()
        p.metric.setCurrentIndex(1)
        p.scene.setCurrentIndex(p.scene.findData("flat"))
        p.shift.setValue(6)
        p.run.click()
        wait(self.win.worker, "reemplazo")
        self.assertEqual(p.search.metric, "ssd")
        self.assertEqual(p.depth.meters[40, 48], 7)
        p.size.setCurrentIndex(0)
        self.assertIsNone(p.data)
        self.assertFalse(p.detail.isEnabled())
        p.run.click()
        p.reject()
        self.win.generate("waves", 88, 76)
        wait(self.win.worker, "cambio de imagen")
        self.assertIsNone(self.win.stereo)
        self.assertEqual(self.win.session.original.shape, (76, 88, 3))

    def test_small_flat_and_cropped_images(self):
        self.win._loaded("Corta", self.source[:31])
        self.win.stereo_button.click()
        self.assertIsNone(self.win.stereo)
        self.assertIn("32", self.win.status.text())
        self.win.experiment_button.click()
        self.win._loaded("Negra", np.zeros((64, 64), dtype=np.uint8))
        p = self.open()
        self.assertIsNone(p.data.mae)
        self.assertEqual(p.data.counts[0], 0)
        self.assertFalse(p.promote.isEnabled())
        p.reject()
        self.win._loaded("Ancha", waves(521, 64))
        p = self.open()
        self.assertEqual(p.pair.left.shape, (64, 512))
        self.assertFalse(p.promote.isVisible())
        self.win.close()
        self.assertIsNone(self.win.stereo)
