"""Ventana de inspección del laboratorio."""

from functools import partial
from pathlib import Path

from PyQt6.QtCore import QEvent, Qt
from PyQt6.QtGui import QKeySequence
from PyQt6.QtWidgets import (
    QFileDialog, QHBoxLayout, QLabel, QMainWindow, QMenu, QPushButton, QStackedWidget, QVBoxLayout,
    QWidget,
)

from image_processing.adapters import jobs
from image_processing.adapters.images import IMAGE_FILTER, channel_image, to_qimage
from image_processing.app.camera import CameraDialog
from image_processing.app.canvas import ImageCanvas
from image_processing.app.comparison import Comparison
from image_processing.app.corners import CornersDialog
from image_processing.app.digit_convolution import ConvolutionDialog
from image_processing.app.digit_network import NetworkDialog
from image_processing.app.digit_recognition import DigitsDialog
from image_processing.app.face_verification import FacesDialog
from image_processing.app.experiment import ExperimentPanel
from image_processing.app.flow import FlowDialog
from image_processing.app.fourier import FourierDialog
from image_processing.app.histogram_classes import ClassesDialog
from image_processing.app.horn_flow import HornDialog
from image_processing.app.inspector import Inspector
from image_processing.app.integral import IntegralDialog
from image_processing.app.local_filters import LocalFiltersDialog
from image_processing.app.panorama import PanoramaDialog
from image_processing.app.parametric_registration import ParametricDialog
from image_processing.app.pattern_dialog import PATTERNS, PatternDialog
from image_processing.app.registration import RegistrationDialog
from image_processing.app.regularization import RegularizationDialog
from image_processing.app.representation import RepresentationDialog
from image_processing.app.segmentation import SegmentationDialog
from image_processing.app.shape_recognition import ShapesDialog
from image_processing.app.signals_dialog import SignalsDialog
from image_processing.app.spatial import SpatialDialog
from image_processing.app.stereo import StereoDialog
from image_processing.app.style import STYLE
from image_processing.app.worker import Worker
from image_processing.lab.session import Session

MODES = {
    "original": "Original", "gray": "Gris", "r": "Rojo", "g": "Verde", "b": "Azul",
    "compare": "Comparar RGB",
}
CHANNELS = ("r", "g", "b")
DEMO_PATH = Path.home() / "Pictures" / "image-processing" / "lena.jpg"


