"""Edición modal de matrices sobre dimensiones sintéticas."""

import os
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PyQt6.QtWidgets import QApplication, QDialog

from image_processing.app.matrix_editor import MatrixEditor
from image_processing.operations.matrix import IDENTITY, affine


class MatrixEditorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def editor(self, initial=IDENTITY):
        dialog = MatrixEditor(7, 5, initial)
        self.addCleanup(dialog.close)
        dialog.show()
        self.app.processEvents()
        return dialog

    def test_preserves_projective_precision_and_scale(self):
        initial = ((2.0, 1 / 3, 0.0), (0.0, 2.0, -1.1), (1e-18, 1 / 711, 2.0))
        dialog = self.editor(initial)
        self.assertTrue(dialog.isModal())
        dialog.confirm.click()
        self.assertEqual(dialog.result(), QDialog.DialogCode.Accepted)
        self.assertEqual(dialog.value, initial)

    def test_inline_errors_and_recovery(self):
        dialog = self.editor()
        for value in ("0", "", "nan", "1e999"):
            dialog.direct[8].setText(value)
            dialog.accept()
            self.assertTrue(dialog.isVisible())
            self.assertTrue(dialog.message.text())
            self.assertFalse(dialog.confirm.isEnabled())
            self.assertTrue(all(not cell.text() for cell in dialog.reverse))
        dialog.direct[8].setText("1")
        dialog.direct[6].setText("0,125")
        self.assertEqual(float(dialog.reverse[6].text()), -0.125)
        self.assertFalse(dialog.message.text())
        dialog.confirm.click()
        self.assertEqual(dialog.value[2], (0.125, 0.0, 1.0))

    def test_composition_with_both_pivots(self):
        params = dict(tx=3, ty=-2, sx=2, sy=0.5, shear_x=4, shear_y=-7, angle=60)
        for centered in (True, False):
            dialog = self.editor()
            dialog.pivot.setCurrentIndex(0 if centered else 1)
            for key, value in params.items():
                dialog.params[key].setText(str(value))
            self.assertFalse(dialog.confirm.isEnabled())
            dialog.generate.click()
            dialog.confirm.click()
            self.assertEqual(dialog.value, affine(7, 5, centered=centered, **params))

    def test_invalid_composition_and_identity(self):
        dialog = self.editor(affine(7, 5, tx=3))
        dialog.params["sx"].setText("0")
        dialog.generate.click()
        self.assertIn("singular", dialog.message.text())
        self.assertFalse(dialog.confirm.isEnabled())
        dialog.reset.click()
        dialog.confirm.click()
        self.assertEqual(dialog.value, IDENTITY)

    def test_cancel_discards_changes(self):
        dialog = self.editor()
        dialog.direct[2].setText("8")
        dialog.reject()
        self.assertEqual(dialog.value, IDENTITY)

    def test_compact_display_keeps_full_precision_when_focused_and_reset(self):
        initial = affine(7, 5, angle=15)
        dialog = self.editor(initial)
        cell = dialog.direct[1]
        self.assertEqual(float(cell.toolTip()), initial[0][1])
        self.assertLess(len(cell.text()), len(cell.toolTip()))
        cell.setFocus()
        self.app.processEvents()
        self.assertEqual(float(cell.text()), initial[0][1])
        dialog.confirm.setFocus()
        self.app.processEvents()
        self.assertEqual(float(cell.toolTip()), initial[0][1])
        dialog.reset.click()
        dialog.confirm.click()
        self.assertEqual(dialog.value, IDENTITY)
