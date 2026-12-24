"""Selección de semillas, recálculo y encadenamiento desde Segmentar."""

import os
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import numpy as np
from PyQt6.QtWidgets import QApplication

from image_processing.adapters.waves import waves
from image_processing.app.window import MainWindow
from image_processing.lab.region_growing import MAX_SEEDS
from validation.checks import wait
from validation.reference import select


class RegionGrowingWindowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.win = MainWindow()
        self.addCleanup(self.win.close)
        self.win.show()
        self.worker = self.win.worker
        self.win._loaded("Ondas", waves(64, 64))

    def open(self, experiment=False, known=False):
        if experiment:
            self.win.experiment_button.click()
        self.win.segmentation_button.click()
        parent = self.win.segmentation
        self.assertFalse(parent.seeds.isEnabled())
        if known:
            parent.slope.setValue(100)
            parent.noise.setValue(0)
            select(parent.scene, "shapes")
        wait(self.worker, "umbral")
        parent.seeds.click()
        wait(self.worker, "semillas")
        return parent, parent.study

    def test_click_adds_a_seed_and_other_views_inspect(self):
        _, d = self.open()
        self.assertEqual(d.seeds, [(32, 32)])
        d.frames[0].pixelSelected.emit(5, 6)
        wait(self.worker, "segunda semilla")
        self.assertEqual(d.seeds, [(32, 32), (5, 6)])
        self.assertEqual(len(d.data.growth.regions), 2)
        self.assertIn("Región 2, paso 0", d.readout.text())
        current = d.data
        d.frames[0].pixelSelected.emit(32, 32)
        d.frames[1].pixelSelected.emit(10, 10)
        self.assertIs(d.data, current)
        self.assertEqual(d.pixel, (10, 10))
        d.undo.click()
        wait(self.worker, "quitar")
        self.assertEqual(d.seeds, [(32, 32)])
        d.empty.click()
        wait(self.worker, "vaciar")
        self.assertIn("Pulsa la entrada", d.summary.text())
        self.assertFalse(d.undo.isEnabled())
        d.restore.click()
        wait(self.worker, "iniciales")
        self.assertEqual(len(d.data.growth.regions), 1)
        self.assertFalse(d.grab().isNull())

    def test_seed_limit_keeps_the_result(self):
        _, d = self.open()
        d._set_seeds([(i, 0) for i in range(MAX_SEEDS)])
        wait(self.worker, "límite")
        d.frames[0].pixelSelected.emit(40, 40)
        self.assertEqual(len(d.seeds), MAX_SEEDS)
        self.assertIsNotNone(d.data)
        self.assertIn("hasta 10", d.status.text())

    def test_known_scene_improves_the_global_threshold(self):
        parent, d = self.open(experiment=True, known=True)
        self.assertLess(parent.data.score.iou, .5)
        self.assertIn("IoU 1.0000", d.summary.text())
        self.assertFalse(d.promote.isVisible())
        select(d.median, 3)
        wait(self.worker, "mediana")
        self.assertLess(d.data.score.iou, 1)
        self.assertEqual(sorted(d.smoothed), [1, 3])
        d.back.click()
        self.assertIsNone(parent.study)
        self.assertIsNotNone(parent.data)
        self.assertIs(self.win.segmentation, parent)

    def test_error_retry_and_chain(self):
        parent, d = self.open(experiment=True)
        d.tolerance.setValue(20)
        self.win._error("simulado")
        self.assertIn("simulado", d.summary.text())
        self.assertIsNone(d.data)
        self.assertIsNotNone(parent.data)
        self.assertFalse(d.promote.isVisible())
        d.retry.click()
        wait(self.worker, "reintento")
        self.assertTrue(all(frame.isVisible() for frame in d.frames))
        expected = d.data.mask.copy()
        d.promote.click()
        wait(self.worker, "encadenar")
        self.assertIsNone(self.win.segmentation)
        np.testing.assert_array_equal(self.win.experiment.state.input, expected)

    def test_closing_the_parent_discards_the_seeds(self):
        parent, d = self.open()
        d.tolerance.setValue(10)
        parent.reject()
        wait(self.worker, "cierre")
        self.assertIsNone(self.win.segmentation)
        self.assertIsNone(self.worker.future)
