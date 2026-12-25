"""Rectas desde Bordes, selección enlazada y errores en la interfaz."""

import os
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import numpy as np
from PyQt6.QtCore import QPoint, Qt
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication

from image_processing.adapters.waves import waves
from image_processing.app.window import MainWindow
from validation.checks import wait
from validation.reference import select


class LinesWindowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.win = MainWindow()
        self.addCleanup(self.win.close)
        self.win.show()
        self.worker = self.win.worker

    def open(self, image=None, known=False):
        self.win._loaded("Ondas", waves(64, 64) if image is None else image)
        self.win.corners_action.trigger()
        wait(self.worker, "puntos")
        if known:
            select(self.win.corners.scene, "figures")
            wait(self.worker, "esquinas")
        self.win.corners.edges.click()
        edges = self.win.corners.study
        wait(self.worker, "bordes")
        edges.high.setValue(14)
        wait(self.worker, "umbral")
        edges.lines.click()
        wait(self.worker, "rectas")
        return edges, edges.study

    def test_known_sides_and_linked_selection(self):
        edges, d = self.open(known=True)
        self.assertTrue(d.known)
        self.assertEqual(d.high.value(), 14)
        self.assertIn("de 14 lados", d.summary.text())
        self.assertGreaterEqual(len(d.data.match.found), 13)
        self.assertEqual(d.table.count(), len(d.data.lines))
        field = d.field
        d.table.setCurrentRow(2)
        self.assertEqual((d.current, d.accumulator.current), (2, 2))
        self.assertIn("Recta 3", d.point.text())
        # Pulsar la celda de otra recta mueve también la lista.
        line = d.data.lines[4]
        spot = d.accumulator.place(line.rho, line.theta)
        QTest.mouseClick(d.accumulator, Qt.MouseButton.LeftButton,
                         pos=QPoint(round(spot.x()), round(spot.y())))
        self.assertEqual((d.current, d.table.currentRow()), (4, 4))
        index, segment = d.data.segments[0]
        d.frames[0].pixelSelected.emit(round((segment.x1 + segment.x2) / 2),
                                       round((segment.y1 + segment.y2) / 2))
        self.assertEqual(d.current, index)
        d.frames[0].pixelSelected.emit(0, 255)
        self.assertIsNone(d.current)
        self.assertIn("Sin segmento", d.point.text())
        select(d.method, "window")
        self.assertTrue(d.separation.isEnabled())
        wait(self.worker, "ventana")
        self.assertIs(d.field, field)
        select(d.voting, False)
        wait(self.worker, "todos los ángulos")
        self.assertEqual(d.field.total, 180 * len(d.field.points))
        self.assertFalse(d.grab().isNull())
        d.back.click()
        self.assertIsNone(edges.study)
        self.assertIsNotNone(edges.data)

    def test_uniform_error_and_close(self):
        edges, d = self.open(image=np.full((40, 48), 90, dtype=np.uint8))
        self.assertIn("0 rectas", d.summary.text())
        self.assertIn("Ninguna celda", d.readout.text())
        d.accumulator.cellSelected.emit(0.0, 0.0)
        self.assertIsNone(d.current)
        self.assertFalse(d.grab().isNull())
        # El error llega a Rectas y no a las dos ventanas anteriores.
        self.win._error("prueba")
        self.assertIn("prueba", d.summary.text())
        self.assertIsNotNone(edges.data)
        d.retry.click()
        wait(self.worker, "reintento")
        self.assertIsNotNone(d.data)
        self.win.corners.reject()
        self.assertIsNone(self.win.corners)


if __name__ == "__main__":
    unittest.main()
