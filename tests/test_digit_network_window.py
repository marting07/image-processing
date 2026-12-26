"""Red neuronal desde el menú de Visión II."""

import os
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PyQt6.QtWidgets import QApplication

from image_processing.adapters.waves import waves
from image_processing.app.window import MainWindow
from validation.checks import wait
from validation.reference import select


class NetworkWindowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_training_is_reused_and_repeated(self):
        win = MainWindow()
        self.addCleanup(win.close)
        win.show()
        win._loaded("Ondas", waves(32, 32))
        win.network_action.trigger()
        d = win.network
        select(d.size_box, 300)
        select(d.neurons, 8)
        select(d.scene, "figures")
        wait(win.worker, "la red neuronal")
        self.assertIn("Perceptrón", d.summary.text())
        self.assertIn("610 pesos", d.counts.text())
        self.assertEqual(len(d.cards.cards), 5)
        self.assertEqual([len(values) for _, values in d.plot.curves], [20, 20])
        first = d.trained
        d.shift.setValue(1)
        wait(win.worker, "la prueba desplazada")
        self.assertEqual(d.trained, first)
        self.assertIn("Verdadero · 0", d.readout.text())
        select(d.moved, True)
        wait(win.worker, "las muestras desplazadas")
        self.assertNotEqual(d.trained, first)
        self.assertFalse(d.grab().isNull())

        # Una red que se desborda en la primera época se muestra sin curvas.
        d._receive(d.data._replace(trained=d.trained._replace(epochs=(), best=0)))
        self.assertIn("desbordó", d.table.text())
        self.assertFalse(d.grab().isNull())
        d.reject()


if __name__ == "__main__":
    unittest.main()
