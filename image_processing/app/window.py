"""Ventana de inspección del laboratorio."""

from functools import partial
from pathlib import Path

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QKeySequence
from PyQt6.QtWidgets import (
    QFileDialog, QHBoxLayout, QLabel, QMainWindow, QPushButton, QVBoxLayout, QWidget,
)

from image_processing.adapters import jobs
from image_processing.adapters.images import to_qimage
from image_processing.app.canvas import ImageCanvas
from image_processing.app.inspector import Inspector
from image_processing.app.pattern_dialog import PATTERNS, PatternDialog
from image_processing.app.style import STYLE
from image_processing.app.worker import Worker
from image_processing.lab.session import Session

MODES = {"original": "Original", "gray": "Gris", "r": "Rojo", "g": "Verde", "b": "Azul"}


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
        bar.addWidget(QLabel("Image Processing", objectName="brand"))
        bar.addSpacing(12)
        bar.addWidget(QLabel("Visión I   /   Del archivo al píxel", objectName="muted"))
        bar.addStretch()
        bar.addWidget(button("Generar patrón", self.choose_pattern, "Ctrl+N"))
        open_button = button("Abrir imagen", self.choose_image, "Ctrl+O")
        open_button.setObjectName("primary")
        bar.addWidget(open_button)
        layout.addWidget(top)

        body = QHBoxLayout()
        body.setSpacing(0)
        layout.addLayout(body, 1)
        stage = QVBoxLayout()
        stage.setContentsMargins(18, 14, 0, 12)
        stage.setSpacing(12)
        body.addLayout(stage, 1)
        self.canvas = ImageCanvas()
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
        self.zoom = QLabel("100 %", alignment=Qt.AlignmentFlag.AlignCenter)
        self.zoom.setMinimumWidth(64)
        toolbar.addWidget(button("−", self.canvas.zoom_out, "Ctrl+-"))
        toolbar.addWidget(self.zoom)
        toolbar.addWidget(button("+", self.canvas.zoom_in, "Ctrl++"))
        toolbar.addWidget(button("1:1", self.canvas.actual_size, "Ctrl+1"))
        toolbar.addWidget(button("Ajustar", self.canvas.fit_image, "Ctrl+0"))
        stage.addLayout(toolbar)
        stage.addWidget(self.canvas, 1)
        self.info = QLabel("Sin imagen", objectName="muted")
        self.info.setTextFormat(Qt.TextFormat.PlainText)
        stage.addWidget(self.info)
        self.status = QLabel(objectName="status")
        self.status.setTextFormat(Qt.TextFormat.PlainText)
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        self.canvas.pixelSelected.connect(self.select_pixel)
        self.inspector.selected.connect(self.select_pixel)
        self.canvas.zoomChanged.connect(self._zoom_changed)
        self._sync()

    def start_demo(self):
        self.generate("waves", 640, 448)

    def _zoom_changed(self, factor):
        self.zoom.setText(f"{100 * factor:.1f} %" if factor < 1 else f"{100 * factor:.0f} %")

    def _sync(self):
        session = self.session
        self.inspector.setEnabled(session is not None)
        for mode, control in self.modes.items():
            control.setEnabled(session is not None and (mode == "original" or session.original.ndim == 3))
            control.setChecked(session is not None and session.mode == mode)
        if session:
            h, w = session.original.shape[:2]
            fmt = "RGB" if session.original.ndim == 3 else "Gris"
            short_name = self.info.fontMetrics().elidedText(session.name, Qt.TextElideMode.ElideMiddle, 250)
            self.info.setText(f"{short_name}     ·     {w} × {h} px     ·     {fmt}     ·     uint8")
            self.inspector.inspect(session)
        self.status.setText("Clic para inspeccionar    ·    Arrastra para desplazar    ·    Rueda para ampliar")

    def select_pixel(self, x, y):
        if self.session is not None:
            self.session.select(x, y)
            self.canvas.select_pixel(x, y)
            self.inspector.inspect(self.session)

    def _error(self, message):
        self._sync()
        self.status.setText(f"Error · {message}")

    def _loaded(self, name, image):
        try:
            session = Session.open(name, image)
            rendered = to_qimage(session.original)
        except (ValueError, TypeError, MemoryError) as error:
            self._error(str(error) or "Memoria insuficiente.")
            return
        self.session = session
        self.canvas.set_image(rendered)
        self.canvas.select_pixel(session.x, session.y)
        self._sync()

    def open_path(self, path):
        self.status.setText("Cargando imagen…")
        self.worker.submit(jobs.read_file, (str(path),), partial(self._loaded, Path(path).name))

    def choose_image(self):
        path, _ = QFileDialog.getOpenFileName(self, "Abrir imagen", "", "Imágenes (*.png *.jpg *.jpeg *.PNG *.JPG *.JPEG)")
        if path:
            self.open_path(path)

    def generate(self, kind, width, height):
        self.status.setText("Generando patrón…")
        self.worker.submit(jobs.generate, (kind, width, height), partial(self._loaded, PATTERNS[kind]))

    def choose_pattern(self):
        dialog = PatternDialog(self)
        if dialog.exec():
            self.generate(*dialog.parameters())

    def show_mode(self, mode):
        self._sync()
        if self.session is None:
            return
        if mode == "original":
            self.worker.discard()
            self._display(mode, self.session.original)
        else:
            self.status.setText(f"Calculando vista · {MODES[mode]}…")
            self.worker.submit(jobs.convert, (self.session.original, mode), partial(self._display, mode))

    def _display(self, mode, image):
        try:
            rendered = to_qimage(image)
            if mode == "original":
                self.session.restore()
            else:
                self.session.set_view(mode, image)
        except (ValueError, TypeError, MemoryError) as error:
            self._error(str(error) or "Memoria insuficiente.")
            return
        self.canvas.set_image(rendered, reset=False)
        self._sync()

    def closeEvent(self, event):
        self.worker.shutdown()
        super().closeEvent(event)
