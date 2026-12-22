"""Inicia el laboratorio sin crear ventanas en los procesos de cálculo."""


def main() -> int:
    import sys

    from PyQt6.QtWidgets import QApplication

    from image_processing.app.window import MainWindow

    app = QApplication(sys.argv)
    app.setApplicationName("Image Processing")
    window = MainWindow()
    window.show()
    if len(sys.argv) > 1:
        window.open_path(sys.argv[1])
    else:
        window.start_demo()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