def button(text, action, shortcut=None):
    control = QPushButton(text)
    control.setCursor(Qt.CursorShape.PointingHandCursor)
    control.clicked.connect(lambda: action())
    if shortcut:
        control.setShortcut(QKeySequence(shortcut))
        control.setToolTip(control.shortcut().toString(QKeySequence.SequenceFormat.NativeText))
    return control


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Image Processing · Visión I")
        self.resize(1160, 760)
        self.setMinimumSize(920, 640)
        self.setStyleSheet(STYLE)
        self.session = None
        self.signals = None
        self.fourier = None
        self._study = None
        self.worker = Worker(self)
        self.worker.failed.connect(self._error)
        base = QWidget(objectName="base")
        self.setCentralWidget(base)
        layout = QVBoxLayout(base)
        layout.setSpacing(0)
        layout.setContentsMargins(0, 0, 0, 0)
        top = QWidget(objectName="top")
        bar = QHBoxLayout(top)
        bar.setContentsMargins(18, 13, 18, 13)
        self.brand = QLabel("Image Processing", objectName="brand")
        bar.addWidget(self.brand)
        bar.addSpacing(12)
        self.section = QLabel("Del archivo al píxel", objectName="muted")
        bar.addWidget(self.section)
        bar.addStretch()
        self.experiment_button = button("Experimentos", self._toggle_experiment, "Ctrl+E")
        bar.addWidget(self.experiment_button)
        self.signals_button = button("Señales", self._open_signals, "Ctrl+L")
        bar.addWidget(self.signals_button)
        self.spatial_button = button("Derivadas", partial(self._open_study, SpatialDialog), "Ctrl+D")
        bar.addWidget(self.spatial_button)
        self.integral_button = button("Integral", partial(self._open_study, IntegralDialog), "Ctrl+I")
        bar.addWidget(self.integral_button)
        self.fourier_button = button("Fourier", self._open_fourier, "Ctrl+F")
        bar.addWidget(self.fourier_button)
        self.filters_button = button("Filtros 9D", partial(self._open_study, LocalFiltersDialog),
                                     "Ctrl+Shift+D")
        self.filters_button.setToolTip("Mediana y morfología · Ctrl+Shift+D")
        bar.addWidget(self.filters_button)
        self.registration_button = button("Registro", self._open_registration, "Ctrl+R")
        bar.addWidget(self.registration_button)
        self.stereo_button = button("Estéreo", self._open_stereo, "Ctrl+T")
        bar.addWidget(self.stereo_button)
        self.flow_button = button("Flujo", partial(self._open_study, FlowDialog), "Ctrl+K")
        bar.addWidget(self.flow_button)
        self.segmentation_button = button("Segmentar", partial(self._open_study, SegmentationDialog),
                                          "Ctrl+G")
        self.segmentation_button.setToolTip("Segmentación por umbral y regiones · Ctrl+G")
        bar.addWidget(self.segmentation_button)
        self.vision_button = QPushButton("Visión II ▾")
        self.vision_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.vision_button.setToolTip("Prácticas de Visión Computacional II")
        menu = QMenu(self.vision_button)
        self.corners_action = self._study_action(menu, "Puntos y líneas", CornersDialog, "Ctrl+P")
        self.regularization_action = self._study_action(menu, "Regularización", RegularizationDialog,
                                                        "Ctrl+U")
        self.horn_action = self._study_action(menu, "Flujo de Horn", HornDialog, "Ctrl+J")
        self.parametric_action = self._study_action(menu, "Registro proyectivo", ParametricDialog,
                                                    "Ctrl+B")
        self.panorama_action = self._study_action(menu, "Panorámica", PanoramaDialog,
                                                  "Ctrl+Shift+P")
        self.classes_action = self._study_action(menu, "Segmentación por clases", ClassesDialog,
                                                 "Ctrl+Shift+G")
        self.shapes_action = self._study_action(menu, "Reconocer figuras", ShapesDialog,
                                                "Ctrl+Shift+R")
        self.digits_action = self._study_action(menu, "Dígitos manuscritos", DigitsDialog,
                                                "Ctrl+Shift+N")
        self.network_action = self._study_action(menu, "Red neuronal", NetworkDialog,
                                                 "Ctrl+Shift+M")
        self.convolution_action = self._study_action(menu, "Red convolucional", ConvolutionDialog,
                                                     "Ctrl+Shift+L")
        self.faces_action = self._study_action(menu, "Rostros sintéticos", FacesDialog,
                                               "Ctrl+Shift+F")
        self.vision_button.setMenu(menu)
        bar.addWidget(self.vision_button)
        self.camera_button = button("Cámara", partial(self._open_study, CameraDialog), "Ctrl+M")
        bar.addWidget(self.camera_button)
        if DEMO_PATH.is_file():
            bar.addWidget(button("Lena", self.start_demo))
        self.pattern_button = button("Generar patrón", self.choose_pattern, "Ctrl+N")
        bar.addWidget(self.pattern_button)
        self.open_button = button("Abrir imagen", self.choose_image, "Ctrl+O")
        self.open_button.setObjectName("primary")
        bar.addWidget(self.open_button)
        self.bar = bar
        top.installEventFilter(self)
        layout.addWidget(top)

        self.pages = QStackedWidget()
        layout.addWidget(self.pages, 1)
        self.inspection = QWidget()
        self.experiment = ExperimentPanel(self.worker)
        self.pages.addWidget(self.inspection)
        self.pages.addWidget(self.experiment)
        body = QHBoxLayout(self.inspection)
        body.setContentsMargins(0, 0, 0, 0)
        body.setSpacing(0)
        stage = QVBoxLayout()
        stage.setContentsMargins(18, 14, 0, 12)
        stage.setSpacing(12)
        body.addLayout(stage, 1)
        self.canvas = ImageCanvas()
        self.comparison = Comparison()
        self.views = QStackedWidget()
        self.views.addWidget(self.canvas)
        self.views.addWidget(self.comparison)
        self.inspector = Inspector()
        body.addWidget(self.inspector)
        toolbar = QHBoxLayout()
        self.modes = {}
        for key, label in MODES.items():
            control = button(label, partial(self.show_mode, key))
            control.setCheckable(True)
            self.modes[key] = control
            toolbar.addWidget(control)
        toolbar.addStretch()
        self.color = True
        self.palettes = {}
        for use_color, text in ((False, "Intensidad"), (True, "Color")):
            control = button(text, partial(self.set_palette, use_color))
            control.setCheckable(True)
            control.setToolTip("Mostrar el componente aislado en su color" if use_color
                               else "Mostrar cada componente como intensidad de gris")
            self.palettes[use_color] = control
            toolbar.addWidget(control)
        stage.addLayout(toolbar)
        stage.addWidget(self.views, 1)
        footer = QHBoxLayout()
        self.info = QLabel("Sin imagen", objectName="muted")
        self.info.setTextFormat(Qt.TextFormat.PlainText)
        footer.addWidget(self.info, 1)
        self.zoom = QLabel("100 %", alignment=Qt.AlignmentFlag.AlignCenter)
        self.zoom.setMinimumWidth(64)
        footer.addWidget(button("−", lambda: self.active_canvas.zoom_out(), "Ctrl+-"))
        footer.addWidget(self.zoom)
        footer.addWidget(button("+", lambda: self.active_canvas.zoom_in(), "Ctrl++"))
        footer.addWidget(button("1:1", lambda: self.active_canvas.actual_size(), "Ctrl+1"))
        footer.addWidget(button("Ajustar", lambda: self.active_canvas.fit_image(), "Ctrl+0"))
        stage.addLayout(footer)
        self.status = QLabel(objectName="status")
        self.status.setTextFormat(Qt.TextFormat.PlainText)
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        self.experiment.message.connect(self.status.setText)
        self.canvas.pixelSelected.connect(self.select_pixel)
        self.inspector.selected.connect(self.select_pixel)
        self.inspector.representation.clicked.connect(self._open_representation)
        self.comparison.pixelSelected.connect(self.select_pixel)
        for canvas in (self.canvas, self.comparison.canvases[0]):
            canvas.zoomChanged.connect(self._zoom_changed)
        self._sync()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._fit_bar(event.size().width())

    def eventFilter(self, watched, event):
        # Un cambio de tipografía ensancha la barra sin cambiar el tamaño de la ventana.
        if event.type() == QEvent.Type.LayoutRequest and self.bar.minimumSize().width() > self.width():
            self._fit_bar(self.width())
        return super().eventFilter(watched, event)

    def _fit_bar(self, width):
        # Medir el contenido evita depender del ancho de cada tipografía.
        for section, brand, level in ((True, True, 0), (False, True, 0), (False, False, 0),
                                      (False, False, 1), (False, False, 2)):
            self.section.setVisible(section)
            self.brand.setVisible(brand)
            self._shorten(level)
            needed = self.bar.minimumSize().width()
            if needed <= width:
                return
        self.setMinimumWidth(needed)

    def _shorten(self, level):
        """Junta los botones en el nivel 1 y abrevia también las acciones en el 2."""
        self.bar.setSpacing(3 if level else 6)
        margin = 8 if level else 18
        self.bar.setContentsMargins(margin, 13, margin, 13)
        for control, label in ((self.filters_button, "Filtros" if level else "Filtros 9D"),
                               (self.pattern_button, "Patrón" if level > 1 else "Generar patrón"),
                               (self.open_button, "Abrir" if level > 1 else "Abrir imagen")):
            if control.text() != label:
                shortcut = control.shortcut()
                control.setText(label)
                control.setShortcut(shortcut)

    def _study_action(self, menu, text, dialog_type, shortcut):
        action = menu.addAction(text)
        action.setShortcut(QKeySequence(shortcut))
        action.triggered.connect(lambda: self._open_study(dialog_type))
        # Registrada en la ventana, la tecla actúa también con el menú cerrado.
        self.addAction(action)
        return action

    def _analysis_input(self):
        experimenting = self.pages.currentWidget() is self.experiment
        if experimenting:
            self.experiment.stop()
            image = self.experiment.state.input
            source = f"Entrada · Paso {self.experiment.state.steps}"
        else:
            image, source = self.session.original, "Original"
        self.worker.discard()
        return image, source, experimenting

    @property
    def integral(self):
        return self._study if isinstance(self._study, IntegralDialog) else None

    @property
    def filters(self):
        return self._study if isinstance(self._study, LocalFiltersDialog) else None

    @property
    def spatial(self):
        return self._study if isinstance(self._study, SpatialDialog) else None

    @property
    def registration(self):
        return self._study if isinstance(self._study, RegistrationDialog) else None

    @property
    def stereo(self):
        return self._study if isinstance(self._study, StereoDialog) else None

    @property
    def camera(self):
        return self._study if isinstance(self._study, CameraDialog) else None

    @property
    def segmentation(self):
        return self._study if isinstance(self._study, SegmentationDialog) else None

    @property
    def corners(self):
        return self._study if isinstance(self._study, CornersDialog) else None

    @property
    def classes(self):
        return self._study if isinstance(self._study, ClassesDialog) else None

    @property
    def shapes(self):
        return self._study if isinstance(self._study, ShapesDialog) else None

    @property
    def digits(self):
        return self._study if isinstance(self._study, DigitsDialog) else None

    @property
    def network(self):
        return self._study if isinstance(self._study, NetworkDialog) else None

    @property
    def convolution(self):
        return self._study if isinstance(self._study, ConvolutionDialog) else None

    @property
    def faces(self):
        return self._study if isinstance(self._study, FacesDialog) else None

    @property
    def panorama(self):
        return self._study if isinstance(self._study, PanoramaDialog) else None

    @property
    def parametric(self):
        return self._study if isinstance(self._study, ParametricDialog) else None

    @property
    def horn(self):
        return self._study if isinstance(self._study, HornDialog) else None

    @property
    def regularization(self):
        return self._study if isinstance(self._study, RegularizationDialog) else None

    @property
    def flow(self):
        return self._study if isinstance(self._study, FlowDialog) else None

    def _open_registration(self):
        self._open_study(RegistrationDialog)

    def _open_stereo(self):
        self._open_study(StereoDialog)

    def _open_study(self, dialog_type):
        image, source, experimenting = self._analysis_input()
        try:
            dialog = dialog_type(image, self.worker, source, self, experimenting=experimenting)
        except ValueError as error:
            self.status.setText(str(error))
            if experimenting:
                self.experiment.refresh_histograms()
            return
        self._study = dialog
        dialog.finished.connect(self._finish_study)
        dialog.open()
        dialog.calculate()

    def _finish_study(self):
        dialog, self._study = self._study, None
        self._finish_analysis(dialog)

    def _open_signals(self):
        experimenting = self.pages.currentWidget() is self.experiment
        if experimenting:
            state = self.experiment.state
            image, source = state.input, f"Entrada · Paso {state.steps}"
            x, y = self.experiment.selected_pixel
        else:
            image, source = self.session.original, "Original"
            x, y = self.session.x, self.session.y
        try:
            channel = "gray" if experimenting else self.session.mode
            self.signals = SignalsDialog(image, source, x, y, channel, self)
        except (ValueError, MemoryError) as error:
            self.status.setText(str(error) or "Memoria insuficiente para mostrar el perfil.")
            return
        self.signals.finished.connect(self._finish_signals)
        self.signals.open()

    def _finish_signals(self):
        self.signals.deleteLater()
        self.signals = None

    def _open_fourier(self):
        image, source, experimenting = self._analysis_input()
        dialog = FourierDialog(image, self.worker, source, self, experimenting=experimenting)
        self.fourier = dialog
        dialog.finished.connect(self._finish_fourier)
        dialog.open()
        if not experimenting and self.session.mode in CHANNELS:
            dialog.channel.setCurrentIndex(dialog.channel.findData(self.session.mode))
        if dialog.method.currentData() == "fft" or max(dialog.region.currentData()) <= 128:
            dialog.calculate()

    def _finish_fourier(self):
        dialog, self.fourier = self.fourier, None
        self._finish_analysis(dialog)

    def _finish_analysis(self, dialog):
        self.worker.discard()
        chosen = dialog.chosen
        dialog.deleteLater()
        self._sync()
        if chosen is not None:
            try:
                self.experiment.use_complete_plane(chosen)
            except (ValueError, MemoryError) as error:
                self._error(str(error) or "No hay memoria para usar la imagen elegida.")
        elif self.pages.currentWidget() is self.experiment:
            self.experiment.refresh_histograms()

    def _toggle_experiment(self):
        self.worker.discard()
        if self.pages.currentWidget() is self.inspection:
            if self.experiment.state is None:
                try:
                    self.experiment.load(self.session.original, self.session.x, self.session.y)
                except (MemoryError, ValueError, TypeError) as error:
                    self._error(str(error) or "Memoria insuficiente.")
                    return
            self.pages.setCurrentWidget(self.experiment)
            self.experiment.refresh_histograms()
            self.experiment_button.setText("Volver al visor")
            self.section.setText("Visión I   /   Experimentos")
        else:
            self.experiment.stop()
            self.pages.setCurrentWidget(self.inspection)
            self.experiment_button.setText("Experimentos")
            self.section.setText("Del archivo al píxel")
        self.experiment_button.setShortcut(QKeySequence("Ctrl+E"))
        self._sync()

    def start_demo(self):
        if DEMO_PATH.is_file():
            self.open_path(DEMO_PATH)
        else:
            self.generate("waves", 640, 448)

    @property
    def active_canvas(self):
        return self.canvas if self.views.currentWidget() is self.canvas else self.comparison.canvases[0]

    def _zoom_changed(self, factor):
        if self.sender() is not self.active_canvas:
            return
        self._show_zoom(factor)

    def _show_zoom(self, factor):
        self.zoom.setText(f"{100 * factor:.1f} %" if factor < 1 else f"{100 * factor:.0f} %")

    def _sync(self):
        session = self.session
        self.experiment_button.setEnabled(session is not None)
        self.signals_button.setEnabled(session is not None)
        self.spatial_button.setEnabled(session is not None)
        self.integral_button.setEnabled(session is not None)
        self.fourier_button.setEnabled(session is not None)
        self.filters_button.setEnabled(session is not None)
        self.registration_button.setEnabled(session is not None)
        self.stereo_button.setEnabled(session is not None)
        self.flow_button.setEnabled(session is not None)
        self.segmentation_button.setEnabled(session is not None)
        for control in (self.vision_button, self.corners_action, self.regularization_action,
                        self.horn_action, self.parametric_action, self.panorama_action,
                        self.classes_action, self.shapes_action, self.digits_action,
                        self.network_action, self.convolution_action,
                        self.faces_action):
            control.setEnabled(session is not None)
        self.camera_button.setEnabled(session is not None)
        self.pages.setEnabled(True)
        self.inspector.setEnabled(session is not None)
        for mode, control in self.modes.items():
            control.setEnabled(session is not None and (mode == "original" or session.original.ndim == 3))
            control.setChecked(session is not None and session.mode == mode)
        for color, control in self.palettes.items():
            active = session is not None and session.mode in (*CHANNELS, "compare")
            control.setChecked(active and self.color == color)
            control.setEnabled(active)
        if session:
            h, w = session.original.shape[:2]
            fmt = "RGB" if session.original.ndim == 3 else "Gris"
            short_name = self.info.fontMetrics().elidedText(session.name, Qt.TextElideMode.ElideMiddle, 250)
            self.info.setText(f"{short_name}     ·     {w} × {h} px     ·     {fmt}     ·     uint8")
            self.inspector.inspect(session)
        if self.pages.currentWidget() is self.experiment:
            self.status.setText("Elige una operación y ajusta sus parámetros. Aplicar calcula la imagen completa.")
        else:
            self.status.setText("Clic para inspeccionar    ·    Arrastra para desplazar    ·    Rueda para ampliar")

    def _open_representation(self):
        session = self.session
        if session is None or session.original.ndim != 3:
            return
        try:
            dialog = RepresentationDialog(session.original, session.x, session.y, self)
        except (ValueError, MemoryError) as error:
            self.status.setText(str(error) or "Memoria insuficiente para mostrar la muestra.")
            return
        dialog.exec()
        dialog.deleteLater()

    def select_pixel(self, x, y):
        if self.session is not None:
            self.session.select(x, y)
            if self.session.mode == "compare":
                self.comparison.select(self.session)
            else:
                self.canvas.select_pixel(x, y)
            self.inspector.inspect(self.session)

    def _error(self, message):
        if self.experiment.mapping_dialog is not None:
            self.experiment.mapping_dialog.clear(f"Error · {message}")
            return
        if self._study is not None:
            dialog = self._study
            while getattr(dialog, "study", None) is not None:
                dialog = dialog.study
            dialog.clear(f"Error · {message}")
            return
        if self.fourier is not None:
            dialog = self.fourier.study or self.fourier.filter_dialog or self.fourier
            dialog.clear(f"Error · {message}")
            return
        self.experiment.handle_error()
        self._sync()
        self.status.setText(f"Error · {message}")

    def _loaded(self, name, image):
        try:
            session = Session.open(name, image)
            rendered = to_qimage(session.original)
            if self.pages.currentWidget() is self.experiment:
                self.experiment.load(session.original, session.x, session.y, rendered)
            else:
                self.experiment.clear()
        except (ValueError, TypeError, MemoryError) as error:
            self._error(str(error) or "Memoria insuficiente.")
            return
        self.session = session
        self.views.setCurrentWidget(self.canvas)
        self.comparison.clear()
        self.canvas.set_image(rendered)
        self.canvas.select_pixel(session.x, session.y)
        self._sync()

    def _start_loading(self, message):
        self.experiment.stop()
        self.pages.setEnabled(False)
        self.experiment_button.setEnabled(False)
        self.signals_button.setEnabled(False)
        self.spatial_button.setEnabled(False)
        self.integral_button.setEnabled(False)
        self.fourier_button.setEnabled(False)
        self.filters_button.setEnabled(False)
        self.registration_button.setEnabled(False)
        self.stereo_button.setEnabled(False)
        self.flow_button.setEnabled(False)
        self.segmentation_button.setEnabled(False)
        for control in (self.vision_button, self.corners_action, self.regularization_action,
                        self.horn_action, self.parametric_action, self.panorama_action,
                        self.classes_action, self.shapes_action, self.digits_action,
                        self.network_action, self.convolution_action,
                        self.faces_action):
            control.setEnabled(False)
        self.camera_button.setEnabled(False)
        self.status.setText(message)

    def open_path(self, path):
        self._start_loading("Cargando imagen…")
        self.worker.submit(jobs.read_file, (str(path),), partial(self._loaded, Path(path).name))

    def choose_image(self):
        path, _ = QFileDialog.getOpenFileName(self, "Abrir imagen", "", IMAGE_FILTER)
        if path:
            self.open_path(path)

    def generate(self, kind, width, height):
        self._start_loading("Generando patrón…")
        self.worker.submit(jobs.generate, (kind, width, height), partial(self._loaded, PATTERNS[kind]))

    def choose_pattern(self):
        dialog = PatternDialog(self)
        if dialog.exec():
            self.generate(*dialog.parameters())

    def show_mode(self, mode):
        self._sync()
        if self.session is None or (self.session.original.ndim == 2 and mode != "original"):
            return
        if mode == "original":
            self.worker.discard()
            self._display(mode, self.session.original)
        else:
            self.status.setText(f"Calculando vista · {MODES[mode]}…")
            self.worker.submit(jobs.convert, (self.session.original, mode), partial(self._display, mode))

    def set_palette(self, color):
        """Cambia la representación sin alterar las matrices ni repetir el cálculo."""
        session = self.session
        if session is None or session.mode not in (*CHANNELS, "compare") or color == self.color:
            self._sync()
            return
        try:
            if session.mode == "compare":
                images = self.comparison.frames(session.view, color, channels_only=True)
                self.comparison.display(images, reset=False)
            elif session.mode in CHANNELS:
                image = channel_image(session.view, CHANNELS.index(session.mode), color)
                self.canvas.set_image(image, reset=False)
            self.color = color
            self._sync()
        except (ValueError, MemoryError) as error:
            self._error(str(error) or "Memoria insuficiente.")

    def _display(self, mode, image):
        try:
            if mode == "compare":
                images = self.comparison.frames(image, self.color)
            elif mode in CHANNELS:
                rendered = channel_image(image, CHANNELS.index(mode), self.color)
            else:
                rendered = to_qimage(image)
            if mode == "original":
                self.session.restore()
            else:
                self.session.set_view(mode, image)
        except (ValueError, TypeError, MemoryError) as error:
            self._error(str(error) or "Memoria insuficiente.")
            return
        if mode == "compare":
            self.views.setCurrentWidget(self.comparison)
            self.comparison.display(images)
            self.comparison.select(self.session)
        else:
            returning = self.views.currentWidget() is self.comparison
            self.views.setCurrentWidget(self.canvas)
            self.canvas.set_image(rendered, reset=False)
            if returning:
                self.comparison.clear()
                self.canvas.select_pixel(self.session.x, self.session.y)
                self._show_zoom(self.canvas.zoom_factor)
        self._sync()

    def closeEvent(self, event):
        if self.signals is not None:
            self.signals.reject()
        if self.experiment.mapping_dialog is not None:
            self.experiment.mapping_dialog.reject()
        if self._study is not None:
            self._study.reject()
        if self.fourier is not None:
            self.fourier.reject()
        self.experiment.stop()
        self.worker.shutdown()
        super().closeEvent(event)
