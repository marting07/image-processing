"""Red convolucional desde el menú de Visión II."""

import os
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PyQt6.QtWidgets import QApplication

from image_processing.adapters.waves import waves
from image_processing.app.window import MainWindow
from validation.checks import wait
from validation.reference import select


class ConvolutionWindowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_filters_and_reused_training(self):
        win = MainWindow()
        self.addCleanup(win.close)
        win.show()
        win._loaded("Ondas", waves(32, 32))
        win.convolution_action.trigger()
        d = win.convolution
        select(d.size_box, 100)
        select(d.filters, 4)
        select(d.scene, "figures")
        wait(win.worker, "la red convolucional")
        self.assertIn("Red convolucional", d.summary.text())
        self.assertIn("210 pesos", d.counts.text())
        self.assertEqual([title.split()[0] for title, _ in d.cards.cards],
                         ["Asignado", "N.º", "Respuesta", "N.º", "Respuesta"])
        self.assertEqual([image.width() for _, image in d.cards.cards], [8, 3, 8, 3, 8])
        first = d.trained
        d.shift.setValue(1)
        wait(win.worker, "la prueba desplazada")
        self.assertEqual(d.trained, first)
        select(d.width_box, 2)
        wait(win.worker, "zonas de 2 × 2")
        self.assertNotEqual(d.trained, first)
        self.assertFalse(d.grab().isNull())
        d.reject()


if __name__ == "__main__":
    unittest.main()
