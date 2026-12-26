"""Reconocimiento de figuras desde el menú de Visión II."""

import os
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import numpy as np
from PyQt6.QtWidgets import QApplication

from image_processing.app.window import MainWindow
from image_processing.lab.segmentation import shapes
from validation.checks import wait
from validation.reference import select


class ShapesWindowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_image_scene_measures_and_training(self):
        win = MainWindow()
        self.addCleanup(win.close)
        win.show()
        win._loaded("Figuras", np.repeat(shapes(0, 0)[0][:, :, None], 3, axis=2))
        win.shapes_action.trigger()
        d = win.shapes
        wait(win.worker, "las figuras de la entrada")
        self.assertIn("Figuras completas: 4", d.summary.text())
        self.assertIn("Rectángulo 1", d.summary.text())
        self.assertFalse(d.noise.isHidden())
        d.frames[0].pixelSelected.emit(64, 64)
        self.assertIn("Asignada · Círculo", d.readout.text())
        self.assertNotIn("Verdadera", d.readout.text())
        d.frames[0].pixelSelected.emit(0, 0)
        self.assertIn("Fuera", d.readout.text())
        self.assertIsNone(d.plot.active)

        select(d.scene, "figures")
        wait(win.worker, "las figuras de prueba")
        self.assertIn("576 × 288", d.info.text())
        self.assertIn("Sin efecto del giro   ·   Elegidas", d.table.text())
        data, field, before = d.data, d.field, len(d.frames[1].rings)
        select(d.model, "box")
        # Cambiar la vista no repite el cálculo.
        self.assertIs(d.data, data)
        self.assertGreater(len(d.frames[1].rings), before)
        self.assertEqual(d.confusion.table, data.estimates["box"].table)
        d.frames[0].pixelSelected.emit(575, 287)
        self.assertIn("Verdadera · Estrella", d.readout.text())
        self.assertFalse(d.grab().isNull())
        d.bases.setValue(1)
        wait(win.worker, "el entrenamiento con una figura")
        self.assertIs(d.field, field)
        self.assertEqual(len(d.plot.dots), 18)
        select(d.spread, "total")
        wait(win.worker, "la otra unidad")
        self.assertIsNot(d.data, data)

        d.noise.setValue(50)
        wait(win.worker, "mucho ruido")
        self.assertIsNotNone(d.data)
        self.assertFalse(d.grab().isNull())


if __name__ == "__main__":
    unittest.main()
