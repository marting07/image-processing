"""Unión de regiones desde la segmentación por clases."""

import os
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PyQt6.QtWidgets import QApplication

from image_processing.adapters.waves import waves
from image_processing.app.window import MainWindow
from validation.checks import wait
from validation.reference import select


class RegionMergingWindowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_shared_controls_methods_and_references(self):
        win = MainWindow()
        self.addCleanup(win.close)
        win.show()
        win._loaded("Ondas", waves(120, 60))
        win.classes_action.trigger()
        parent = win.classes
        parent.size_box.setValue(3)
        wait(win.worker, "las clases")
        parent.merge.click()
        d = parent.study
        wait(win.worker, "la unión en la imagen")
        self.assertEqual(d.size_box.value(), 3)
        self.assertNotIn("IoU", d.table.text())
        select(d.scene, "figures")
        d.size_box.setValue(4)
        wait(win.worker, "la unión en la escena")
        self.assertIn("La escena tiene 7 regiones", d.table.text())
        self.assertIn("7 regiones", d.summary.text())
        data, field = d.data, d.field
        select(d.model, "edges")
        self.assertIs(d.data, data)
        self.assertIn("uniones por el tamaño mínimo", d.summary.text())
        d.frames[0].pixelSelected.emit(0, 0)
        self.assertIn("Región 1 ", d.readout.text())
        select(d.model, "energy")
        d.strength.setValue(100000)
        wait(win.worker, "la unión con λ alto")
        # Cambiar la unión no repite las referencias.
        self.assertIs(d.field, field)
        self.assertIsNot(d.data, data)
        self.assertFalse(d.grab().isNull())


if __name__ == "__main__":
    unittest.main()
