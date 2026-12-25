"""Registro no paramétrico desde el registro proyectivo."""

import os
from pathlib import Path
import tempfile
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PyQt6.QtWidgets import QApplication

from image_processing.adapters.images import to_qimage
from image_processing.adapters.waves import waves
from image_processing.app.deformable_registration import grid_lines
from image_processing.app.window import MainWindow
from validation.checks import wait
from validation.reference import select


class DeformableWindowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_grid_follows_the_field(self):
        flow = [1.0] * 400 + [-2.0] * 400
        lines, moved = grid_lines((20, 20)), grid_lines((20, 20), flow)
        self.assertEqual((lines[0][0], lines[0][-1]), ((0, 8), (19, 8)))
        self.assertEqual((moved[0][0], moved[0][-1]), ((1, 6), (20, 6)))

    def test_models_scene_and_shared_files(self):
        win = MainWindow()
        self.addCleanup(win.close)
        win.show()
        win._loaded("Ondas", waves(96, 96))
        win.parametric_action.trigger()
        parent = win.parametric
        wait(win.worker, "registro proyectivo")
        parent.deformable.click()
        d = parent.study
        wait(win.worker, "registro no paramétrico")
        self.assertIn("72 × 72", d.info.text())
        self.assertIn("puntos de control", d.summary.text())
        self.assertTrue(d.noise.isHidden())
        self.assertEqual(len(d.frames[1].grids), 2)
        data = d.data
        select(d.model, "affine")
        self.assertIs(d.data, data)
        self.assertIn("Afín", d.labels[1].text())
        d.frames[0].pixelSelected.emit(20, 9)
        self.assertIn("Conocido", d.readout.text())
        self.assertFalse(d.grab().isNull())
        select(d.scene, "texture")
        self.assertFalse(d.noise.isHidden())
        d.back.click()

        with tempfile.TemporaryDirectory() as folder:
            image = waves(50, 50)
            paths = [str(Path(folder, name)) for name in ("a.png", "b.png")]
            for k, path in enumerate(paths):
                to_qimage(image[:, k:44 + k].copy()).save(path)
            parent.set_files(paths)
            wait(win.worker, "los archivos en 17A")
            parent.deformable.click()
            d = parent.study
            wait(win.worker, "los archivos en 17B")
        self.assertEqual(d.scene.currentData(), "frames")
        self.assertIn("44", d.info.text())
        self.assertEqual(len(d.frames[1].grids), 1)
        self.assertNotIn("Conocido", d.readout.text())
        self.assertTrue(d.amplitude.isHidden())
        self.assertFalse(d.grab().isNull())


if __name__ == "__main__":
    unittest.main()
