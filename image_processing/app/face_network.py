"""Red pequeña que aprende a comparar rostros, con dibujos o con fotos de una carpeta local."""

from PyQt6.QtWidgets import QFileDialog, QLabel, QPushButton

from image_processing.adapters import jobs
from image_processing.adapters.images import to_qimage
from image_processing.app.face_photos import PhotosDialog
from image_processing.app.shape_plots import LearningPlot
from image_processing.app.signal_controls import choice, number
from image_processing.app.verification_dialog import VerificationDialog
from image_processing.lab.face_network import HIDDENS, MARGINS, OUTPUTS, Settings
from image_processing.lab.face_photos import COUNTS
from image_processing.lab.face_verification import patch_picture


LEARNED, CHECKED = "#ffb057", "#65e3cc"


class FaceNetworkDialog(VerificationDialog):
    title = "Red que compara rostros"
    brand = "Red 21D"
    known_label = "Rostros"
    preparing = "Preparando los rostros y las caras propias…"
    detecting = "Entrenando la red…"
    names = {"network": "Red", "faces": "Caras propias ponderadas", "whole": "Recorte completo"}

    def _header(self):
        head = super()._header()
        self.browse = QPushButton("Elegir carpeta…")
        self.browse.setAutoDefault(False)
        self.browse.clicked.connect(self._browse)
        # Antes de los tres botones de zoom.
        head.insertWidget(head.count() - 3, self.browse)
        return head

    def _controls(self):
        self.trained = None
        self.origin_box = choice("Rostros usados", (("drawn", "Dibujos"), ("photos", "Fotos de MUCT")))
        self.people = choice("Personas", tuple((n, str(n)) for n in COUNTS))
        self.outputs = choice("Neuronas de salida", tuple((n, str(n)) for n in OUTPUTS))
        self.outputs.setCurrentIndex(len(OUTPUTS) - 1)
        self.hidden = choice("Neuronas de la capa oculta",
                             tuple((n, str(n) if n else "Ninguna") for n in HIDDENS))
        self.margin = choice("Margen entre personas distintas",
                             tuple((m, f"{m:.1f}") for m in MARGINS))
        self.admitted = number("Falsas aceptaciones admitidas en validación", 0, 20, 1)
        self.admitted.setSuffix(" %")
        self.model = choice("Descripción mostrada", tuple(self.names.items()))
        for box in (self.origin_box, self.people):
            box.currentIndexChanged.connect(self.calculate)
        for box in (self.outputs, self.hidden, self.margin):
            box.currentIndexChanged.connect(self.detect)
        self.admitted.valueChanged.connect(self.detect)
        self.model.currentIndexChanged.connect(self._show_model)
        # El ruido de los dibujos es fijo. La base oculta este control.
        return (self._row((self.input_fields[1], ("Rostros", self.origin_box),
                           ("Personas", self.people), ("Admitir hasta", self.admitted))),
                self._row((("Salidas", self.outputs), ("Capa oculta", self.hidden),
                           ("Margen", self.margin), ("Ver", self.model))))

    def _fill_side(self, column):
        super()._fill_side(column)
        column.addWidget(QLabel(
            f"Rechazo por época · <span style='color:{LEARNED}'>enseñanza</span> y "
            f"<span style='color:{CHECKED}'>validación</span>", objectName="muted"))
        self.learning = LearningPlot()
        self.learning.setFixedHeight(150)
        column.addWidget(self.learning)

    @property
    def folder(self):
        """Vacía con los dibujos. La carpeta es la misma que la de la 21C."""
        return PhotosDialog.folder if self.origin_box.currentData() == "photos" else ""

    def _browse(self):
        folder = QFileDialog.getExistingDirectory(self, "Carpeta de MUCT", PhotosDialog.folder)
        if folder:
            PhotosDialog.folder = folder
            self.calculate()

    def calculate(self):
        photos = self.origin_box.currentData() == "photos"
        self.browse.setVisible(photos)
        self.trained = None
        if photos and not self.folder:
            self.clear("Elige la carpeta donde descargaste MUCT. Las fotos no salen de este equipo.")
            self.retry.hide()
        else:
            super().calculate()
        for widget in (self.noise_label, self.noise, self.channel_label, self.channel, self.framing):
            widget.hide()

    def _marks(self):
        return 3

    def _picture(self, place):
        return to_qimage(patch_picture(self.field.patches[2][place], "plane"))

    def _corner(self):
        return self.field.corner

    def _person(self, place):
        """Con fotos es el número que usa el corpus."""
        return self.field.test[place].person + (not self.folder)

    def _field_job(self):
        return jobs.face_network_field, (self.folder, self.people.currentData())

    def _detection_job(self):
        settings = Settings(self.outputs.currentData(), self.hidden.currentData(),
                            self.margin.currentData())
        return jobs.face_network, (self.field, settings, self.admitted.value() / 100, self.trained)

    def _receive(self, data):
        self.trained = data.trained
        super()._receive(data)

    def _show_result(self):
        super()._show_result()
        trained = self.data.trained
        taught, fixed, tested = (len({p.person for p in photos}) for photos in self.field[:3])
        self.info.setText(f"Enseñan {taught} personas   ·   Validan {fixed}   ·   Miden {tested}")
        self.learning.show_curves(((LEARNED, [e.training for e in trained.epochs]),
                                   (CHECKED, [e.validation for e in trained.epochs])), trained.best)
        self.status.setText(f"Se conserva la época {trained.best} de {len(trained.epochs)}. Los "
                            f"gradientes difieren de los numéricos en {trained.gap:.0e} como mucho.")
