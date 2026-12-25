"""Segmentación por clases desde el menú de Visión II."""

import os
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import numpy as np
from PyQt6.QtWidgets import QApplication

from image_processing.adapters.waves import waves
from image_processing.app.window import MainWindow
from validation.checks import wait
from validation.reference import select


class ClassesWindowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.win = MainWindow()
        self.addCleanup(self.win.close)
        self.win.show()

    def test_methods_scene_and_image(self):
        self.win._loaded("Ondas", waves(48, 40))
        self.win.classes_action.trigger()
        d = self.win.classes
        wait(self.win.worker, "las clases de la imagen")
        self.assertEqual(d.model.findData("ideal"), -1)
        self.assertTrue(d.spread.isHidden())
        self.assertIn("4 clases", d.summary.text())
        select(d.scene, "figures")
        wait(self.win.worker, "las clases de la escena")
        self.assertIn("IoU 0.421", d.summary.text())
        self.assertIn("El menor es K = 4", d.criteria.text())
        data = d.data
        for name, curves in (("otsu", 0), ("valleys", 1), ("ideal", 4)):
            select(d.model, name)
            self.assertIs(d.data, data)
            self.assertEqual(len(d.histogram.curves), curves)
            self.assertFalse(d.grab().isNull())
        d.logarithmic.setChecked(True)
        d.frames[0].pixelSelected.emit(64, 64)
        self.assertIn("media 110", d.readout.text())
        self.assertFalse(d.grab().isNull())
        field = d.field
        d.size_box.setValue(3)
        wait(self.win.worker, "tres clases")
        self.assertIs(d.field, field)
        self.assertEqual(len(d.data.estimates["mixture"].classes), 3)
        select(d.scene, "image")
        wait(self.win.worker, "la imagen")
        self.assertEqual((d.model.currentData(), d.model.count()), ("mixture", 3))

    def test_too_few_levels_are_explained(self):
        errors = []
        self.win.worker.failed.connect(errors.append)
        self.win._loaded("Plana", np.full((20, 20), 90, dtype=np.uint8))
        self.win.classes_action.trigger()
        wait(self.win.worker, "la imagen plana")
        self.assertEqual(len(errors), 1)
        self.assertIn("1 niveles", errors[0])


if __name__ == "__main__":
    unittest.main()
