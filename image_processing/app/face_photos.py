"""Verificación con fotografías reales de una carpeta local. No guarda ni envía nada."""

from PyQt6.QtWidgets import QFileDialog, QPushButton

from image_processing.adapters import jobs
from image_processing.app.signal_controls import choice, number
from image_processing.app.verification_dialog import VerificationDialog
from image_processing.lab.face_photos import COUNTS


class PhotosDialog(VerificationDialog):
    title = "Verificación con fotografías reales"
    brand = "Fotos 21C"
    known_label = "Fotografías de MUCT"
    preparing = "Leyendo las fotos…"
    # Se recuerda mientras la aplicación está abierta y no se escribe en el disco.
    folder = ""

    def _header(self):
        head = super()._header()
        self.browse = QPushButton("Elegir carpeta…")
        self.browse.setAutoDefault(False)
        self.browse.clicked.connect(self._browse)
        # Antes de los tres botones de zoom.
        head.insertWidget(head.count() - 3, self.browse)
        return head

    def _photo_controls(self):
        self.people = choice("Personas leídas", tuple((n, str(n)) for n in COUNTS))
        self.people.currentIndexChanged.connect(self.calculate)
        self.error = number("Error añadido a los puntos marcados en píxeles", 0, 3, 0, .5)
        self.error.setDecimals(1)
        self.error.setSuffix(" px")
        self.shift = number("Movimiento de cada foto en píxeles", 0, 8, 0)
        self.shift.setSuffix(" px")
        self.shift.valueChanged.connect(self.detect)
        # El ruido solo se añade a los dibujos. La base oculta este control.
        return (self.input_fields[1], ("Personas", self.people),
                ("Error añadido σ", self.error), ("Mover cada foto σ", self.shift))

    def _browse(self):
        folder = QFileDialog.getExistingDirectory(self, "Carpeta de MUCT", self.folder)
        if folder:
            self.set_folder(folder)

    def set_folder(self, folder):
        type(self).folder = folder
        self.calculate()

    def calculate(self):
        if self.folder:
            super().calculate()
        else:
            self.clear("Elige la carpeta donde descargaste MUCT. Las fotos no salen de este equipo.")
            self.retry.hide()
        for widget in (self.noise_label, self.noise, self.channel_label, self.channel, self.framing):
            widget.hide()

    def _corner(self):
        return self.field.corner

    def _person(self, place):
        """Número que usa el corpus."""
        return self.field.test[place].person

    def _field_job(self):
        return jobs.face_photos_field, (self.folder, self.people.currentData())

    def _detection_job(self):
        return jobs.face_photos, (self.field, self.error.value(), self.shift.value(),
                                  *self._settings())

    def _show_result(self):
        super()._show_result()
        tested, fixed = (len({p.person for p in photos})
                         for photos in (self.field.test, self.field.validation))
        self.info.setText(f"{tested} personas y {len(self.field.test)} fotos de prueba")
        self.status.setText("Cada persona tiene dos o tres fotos seguidas, con luces distintas. El "
                            f"umbral se fija con otras {fixed} personas.")
