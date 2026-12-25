"""Círculos desde Bordes, radio del acumulador y selección enlazada."""

import os
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import numpy as np
from PyQt6.QtWidgets import QApplication

from image_processing.adapters.waves import waves
from image_processing.app.window import MainWindow
from validation.checks import wait
from validation.reference import select


class CirclesWindowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.win = MainWindow()
        self.addCleanup(self.win.close)
        self.win.show()
        self.worker = self.win.worker

    def open(self, image=None, known=False):
        self.win._loaded("Ondas", waves(64, 64) if image is None else image)
        self.win.corners_action.trigger()
        wait(self.worker, "puntos")
        if known:
            select(self.win.corners.scene, "figures")
            wait(self.worker, "esquinas")
        self.win.corners.edges.click()
        edges = self.win.corners.study
        wait(self.worker, "bordes")
        edges.circles.click()
        wait(self.worker, "círculos")
        return edges, edges.study

    def test_known_circles_and_linked_radius(self):
        edges, d = self.open(known=True)
        self.assertEqual(d.sigma.value(), edges.sigma.value())
        self.assertIn("7 de 7 conocidas   ·   0 sobrantes", d.summary.text())
        field = d.field
        radii = [peak.radius for peak, _ in d.data.circles]
        d.table.setCurrentRow(radii.index(38))
        self.assertEqual(d.level.value(), 38)
        self.assertIn("r = 38", d.labels[3].text())
        # Los dos contornos del anillo comparten centro. Decide el radio visto.
        d.frames[3].pixelSelected.emit(170, 62)
        self.assertEqual(d.current, radii.index(38))
        d.level.setValue(20)
        d.frames[3].pixelSelected.emit(170, 62)
        self.assertEqual(d.current, radii.index(20))
        d.frames[0].pixelSelected.emit(82, 56)
        self.assertEqual((d.current, d.level.value()), (radii.index(30), 30))
        d.frames[0].pixelSelected.emit(5, 5)
        self.assertIsNone(d.current)
        d.arc.setValue(70)
        wait(self.worker, "arco")
        self.assertIs(d.field, field)
        self.assertEqual(len(d.data.circles), 6)
        select(d.mode, "fixed")
        self.assertFalse(d.last.isEnabled())
        d.first.setValue(30)
        wait(self.worker, "radio fijo")
        self.assertIn("1 circunferencia\n", d.summary.text())
        self.assertEqual((d.level.minimum(), d.level.maximum()), (30, 30))
        self.assertFalse(d.grab().isNull())
        d.back.click()
        self.assertIsNotNone(edges.data)

    def test_uniform_limits_and_error(self):
        edges, d = self.open(image=np.full((40, 48), 90, dtype=np.uint8))
        self.assertIn("0 circunferencias", d.summary.text())
        self.assertIn("Ninguna celda", d.readout.text())
        d.first.setValue(50)
        self.assertEqual((d.last.value(), d.last.maximum()), (50, 113))
        wait(self.worker, "radios mayores que la imagen")
        self.assertIsNotNone(d.data)
        self.win._error("prueba")
        self.assertIn("prueba", d.summary.text())
        self.assertIsNotNone(edges.data)
        # Tras el error, cambiar el radio visto no debe usar datos retirados.
        d._show_level()
        d.retry.click()
        wait(self.worker, "reintento")
        self.assertIsNotNone(d.data)
        self.win.corners.reject()
        self.assertIsNone(self.win.corners)


if __name__ == "__main__":
    unittest.main()
