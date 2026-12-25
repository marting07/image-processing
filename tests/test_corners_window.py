"""Puntos, reutilización del tensor y lectura de ventanas desde la interfaz."""

import os
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import numpy as np
from PyQt6.QtWidgets import QApplication

from image_processing.adapters.waves import waves
from image_processing.app.corner_canvas import EXTRA, FOUND
from image_processing.app.window import MainWindow
from validation.checks import wait
from validation.reference import select


class CornersWindowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.win = MainWindow()
        self.addCleanup(self.win.close)
        self.win.show()
        self.worker = self.win.worker

    def open(self, image=None):
        self.assertFalse(self.win.corners_action.isEnabled())
        self.win._loaded("Ondas", waves(64, 64) if image is None else image)
        self.win.corners_action.trigger()
        wait(self.worker, "puntos")
        return self.win.corners

    def test_known_corners_and_selected_window(self):
        d = self.open()
        self.assertTrue(d.channel.isVisible())
        select(d.scene, "figures")
        wait(self.worker, "esquinas")
        self.assertFalse(d.channel.isVisible())
        self.assertIn("14 de 14 esquinas", d.summary.text())
        self.assertTrue(all(f._fit for f in d.frames))
        self.assertEqual(sum(color == FOUND for *_, color, _ in d.frames[0].marks), 14)
        d.frames[3].pixelSelected.emit(72, 40)
        self.assertIn("Borde", d.point.text())
        self.assertEqual(len(d.cloud.samples), 11 * 11)
        d.frames[0].pixelSelected.emit(0, 0)
        self.assertIn("Plano", d.point.text())
        self.assertEqual(len(d.cloud.samples), 6 * 6)
        self.assertIn("margen", d.readout.text())
        self.assertFalse(d.grab().isNull())

    def test_detection_reuses_the_tensor(self):
        d = self.open()
        select(d.scene, "figures")
        wait(self.worker, "esquinas")
        field = d.field
        self.assertFalse(d.k.isEnabled())
        d.fraction.setValue(5)
        wait(self.worker, "umbral")
        self.assertIs(d.field, field)
        self.assertGreater(sum(color == EXTRA for *_, color, _ in d.frames[0].marks), 0)
        select(d.method, "harris")
        wait(self.worker, "Harris")
        self.assertIs(d.field, field)
        self.assertTrue(d.k.isEnabled())
        self.assertIn("Harris", d.labels[2].text())
        d.window_sigma.setValue(2.0)
        # Un cambio de respuesta mientras se calcula el tensor se aplica al recibirlo.
        select(d.method, "minimum")
        wait(self.worker, "ventana")
        self.assertIsNot(d.field, field)
        self.assertIn("λ₂", d.labels[2].text())
        np.testing.assert_array_equal(d.data.response, d.field.tensor.minor)

    def test_uniform_image_cancel_crop_and_close(self):
        d = self.open(np.full((40, 520), 90, dtype=np.uint8))
        self.assertEqual(d.field.plane.shape, (40, 512))
        self.assertIn("0 puntos", d.summary.text())
        self.assertIn("sin dirección única", d.readout.text())
        d.derivative.setValue(1.4)
        d.cancel.click()
        wait(self.worker, "descarte")
        self.assertIsNone(d.data)
        # Tras cancelar, cualquier control vuelve a calcular el tensor.
        d.fraction.setValue(30)
        wait(self.worker, "recuperación")
        self.assertIsNotNone(d.data)
        d.radius.setValue(6)
        d.cancel.click()
        wait(self.worker, "descarte")
        d.retry.click()
        wait(self.worker, "reintento")
        self.assertIsNotNone(d.data)
        d.reject()
        self.assertIsNone(self.win.corners)
