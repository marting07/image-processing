"""Umbral, selección de regiones y encadenamiento desde la interfaz."""

import os
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import numpy as np
from PyQt6.QtWidgets import QApplication

from image_processing.adapters.waves import waves
from image_processing.app.window import MainWindow
from validation.checks import wait
from validation.reference import select


class SegmentationWindowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.win = MainWindow()
        self.addCleanup(self.win.close)
        self.win.show()
        self.worker = self.win.worker

    def open(self, experiment=False, image=None):
        self.assertFalse(self.win.segmentation_button.isEnabled())
        self.win._loaded("Ondas", waves(64, 64) if image is None else image)
        if experiment:
            self.win.experiment_button.click()
        self.win.segmentation_button.click()
        wait(self.worker, "segmentación")
        return self.win.segmentation

    def test_known_shapes_and_selected_region(self):
        d = self.open()
        self.assertFalse(d.can_chain)
        select(d.scene, "shapes")
        wait(self.worker, "figuras")
        self.assertIn("IoU 0.9798", d.summary.text())
        # El cambio de tamaño vuelve a encuadrar la escena completa.
        self.assertTrue(all(f._fit for f in d.frames))
        # El ruido contiguo amplía la caja conocida de x 140–225, y 40–87.
        d.frames[2].pixelSelected.emit(180, 60)
        self.assertIn("Caja x 140–226, y 39–89", d.readout.text())
        self.assertEqual(d.frames[0].region.label, d.data.components.labels[60, 180])
        d.frames[0].pixelSelected.emit(10, 10)
        self.assertIsNone(d.frames[0].region)
        d.frames[1].zoom_in()
        self.assertEqual(len({f.zoom_factor for f in d.frames}), 1)
        self.assertFalse(d.grab().isNull())

    def test_manual_starts_from_otsu(self):
        d = self.open()
        level = d.data.level
        self.assertFalse(d.level.isEnabled())
        self.assertIn("Separabilidad", d.classes.text())
        select(d.method, "manual")
        wait(self.worker, "manual")
        self.assertTrue(d.level.isEnabled())
        self.assertEqual(d.data.level, level)
        self.assertIn("100.0 %", d.classes.text())
        d.level.setValue(level + 30)
        wait(self.worker, "otro umbral")
        self.assertEqual(d.data.level, level + 30)
        self.assertIn(f"Otsu elegiría T = {level}", d.classes.text())

    def test_chain_uses_the_filtered_mask(self):
        d = self.open(True)
        original = self.win.session.original.copy()
        select(d.scene, "shapes")
        wait(self.worker, "figuras")
        self.assertFalse(d.promote.isVisible())
        select(d.scene, "image")
        d.minimum.setValue(300)
        wait(self.worker, "área")
        self.assertLess(len(d.data.components.regions), d.data.found)
        expected = d.data.mask.copy()
        d.promote.click()
        wait(self.worker, "encadenar")
        self.assertIsNone(self.win.segmentation)
        np.testing.assert_array_equal(self.win.experiment.state.input, expected)
        np.testing.assert_array_equal(self.win.session.original, original)

    def test_uniform_input_error_cancel_and_crop(self):
        d = self.open(True, np.full((40, 520), 90, dtype=np.uint8))
        self.assertIsNone(d.data)
        self.assertIn("un solo nivel", d.summary.text())
        self.assertFalse(d.promote.isEnabled())
        select(d.method, "manual")
        wait(self.worker, "manual")
        self.assertEqual(d.data.plane.shape, (40, 512))
        self.assertFalse(d.promote.isEnabled())
        self.assertIn("un solo nivel", d.classes.text())
        d.minimum.setValue(5)
        d.cancel.click()
        wait(self.worker, "descarte")
        self.assertIsNone(d.data)
        d.retry.click()
        wait(self.worker, "reintento")
        self.assertIsNotNone(d.data)
