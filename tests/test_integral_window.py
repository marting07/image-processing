"""Selección, consultas y encadenamiento en el laboratorio 7E."""

import os
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import numpy as np
from PyQt6.QtWidgets import QApplication

from image_processing.adapters.waves import waves
from image_processing.app.window import MainWindow
from validation.checks import wait
from validation.reference import select


class IntegralWindowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.win = MainWindow()
        self.addCleanup(self.win.close)
        self.win.show()
        self.assertFalse(self.win.integral_button.isEnabled())
        self.source = waves(96, 80)
        self.win._loaded("Ondas", self.source)

    def open(self):
        self.win.integral_button.click()
        wait(self.win.worker, "imagen integral")
        self.assertIsNotNone(self.win.integral.data)
        return self.win.integral

    def test_two_corners_and_single_pixel_reuse_table(self):
        d = self.open()
        self.assertFalse(d.promote.isVisible())
        data = d.data
        self.assertEqual(d.bounds, (33, 30, 63, 50))
        select(d.mode, "free")
        d.frames[1].pixelSelected.emit(41, 34)
        d.frames[0].pixelSelected.emit(20, 10)
        self.assertEqual(d.bounds, (20, 10, 41, 34))
        self.assertEqual(d.result.area, 550)
        self.assertEqual(d.result.total, d.result.direct)
        for field, value in zip(d.fields, (11, 5, 11, 5)):
            field.setValue(value)
        self.assertEqual(d.result.total, data.plane[5, 11])
        self.assertEqual(d.result.area, 1)
        select(d.mode, "all")
        self.assertEqual(d.result.total, data.table[-1, -1])
        self.assertEqual(d.result.direct, d.result.total)
        self.assertEqual(d.result.terms[1:], (0, 0, 0))
        self.assertIs(d.data, data)
        self.assertIsNone(self.win.worker.future)

    def test_example_center_corner_and_highlight(self):
        self.win.experiment_button.click()
        d = self.open()
        select(d.scene, "example")
        self.assertIsNone(d.data)
        d.run.click()
        wait(self.win.worker, "ejemplo")
        self.assertEqual(d.result.terms, (20, 5, 8, 2))
        self.assertEqual(d.result.total, 9)
        self.assertEqual(d.result.mean, 1)
        self.assertEqual(d.data.table[-1, -1], 35)
        self.assertFalse(d.promote.isEnabled())
        data = d.data
        for index, label in enumerate("ABCD", 1):
            d.highlight.setCurrentIndex(index)
            self.assertIn("Prefijo " + label, d.labels[0].text())
            self.assertIs(d.data, data)
        d.frames[2].pixelSelected.emit(0, 0)
        self.assertIn("vacío", d.labels[0].text())
        self.assertEqual(d.result.terms, (4, 0, 0, 0))
        d.frames[3].pixelSelected.emit(3, 0)
        self.assertEqual(d.result.total, 6)
        self.assertEqual(d.result.direct, 6)
        d.reject()
        self.assertEqual(self.win.experiment.state.steps, 0)

    def test_radius_zero_and_only_mean_can_chain(self):
        self.win.experiment_button.click()
        panel = self.win.experiment
        d = self.open()
        d.rx.setValue(0)
        d.ry.setValue(0)
        self.assertIsNone(d.result)
        self.assertFalse(d.promote.isEnabled())
        d.run.click()
        wait(self.win.worker, "radio cero")
        np.testing.assert_array_equal(d.data.sums, d.data.plane)
        self.assertEqual(d.result.area, 1)
        d.rx.setValue(2)
        d.run.click()
        wait(self.win.worker, "caja horizontal")
        expected = d.data.mean_view.copy()
        d.promote.click()
        self.assertEqual(panel.state.steps, 1)
        self.assertFalse(panel.state.input.flags.writeable)
        np.testing.assert_array_equal(panel.state.input, expected)
        d = self.open()
        np.testing.assert_array_equal(d.data.plane, expected)
        d.reject()
        panel.reset_button.click()
        np.testing.assert_array_equal(panel.state.input, self.source)

    def test_cropped_and_singleton_inputs(self):
        self.win._loaded("Ancha", waves(521, 64))
        self.win.experiment_button.click()
        d = self.open()
        self.assertEqual(d.data.plane.shape, (64, 512))
        self.assertFalse(d.promote.isEnabled())
        self.assertFalse(d.promote.isVisible())
        d.reject()
        self.win._loaded("Píxel", np.array([[207]], dtype=np.uint8))
        d = self.open()
        self.assertEqual(d.bounds, (0, 0, 0, 0))
        self.assertEqual(d.result.total, 207)
        select(d.mode, "free")
        select(d.scene, "example")
        d.run.click()
        wait(self.win.worker, "cambio de dimensiones")
        self.assertEqual(d.result.total, 9)

    def test_cancel_replace_and_close(self):
        self.win.integral_button.click()
        d = self.win.integral
        d.cancel.click()
        self.assertIsNone(d.data)
        d.run.click()
        select(d.scene, "example")
        d.run.click()
        wait(self.win.worker, "reemplazo")
        self.assertEqual(d.data.plane.shape, (5, 7))
        self.win.worker.failed.emit("Error simulado")
        self.assertIsNone(d.data)
        self.assertIn("simulado", d.status.text())
        d.run.click()
        self.win.close()
        self.assertIsNone(self.win.integral)
        self.assertIsNone(self.win.worker.callback)
