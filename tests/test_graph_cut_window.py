"""Corte mínimo desde la segmentación por clases."""

import os
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PyQt6.QtWidgets import QApplication

from image_processing.adapters.waves import waves
from image_processing.app.window import MainWindow
from validation.checks import wait
from validation.reference import select


class GraphCutWindowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_shared_controls_methods_and_crop(self):
        win = MainWindow()
        self.addCleanup(win.close)
        win.show()
        win._loaded("Ondas", waves(300, 60))
        win.classes_action.trigger()
        parent = win.classes
        parent.size_box.setValue(3)
        wait(win.worker, "las clases")
        parent.cut.click()
        d = parent.study
        wait(win.worker, "el corte de la imagen")
        self.assertEqual(d.size_box.value(), 3)
        self.assertIn("256 × 60", d.info.text())
        self.assertTrue(d.source_box.isHidden())
        self.assertNotIn("IoU", d.summary.text())
        select(d.scene, "figures")
        select(d.source_box, "real")
        wait(win.worker, "el corte de la escena")
        self.assertFalse(d.size_box.isEnabled())
        self.assertIn("Respuesta conocida", d.table.text())
        data, field = d.data, d.field
        select(d.model, "icm")
        self.assertIs(d.data, data)
        self.assertIn("ICM", d.labels[1].text())
        d.frames[0].pixelSelected.emit(0, 0)
        self.assertIn("Clases vecinas 1, 1", d.readout.text())
        d.weight.setValue(0)
        wait(win.worker, "el corte sin frontera")
        self.assertIs(d.field, field)
        self.assertIn("0 píxeles cambiaron", d.summary.text())
        self.assertFalse(d.grab().isNull())


if __name__ == "__main__":
    unittest.main()
