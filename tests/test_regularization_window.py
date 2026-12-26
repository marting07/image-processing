"""Menú de Visión II, métodos y ecuación de un píxel en la interfaz."""

import os
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import numpy as np
from PyQt6.QtWidgets import QApplication

from image_processing.adapters.waves import waves
from image_processing.app.window import MainWindow
from validation.checks import wait
from validation.reference import select


class RegularizationWindowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.win = MainWindow()
        self.addCleanup(self.win.close)
        self.win.show()
        self.worker = self.win.worker

    def open(self, image):
        self.win._loaded("Ondas", image)
        self.win.regularization_action.trigger()
        wait(self.worker, "regularización")
        return self.win.regularization

    def test_menu_follows_the_session(self):
        actions = self.win.vision_button.menu().actions()
        self.assertEqual([a.text() for a in actions],
                         ["Puntos y líneas", "Regularización", "Flujo de Horn",
                          "Registro proyectivo", "Panorámica", "Segmentación por clases",
                          "Reconocer figuras", "Dígitos manuscritos", "Red neuronal",
                          "Red convolucional", "Rostros sintéticos"])
        self.assertEqual([a.shortcut().toString() for a in actions],
                         ["Ctrl+P", "Ctrl+U", "Ctrl+J", "Ctrl+B", "Ctrl+Shift+P",
                          "Ctrl+Shift+G", "Ctrl+Shift+R", "Ctrl+Shift+N",
                          "Ctrl+Shift+M", "Ctrl+Shift+L",
                          "Ctrl+Shift+F"])
        self.assertFalse(self.win.vision_button.isEnabled() or any(a.isEnabled() for a in actions))
        self.win._loaded("Ondas", waves(16, 16))
        self.assertTrue(self.win.vision_button.isEnabled() and all(a.isEnabled() for a in actions))

    def test_methods_share_the_equation(self):
        d = self.open(waves(40, 70))
        self.assertIn("Recorte central   ·   32 × 64", d.info.text().replace("64 × 32", "32 × 64"))
        self.assertEqual(sorted(d.field.plane.shape), [32, 64])
        self.assertTrue(d.plot.curves)
        d.frames[0].pixelSelected.emit(0, 0)
        self.assertIn("2 vecinos", d.readout.text())
        field, data = d.field, d.data
        select(d.method, "fourier")
        self.assertIs(d.data, data)
        self.assertIn("Sin diferencia", d.labels[2].text())
        self.assertIn("Fourier", d.point.text())
        d.limit.setValue(1)
        wait(self.worker, "una iteración")
        self.assertIs(d.field, field)
        self.assertIn("1 iteración sin alcanzar", d.summary.text())
        self.assertFalse(d.grab().isNull())
        select(d.border, True)
        wait(self.worker, "borde periódico")
        d.frames[0].pixelSelected.emit(0, 0)
        self.assertIn("4 vecinos", d.readout.text())

    def test_constant_error_and_close(self):
        d = self.open(np.full((8, 8), 90, dtype=np.uint8))
        select(d.start, "data")
        wait(self.worker, "inicio en la solución")
        self.assertIn("0 iteraciones", d.summary.text())
        self.assertFalse(d.grab().isNull())
        self.win._error("prueba")
        self.assertIn("prueba", d.summary.text())
        d._show_method()
        d.retry.click()
        wait(self.worker, "reintento")
        self.assertIsNotNone(d.data)
        d.reject()
        self.assertIsNone(self.win.regularization)


if __name__ == "__main__":
    unittest.main()
