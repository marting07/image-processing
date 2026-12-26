"""Encuadre de imágenes mayores que el recorte de cada práctica."""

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


class FramingWindowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.win = MainWindow()
        self.addCleanup(self.win.close)
        self.win.show()

    def test_photo_opens_reduced_and_children_reduce_the_original(self):
        # Un rectángulo claro fuera del recorte central.
        image = np.zeros((300, 1200), dtype=np.uint8)
        image[:, :300] = 200
        self.win._loaded("Foto", image)
        self.win.classes_action.trigger()
        d = self.win.classes
        d.size_box.setValue(2)
        # Cambiar un control durante la reducción no la pierde.
        wait(self.win.worker, "las clases de la foto")
        self.assertIn("Reducida   ·   512 × 128", d.info.text())
        self.assertEqual(d.field.plane.shape, (128, 512))
        self.assertGreater(d.field.plane[:, :120].min(), 190)
        d.merge.click()
        study = d.study
        wait(self.win.worker, "las regiones de la foto")
        self.assertTrue(study.whole)
        self.assertEqual(study.field.plane.shape, (64, 256))
        self.assertEqual(len(study.estimate.sizes), 2)
        study.reject()
        select(d.framing, "crop")
        d.size_box.setValue(1)
        wait(self.win.worker, "el recorte")
        self.assertIn("Recorte central   ·   512 × 300", d.info.text())
        self.assertEqual(d.field.plane.max(), 0)
        select(d.scene, "figures")
        wait(self.win.worker, "la escena")
        self.assertTrue(d.framing.isHidden())

    def test_moderate_and_small_images(self):
        self.win._loaded("Ondas", waves(600, 80))
        self.win.regularization_action.trigger()
        d = self.win.regularization
        wait(self.win.worker, "el recorte")
        self.assertFalse(d.framing.isHidden())
        self.assertIn("Recorte central   ·   256 × 64", d.info.text())
        select(d.framing, "whole")
        wait(self.win.worker, "la reducción")
        # La FFT exige potencias de dos y todavía recorta lo que sobra.
        self.assertIn("Parte reducida   ·   256 × 32", d.info.text())
        d.reject()
        self.win._loaded("Ondas", waves(64, 64))
        self.win.corners_action.trigger()
        d = self.win.corners
        wait(self.win.worker, "la imagen completa")
        self.assertTrue(d.framing.isHidden())
        self.assertIn("Completa", d.info.text())

    def test_own_frames_can_be_reduced(self):
        self.win._loaded("Ondas", waves(64, 64))
        self.win.parametric_action.trigger()
        d = self.win.parametric
        wait(self.win.worker, "la entrada")
        with tempfile.TemporaryDirectory() as folder:
            paths = [str(Path(folder, f"{k}.png")) for k in range(2)]
            for path in paths:
                to_qimage(waves(512, 320)).save(path)
            d.set_files(paths)
            wait(self.win.worker, "el recorte de los archivos")
            self.assertFalse(d.framing.isHidden())
            self.assertEqual(d.field.plane.shape, (256, 256))
            select(d.framing, "whole")
            wait(self.win.worker, "los archivos reducidos")
            self.assertEqual(d.field.plane.shape, (160, 256))


if __name__ == "__main__":
    unittest.main()
