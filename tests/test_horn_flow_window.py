"""Flujo de Horn desde el menú de Visión II."""

import os
from pathlib import Path
import tempfile
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import numpy as np
from PyQt6.QtWidgets import QApplication

from image_processing.adapters.images import to_qimage
from image_processing.adapters.waves import waves
from image_processing.app.window import MainWindow
from validation.checks import wait
from validation.reference import select


class HornWindowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_simulation_methods_and_files(self):
        win = MainWindow()
        self.addCleanup(win.close)
        win.show()
        win._loaded("Ondas", waves(64, 64))
        win.horn_action.trigger()
        d = win.horn
        wait(win.worker, "el campo de la imagen")
        self.assertIn("48 × 48", d.info.text())
        self.assertIn("Todo el cuadro", d.summary.text())
        d.frames[1].pixelSelected.emit(5, 7)
        self.assertIn("(5, 7)", d.point.text())
        self.assertIn("Conocido", d.readout.text())
        self.assertIn((5, 7), {(m.x, m.y) for m in d.canvas._vectors})
        field = d.field
        select(d.method, "horn")
        wait(win.worker, "la iteración de Horn")
        self.assertIs(d.field, field)
        self.assertIn("Iteración de Horn", d.summary.text())
        d.arrows.setValue(3)
        self.assertEqual(d.canvas._scale, 3)
        self.assertFalse(d.grab().isNull())

        with tempfile.TemporaryDirectory() as folder:
            paths = [str(Path(folder, f"toma{k}.png")) for k in (10, 2)]
            for k, path in enumerate(paths):
                plane = np.full((40, 36), 60, dtype=np.uint8)
                plane[10:25, 11 - k:26 - k] = 180
                to_qimage(plane).save(path)
            d.set_files(paths[:1])
            self.assertIn("dos", d.status.text())
            self.assertIsNotNone(d.data)
            d.set_files(paths)
            wait(win.worker, "los fotogramas")
        # toma2 precede a toma10, así que el cuadrado avanza a la derecha.
        self.assertGreater(d.data.flow[17 * 36 + 10][0], .3)
        self.assertNotIn("Conocido", d.readout.text())
        self.assertTrue(d.tx.isHidden())
        self.assertIn("Segundo", d.labels[2].text())
        select(d.scene, "image")
        self.assertFalse(d.tx.isHidden())
        d.cancel.click()
        self.assertIsNone(d.data)
        d.back.click()
        self.assertIsNone(win.horn)


if __name__ == "__main__":
    unittest.main()
