"""Galería de rostros sintéticos desde la práctica 21A."""

import os
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PyQt6.QtWidgets import QApplication

from image_processing.adapters.waves import waves
from image_processing.app.window import MainWindow
from validation.checks import wait
from validation.reference import select


class GalleryWindowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_gallery_from_the_verification(self):
        win = MainWindow()
        self.addCleanup(win.close)
        win.show()
        win._loaded("Ondas", waves(32, 32))
        win.faces_action.trigger()
        faces = win.faces
        wait(win.worker, "los rostros")
        faces.error.setValue(0)
        faces.gallery.click()
        d = faces.study
        self.assertEqual((d.error.value(), d.light.value(), d.noise.value()), (0, 40, 5))
        wait(win.worker, "la galería")
        self.assertEqual([d.scene.itemData(i) for i in range(d.scene.count())], ["figures"])
        self.assertEqual((len(d.cards.cards), len(d.strip.images)), (5, 10))
        self.assertIn("de 60", d.summary.text())
        self.assertIn("Inscrita", d.point.text())
        field, data = d.field, d.data
        select(d.model, "whole")
        self.assertIs(d.data, data)
        d.frames[0].pixelSelected.emit(5, 64 * 9)
        self.assertIn("Ausente", d.point.text())
        select(d.enrolled, 5)
        wait(win.worker, "una galería pequeña")
        self.assertIs(d.field, field)
        self.assertIn("de 15", d.summary.text())
        # Con 75 consultas la última fila tiene espacios vacíos.
        d.frames[0].pixelSelected.emit(64 * 12 - 1, 64 * 7 - 1)
        self.assertEqual(d.cards.cards, ())
        self.assertFalse(d.grab().isNull())
        d.reject()
        self.assertIsNone(faces.study)
        faces.reject()


if __name__ == "__main__":
    unittest.main()
