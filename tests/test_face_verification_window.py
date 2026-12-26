"""Rostros sintéticos desde el menú de Visión II."""

import os
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PyQt6.QtWidgets import QApplication

from image_processing.adapters.waves import waves
from image_processing.app.window import MainWindow
from validation.checks import wait
from validation.reference import select


class FacesWindowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_methods_selection_and_threshold(self):
        win = MainWindow()
        self.addCleanup(win.close)
        win.show()
        win._loaded("Ondas", waves(32, 32))
        win.faces_action.trigger()
        d = win.faces
        wait(win.worker, "los rostros")
        # No hay forma de elegir una fotografía propia.
        self.assertEqual([d.scene.itemData(i) for i in range(d.scene.count())], ["figures"])
        self.assertIn("de 3040", d.summary.text())
        self.assertEqual(len(d.cards.cards), 5)
        self.assertEqual(len(d.frames[0].rings), 240)
        data = d.data
        select(d.model, "eyes")
        self.assertIs(d.data, data)
        self.assertEqual(len(d.frames[0].rings), 160)
        d.frames[0].pixelSelected.emit(64 * 5 + 3, 70)
        self.assertEqual(d.point.text(), "Persona 5   ·   Foto 2")
        # La última fila tiene espacios vacíos.
        d.frames[0].pixelSelected.emit(64 * 12 - 1, 64 * 7 - 1)
        self.assertEqual(d.cards.cards, ())
        field = d.field
        d.admitted.setValue(0)
        wait(win.worker, "el umbral")
        self.assertIs(d.field, field)
        self.assertIn("Distintas aceptadas 0.0 %", d.table.text())
        self.assertFalse(d.grab().isNull())
        d.reject()


if __name__ == "__main__":
    unittest.main()
