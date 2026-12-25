"""Bordes desde Puntos, umbrales, perfil y encadenamiento en la interfaz."""

import os
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import numpy as np
from PyQt6.QtWidgets import QApplication

from image_processing.adapters.waves import waves
from image_processing.app.window import MainWindow
from validation.checks import wait
from validation.reference import select


class EdgesWindowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.win = MainWindow()
        self.addCleanup(self.win.close)
        self.win.show()
        self.worker = self.win.worker

    def open(self, experiment=False, image=None, known=False):
        self.win._loaded("Ondas", waves(64, 64) if image is None else image)
        if experiment:
            self.win.experiment_button.click()
        self.win.corners_action.trigger()
        wait(self.worker, "puntos")
        parent = self.win.corners
        if known:
            select(parent.scene, "figures")
            wait(self.worker, "esquinas")
        parent.edges.click()
        wait(self.worker, "bordes")
        return parent.study

    def test_known_contours_reuse_the_gradient(self):
        d = self.open(known=True)
        self.assertTrue(d.known)
        self.assertIn("4 trazos", d.summary.text())
        self.assertIn("100.0 %", d.summary.text())
        self.assertIn("Fuerte", d.point.text())
        self.assertTrue(d.profile.points)
        field = d.field
        d.ratio.setValue(100)
        wait(self.worker, "umbral")
        self.assertIs(d.field, field)
        d.frames[0].pixelSelected.emit(0, 20)
        self.assertIn("No es máximo", d.point.text())
        self.assertIn("marco", d.readout.text())
        select(d.operator, "sobel")
        self.assertFalse(d.sigma.isEnabled())
        wait(self.worker, "Sobel")
        self.assertIsNot(d.field, field)
        self.assertFalse(d.grab().isNull())
        parent = self.win.corners
        d.back.click()
        self.assertIsNone(parent.study)
        self.assertIsNotNone(parent.data)
        self.assertIs(self.win.corners, parent)

    def test_chain_uses_the_edge_mask(self):
        d = self.open(experiment=True)
        original = self.win.session.original.copy()
        d.high.setValue(4)
        wait(self.worker, "umbral")
        self.assertTrue(d.promote.isVisible())
        expected = d.data.edges.mask.copy()
        self.assertTrue(expected.any())
        d.promote.click()
        wait(self.worker, "encadenar")
        self.assertIsNone(self.win.corners)
        np.testing.assert_array_equal(self.win.experiment.state.input, expected)
        np.testing.assert_array_equal(self.win.session.original, original)

    def test_uniform_crop_error_and_close(self):
        d = self.open(experiment=True, image=np.full((40, 520), 90, dtype=np.uint8))
        self.assertIn("Recorte central", d.info.text())
        self.assertFalse(d.promote.isVisible())
        self.assertIn("0 trazos", d.summary.text())
        self.assertIn("no hay dirección", d.readout.text())
        # Los errores del proceso llegan a la práctica abierta y no a Puntos.
        self.win._error("prueba")
        self.assertIn("prueba", d.summary.text())
        self.assertIsNotNone(self.win.corners.data)
        d.retry.click()
        wait(self.worker, "reintento")
        self.assertIsNotNone(d.data)
        self.win.corners.reject()
        self.assertIsNone(self.win.corners)
