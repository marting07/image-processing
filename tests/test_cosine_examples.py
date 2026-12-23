"""Interacción local con los cuatro ejemplos de coseno."""

import os
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import numpy as np
from PyQt6.QtWidgets import QApplication

from image_processing.app.cosine_examples import Examples
from image_processing.operations.dct import dct


class CosineExamplesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def widget(self, width=80):
        plane = np.array([[x + y for x in range(width)] for y in range(3)], dtype=np.uint8)
        window = Examples(plane, 0, 0)
        self.addCleanup(window.close)
        window.resize(1080, 600)
        window.show()
        self.app.processEvents()
        return window

    def test_profile_position_and_types(self):
        widget = self.widget()
        self.assertEqual(widget.kind.currentData(), 2)
        self.assertEqual(widget.canvas.segment, ((0, 0), (63, 0)))
        widget.canvas.pixelSelected.emit(40, 2)
        self.assertEqual(widget.canvas.segment, ((8, 2), (71, 2)))
        for kind in (1, 2, 3, 4):
            widget.kind.setCurrentIndex(widget.kind.findData(kind))
            source, result = widget.graphs
            self.assertEqual(source.series[0], tuple(range(10, 74)))
            self.assertEqual(result.series[0], dct(source.series[0], kind))
            np.testing.assert_allclose(*source.series, atol=1e-9, rtol=0)
        widget.canvas.pixelSelected.emit(79, 1)
        self.assertEqual(widget.canvas.segment, ((16, 1), (79, 1)))
        widget.plots[1].sampleSelected.emit(5)
        self.assertIn("n = 5", widget.legends[0].text())
        self.assertIn("k = 5", widget.legends[1].text())

    def test_single_column(self):
        widget = self.widget(1)
        self.assertEqual(widget.kind.findData(1), -1)
        widget.canvas.pixelSelected.emit(0, 2)
        self.assertEqual(widget.graphs[0].series, ((2.0,), (2.0,)))

    def test_odd_extension_and_noise(self):
        widget = self.widget()
        widget.show_topic("odd")
        self.assertFalse(widget.canvas.isVisible())
        self.assertIn("-5.04892", widget.table.text())
        source, result = widget.graphs
        self.assertEqual(result.series[0][0], 19)
        np.testing.assert_allclose(*result.series, atol=1e-9, rtol=0)
        np.testing.assert_allclose(*source.series, atol=1e-9, rtol=0)

        widget.show_topic("noise")
        self.assertTrue(widget.keep.isVisible())
        self.assertIn("RMSE", widget.info.text())
        self.assertEqual(widget.keep.value(), 16)
        widget.keep.setValue(0)
        self.assertEqual(widget.graphs[0].series[2], (0.0,) * 64)
        widget.keep.setValue(64)
        source, result = widget.graphs
        self.assertEqual(result.series[0], result.series[1])
        np.testing.assert_allclose(source.series[1], source.series[2], atol=1e-9, rtol=0)

    def test_matrix_order_and_return_to_profile(self):
        widget = self.widget()
        widget.show_topic("passes")
        self.assertTrue(widget.order.currentData())
        self.assertFalse(widget.plots[0].isVisible())
        self.assertIn("10.3923", widget.matrices[1][1].text())
        final = widget.matrices[2][1].text()
        self.assertIn("30.9839", final)
        widget.order.setCurrentIndex(1)
        self.assertIn("6.7082", widget.matrices[1][1].text())
        self.assertEqual(final, widget.matrices[2][1].text())
        widget.show_topic("profile")
        self.assertTrue(widget.plots[0].isVisible())
        self.assertFalse(widget.order.isVisible())
        self.assertFalse(widget.matrices[2][1].isVisible())
