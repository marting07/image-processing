"""Dígitos manuscritos desde el menú de Visión II y dibujo en el lienzo."""

import os
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PyQt6.QtCore import QPoint, Qt
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication

from image_processing.adapters.waves import waves
from image_processing.app.window import MainWindow
from validation.checks import wait
from validation.reference import select


class DigitsWindowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_digits_methods_and_drawing(self):
        win = MainWindow()
        self.addCleanup(win.close)
        win.show()
        win._loaded("Ondas", waves(32, 32))
        win.digits_action.trigger()
        d = win.digits
        select(d.size_box, 300)
        select(d.scene, "figures")
        wait(win.worker, "los dígitos de prueba")
        self.assertIn("de 1797", d.summary.text())
        self.assertIn("Se usan 1 vecino", d.counts.text())
        self.assertEqual(len(d.cards.cards), 5)
        data = d.data
        select(d.model, "centers")
        self.assertIs(d.data, data)
        self.assertIn("centros", d.cards_title.text())
        d.frames[0].pixelSelected.emit(8 * 3 + 2, 2)
        self.assertIn("Verdadero · 3", d.readout.text())
        self.assertFalse(d.grab().isNull())

        d.draw.click()
        pad = d.study.pad
        # Un lienzo vacío no se puede reconocer.
        d.study.use.click()
        self.assertTrue(d.study.isVisible())
        QTest.mousePress(pad, Qt.MouseButton.LeftButton, pos=QPoint(100, 40))
        QTest.mouseMove(pad, QPoint(100, 110))
        QTest.mouseMove(pad, QPoint(100, 180))
        QTest.mouseRelease(pad, Qt.MouseButton.LeftButton, pos=QPoint(100, 180))
        self.assertEqual(pad.picture().shape, (220, 480, 3))
        self.assertEqual(pad.picture()[110, 100, 0], 255)
        d.study.use.click()
        self.assertIsNone(d.study)
        # Con 300 muestras no hay ningún 1 tan delgado.
        select(d.size_box, 1000)
        wait(win.worker, "el dibujo")
        self.assertEqual(d.scene.currentData(), "drawing")
        self.assertEqual(len(d.field.digits), 1)
        self.assertEqual(d.data.estimates["neighbors"].found, (1,))
        self.assertIn("Dibujo", d.info.text())
        d.frames[0].pixelSelected.emit(0, 0)
        self.assertEqual(d.cards.cards, ())


if __name__ == "__main__":
    unittest.main()
