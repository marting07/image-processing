"""Mapas enlazados, vigencia y encadenamiento explícito de la práctica 7D."""

import os
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import numpy as np
from PyQt6.QtWidgets import QApplication

from image_processing.adapters.waves import waves
from image_processing.app.spatial_detail import KernelStudy
from image_processing.app.window import MainWindow
from validation.checks import wait
from validation.reference import select


class SpatialWindowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.win = MainWindow()
        self.addCleanup(self.win.close)
        self.win.show()
        self.assertFalse(self.win.spatial_button.isEnabled())
        self.source = waves(96, 80)
        self.win._loaded("Ondas", self.source)

    def open(self):
        self.win.spatial_button.click()
        wait(self.win.worker, "derivadas")
        return self.win.spatial

    def test_maps_reuse_planes_and_share_pixel(self):
        d = self.open()
        data = d.data
        self.assertFalse(d.promote.isVisible())
        self.assertEqual(d.point, (48, 40))
        d.frames[3].pixelSelected.emit(10, 7)
        for name in ("first", "second", "mixed", "gradient"):
            select(d.pair, name)
            self.assertIs(d.data, data)
            self.assertEqual(d.point, (10, 7))
            self.assertIn(f"{data['dx'][7, 10]:.6g}", d.gradient.text())
            self.assertIsNone(self.win.worker.future)
        self.assertAlmostEqual(d.dial.angle, data["angle"][7, 10])

    def test_scene_change_discards_and_cannot_chain(self):
        self.win.experiment_button.click()
        d = self.open()
        select(d.scene, "step")
        self.assertIsNone(d.data)
        self.assertFalse(d.promote.isEnabled())
        select(d.kind, "box")
        self.assertFalse(d.sigma.isEnabled())
        self.assertEqual(d.method.currentData(), "smoothed")
        select(d.method, "central")
        d.run.click()
        wait(self.win.worker, "escalón")
        self.assertEqual(d.point, (32, 32))
        self.assertEqual(d.data["dx"][32, 32], 80)
        self.assertEqual(d.data["laplacian"][32, 32], -160)
        d.frames[1].pixelSelected.emit(1, 1)
        self.assertIn("indefinida", d.gradient.text())
        self.assertIsNone(d.dial.angle)
        self.assertFalse(d.promote.isEnabled())
        d.reject()
        self.assertEqual(self.win.experiment.state.steps, 0)

    def test_only_full_smoothing_can_be_promoted(self):
        self.win.experiment_button.click()
        panel = self.win.experiment
        d = self.open()
        expected = d.views["smooth"].copy()
        d.promote.click()
        self.assertIsNone(self.win.spatial)
        self.assertEqual(panel.state.steps, 1)
        np.testing.assert_array_equal(panel.state.input, expected)
        self.assertFalse(panel.state.input.flags.writeable)
        d = self.open()
        np.testing.assert_array_equal(d.data["input"], expected)
        d.reject()
        panel.reset_button.click()
        np.testing.assert_array_equal(panel.state.input, self.source)

    def test_crop_cannot_be_promoted(self):
        self.win._loaded("Ancha", waves(521, 64))
        self.win.experiment_button.click()
        d = self.open()
        self.assertEqual(d.data["input"].shape, (64, 512))
        self.assertFalse(d.promote.isVisible())
        self.assertFalse(d.promote.isEnabled())

    def test_cancel_replace_failure_and_close(self):
        self.win.spatial_button.click()
        d = self.win.spatial
        d.cancel.click()
        self.assertIsNone(d.data)
        d.run.click()
        d.sigma.setValue(2.0)
        select(d.scene, "ramp")
        d.run.click()
        wait(self.win.worker, "reemplazo")
        self.assertAlmostEqual(d.data["dx"][32, 32], 2)
        self.assertAlmostEqual(d.data["dy"][32, 32], 1)
        self.win.worker.failed.emit("Error simulado")
        self.assertIsNone(d.data)
        self.assertIn("simulado", d.status.text())
        d.run.click()
        self.win.close()
        self.assertIsNone(self.win.spatial)
        self.assertIsNone(self.win.worker.callback)

    def test_kernel_inspection_is_independent_of_maps(self):
        d = self.open()
        data = d.data
        detail = KernelStudy("gaussian", 3, 1, d)
        self.assertAlmostEqual(sum(detail.kernel), 1)
        select(detail.family, "hermite")
        detail.order.setValue(6)
        self.assertIn("He6(k/σ) = -15", detail.weights.text())
        select(detail.family, "central")
        self.assertEqual(detail.kernel, (1, -2, 1))
        select(detail.family, "backward")
        detail.order.setValue(4)
        self.assertEqual(detail.axis, (0, 1, 2, 3, 4))
        self.assertEqual(detail.kernel, (1, -4, 6, -4, 1))
        detail.reject()
        self.assertIs(d.data, data)
