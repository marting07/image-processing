"""Fotografías de una carpeta local desde la práctica 21A."""

import os
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PyQt6.QtWidgets import QApplication

from image_processing.adapters.waves import waves
from image_processing.app import face_photos
from image_processing.app.window import MainWindow
from tests.muct_sample import write_sample
from validation.checks import wait
from validation.reference import select


class PhotosWindowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_folder_results_and_selection(self):
        win = MainWindow()
        self.addCleanup(win.close)
        win.show()
        win._loaded("Ondas", waves(32, 32))
        win.faces_action.trigger()
        faces = win.faces
        with (TemporaryDirectory() as folder, patch.object(face_photos, "COUNTS", (6,)),
              patch.object(face_photos.PhotosDialog, "folder", "")):
            write_sample(folder, 6, 3)
            faces.photos.click()
            d = faces.study
            self.assertIn("Elige la carpeta", d.summary.text())
            self.assertFalse(d.noise.isVisible())
            d.passes.setValue(1)
            self.assertIsNone(d.data)
            with patch.object(face_photos.QFileDialog, "getExistingDirectory", return_value=folder):
                d.browse.click()
            wait(win.worker, "las fotos")
            self.assertEqual(d.info.text(), "3 personas y 9 fotos de prueba")
            self.assertIn("de 9 parejas", d.summary.text())
            self.assertEqual(len(d.frames[0].rings), 27)
            self.assertFalse(d.noise.isVisible() or d.channel.isVisible())
            d.frames[0].pixelSelected.emit(64 * 4 + 3, 5)
            self.assertEqual(d.point.text(), "Persona 3   ·   Foto 2")
            field = d.field
            select(d.tone, "mean")
            wait(win.worker, "la intensidad")
            self.assertIs(d.field, field)
            d.frames[0].pixelSelected.emit(64 * 11, 5)
            self.assertEqual(d.cards.cards, ())
            self.assertFalse(d.grab().isNull())
            d.reject()
        faces.reject()


if __name__ == "__main__":
    unittest.main()
