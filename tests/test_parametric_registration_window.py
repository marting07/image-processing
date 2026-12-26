"""Registro proyectivo desde el menú de Visión II."""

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
from image_processing.operations.matrix import project
from validation.checks import wait
from validation.reference import select


class ParametricWindowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_models_controls_and_files(self):
        win = MainWindow()
        self.addCleanup(win.close)
        win.show()
        win._loaded("Ondas", waves(128, 128))
        win.parametric_action.trigger()
        d = win.parametric
        wait(win.worker, "los tres modelos")
        self.assertIn("96 × 96", d.info.text())
        self.assertIn("puntos de control", d.summary.text())
        self.assertEqual(len(d.frames[0].rings), len(d.field.controls))
        data = d.data
        select(d.model, "translation")
        # Cambiar la vista no repite el ajuste.
        self.assertIs(d.data, data)
        self.assertIn("Traslación", d.labels[3].text())
        self.assertIn("+0   +0   +1", d.matrix.text())
        d.frames[0].pixelSelected.emit(10, 12)
        self.assertIn("Destino conocido", d.readout.text())
        self.assertFalse(d.grab().isNull())
        field = d.field
        d.levels.setValue(1)
        wait(win.worker, "un nivel")
        self.assertIs(d.field, field)

        with tempfile.TemporaryDirectory() as folder:
            image = waves(60, 60)
            paths = [str(Path(folder, name)) for name in ("a.png", "b.png")]
            for k, path in enumerate(paths):
                to_qimage(image[:, k:50 + k].copy()).save(path)
            d.set_files(paths)
            wait(win.worker, "los archivos")
        self.assertAlmostEqual(d.data.estimates["translation"].fit.matrix[0][2], -1, delta=.05)
        self.assertNotIn("control", d.table.text().lower())
        self.assertTrue(d.legend.isHidden() and d.horizontal.isHidden())
        # Los archivos propios parten de parejas. Una imagen tan pequeña no da suficientes.
        self.assertEqual(d.start.currentData(), "points")
        self.assertTrue(d.whole)
        self.assertIn("al menos 12", d.status.text())
        self.assertFalse(d.frames[0].rings)

        select(d.scene, "texture")
        wait(win.worker, "la textura")
        d.tx.setValue(40)
        wait(win.worker, "un movimiento grande")
        self.assertLess(d.data.estimates["projective"].mean, .05)
        self.assertIn("Solo las parejas", d.table.text())
        truth = d.field.truth

        with tempfile.TemporaryDirectory() as folder:
            paths = [str(Path(folder, name)) for name in ("a.png", "b.png")]
            for path, plane in zip(paths, (d.field.plane, d.field.second)):
                to_qimage(np.repeat(plane[:, :, None], 3, axis=2)).save(path)
            d.set_files(paths)
            wait(win.worker, "dos archivos con movimiento grande")
        found = project(d.data.estimates["projective"].fit.matrix, 48, 48)
        np.testing.assert_allclose(found, project(truth, 48, 48), atol=.1)
        self.assertEqual(len(d.frames[0].rings), len(d.data.links.fit.inliers))
        self.assertIn("Pareja", d.legend.text())
        self.assertFalse(d.legend.isHidden())
        d.back.click()
        self.assertIsNone(win.parametric)


if __name__ == "__main__":
    unittest.main()
