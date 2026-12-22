"""Edición modal y orientación de un núcleo asimétrico."""

import os
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PyQt6.QtWidgets import QApplication, QDialog

from image_processing.app.kernel_editor import KernelEditor
from image_processing.operations.convolution import Kernel


INITIAL = Kernel(((1, 2, 3), (4, 5, 6), (7, 8, 9)), 45, -1)


class KernelEditorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def editor(self, operation):
        dialog = KernelEditor(INITIAL, operation)
        self.addCleanup(dialog.close)
        dialog.show()
        self.app.processEvents()
        return dialog

    def test_live_orientation_and_signed_sum(self):
        for operation in ("convolution", "correlation"):
            with self.subTest(operation=operation):
                dialog = self.editor(operation)
                self.assertTrue(dialog.isModal())
                dialog.weights[0].setValue(-50)
                expected = [-50, 2, 3, 4, 5, 6, 7, 8, 9]
                if operation == "convolution":
                    expected.reverse()
                self.assertEqual([int(cell.text()) for cell in dialog.effective], expected)
                self.assertIn("-6", dialog.mass.text())
                dialog.cancel.click()
                self.assertEqual(dialog.result(), QDialog.DialogCode.Rejected)
                self.assertFalse(dialog.isVisible())
                self.assertEqual(dialog.kernel, INITIAL)

    def test_accept_preserves_entered_orientation_and_bounds(self):
        dialog = self.editor("convolution")
        dialog.weights[0].setValue(-1000)
        dialog.weights[8].setValue(1000)
        dialog.divisor.setValue(0)
        dialog.offset.setValue(-256)
        self.assertEqual((dialog.divisor.value(), dialog.offset.value()), (1, -255))
        dialog.divisor.setValue(100000)
        dialog.offset.setValue(256)
        dialog.confirm.click()
        self.assertEqual(dialog.result(), QDialog.DialogCode.Accepted)
        expected = Kernel(((-999, 2, 3), (4, 5, 6), (7, 8, 999)), 99999, 255)
        self.assertEqual(dialog.kernel, expected)

    def test_restore_includes_normalization_and_preview(self):
        dialog = self.editor("convolution")
        dialog.weights[1].setValue(-12)
        dialog.divisor.setValue(2)
        dialog.offset.setValue(128)
        dialog.reset.click()
        self.assertEqual(dialog.effective[7].text(), "2")
        self.assertIn("45", dialog.mass.text())
        dialog.confirm.click()
        self.assertEqual(dialog.kernel, INITIAL)

    def test_rejects_other_sizes(self):
        with self.assertRaises(ValueError):
            KernelEditor(Kernel(((1,),)), "correlation")
