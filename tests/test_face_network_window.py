"""Red que compara rostros desde la práctica 21A, con dibujos y con una carpeta."""

import os
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PyQt6.QtWidgets import QApplication

from image_processing.adapters.waves import waves
from image_processing.app import face_network
from image_processing.app.window import MainWindow
from tests.muct_sample import write_sample
from validation.checks import wait
from validation.reference import select


class FaceNetworkWindowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_training_selection_and_folder(self):
        win = MainWindow()
        self.addCleanup(win.close)
        win.show()
        win._loaded("Ondas", waves(32, 32))
        win.faces_action.trigger()
        faces = win.faces
        with (TemporaryDirectory() as folder, patch.object(face_network, "COUNTS", (24,)),
              patch.object(face_network.PhotosDialog, "folder", "")):
            write_sample(folder, 24, 2)
            faces.network.click()
            d = faces.study
            wait(win.worker, "la red")
            self.assertEqual(d.info.text(), "Enseñan 8 personas   ·   Validan 4   ·   Miden 12")
            self.assertIn("de 36 parejas", d.summary.text())
            self.assertFalse(d.noise.isVisible() or d.browse.isVisible())
            self.assertEqual(len(d.learning.curves[0][1]), 60)
            field, trained = d.field, d.trained
            select(d.model, "whole")
            self.assertIn("Recorte completo", d.summary.text())
            d.admitted.setValue(5)
            wait(win.worker, "el umbral")
            # Cambiar el umbral no repite el entrenamiento.
            self.assertEqual(d.trained.network, trained.network)
            self.assertIs(d.field, field)
            d.frames[0].pixelSelected.emit(64 * 4, 5)
            self.assertEqual(d.point.text(), "Persona 4   ·   Foto 2")
            select(d.origin_box, "photos")
            self.assertIn("Elige la carpeta", d.summary.text())
            self.assertIsNone(d.data)
            with patch.object(face_network.QFileDialog, "getExistingDirectory", return_value=folder):
                d.browse.click()
            wait(win.worker, "las fotos")
            self.assertIn("de 12 parejas", d.summary.text())
            self.assertFalse(d.grab().isNull())
            d.reject()
        faces.reject()


if __name__ == "__main__":
    unittest.main()
