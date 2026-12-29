"""Verificación de parejas de rostros sintéticos."""

from PyQt6.QtWidgets import QPushButton

from image_processing.adapters import jobs
from image_processing.app.face_identification import GalleryDialog
from image_processing.app.face_network import FaceNetworkDialog
from image_processing.app.face_photos import PhotosDialog
from image_processing.app.verification_dialog import VerificationDialog
from image_processing.lab.face_verification import PEOPLE


class FacesDialog(VerificationDialog):
    title = "Verificación de rostros sintéticos"
    brand = "Rostros 21A"
    known_label = "Rostros sintéticos"
    preparing = "Dibujando las personas…"

    def _header(self):
        head = super()._header()
        self.gallery, self.photos, self.network = (
            QPushButton(text) for text in ("Galería 21B…", "Fotos 21C…", "Red 21D…"))
        for button, dialog in ((self.gallery, GalleryDialog), (self.photos, PhotosDialog),
                               (self.network, FaceNetworkDialog)):
            button.setAutoDefault(False)
            button.clicked.connect(lambda checked, kind=dialog: self._open_practice(kind))
            # Antes de los tres botones de zoom.
            head.insertWidget(head.count() - 3, button)
        return head

    def _share(self, study):
        # Las fotos reales tienen su propia luz y sus puntos ya están marcados a mano.
        if isinstance(study, GalleryDialog):
            study.light.setValue(self.light.value())
            study.error.setValue(self.error.value())

    def _field_job(self):
        return jobs.face_field, (self.light.value() / 100, self.noise.value())

    def _detection_job(self):
        return jobs.face_verification, (self.field, self.error.value(), *self._settings())

    def _show_result(self):
        super()._show_result()
        self.info.setText(f"{PEOPLE} personas de prueba")
        self.status.setText("Cada persona tiene cuatro fotos seguidas. El umbral se fija con otras "
                            f"{PEOPLE} personas.")
