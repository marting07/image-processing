"""Un cálculo activo y una solicitud reemplazable, sin widgets en el proceso hijo."""

from concurrent.futures import ProcessPoolExecutor
from concurrent.futures.process import BrokenProcessPool
from multiprocessing import get_context

from PyQt6.QtCore import QObject, QTimer, pyqtSignal

from image_processing.adapters.jobs import initialize


class Worker(QObject):
    failed = pyqtSignal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.pool = None
        self.context = get_context("spawn")
        self.cancel = self.context.Event()
        self.future = None
        self.callback = None
        self.pending = None
        self.timer = QTimer(self)
        self.timer.setInterval(25)
        self.timer.timeout.connect(self._poll)

    def submit(self, task, args, callback):
        if self.future is not None:
            self.discard()
            self.pending = task, args, callback
            return
        try:
            if self.pool is None:
                self.pool = ProcessPoolExecutor(
                    max_workers=1, mp_context=self.context,
                    initializer=initialize, initargs=(self.cancel,),
                )
            self.cancel.clear()
            self.future = self.pool.submit(task, *args)
        except (OSError, RuntimeError):
            self.shutdown()
            self.failed.emit("No se pudo iniciar el proceso de cálculo.")
            return
        self.callback = callback
        self.timer.start()

    def _poll(self):
        if self.future is None or not self.future.done():
            return
        self.timer.stop()
        future, self.future = self.future, None
        callback, self.callback = self.callback, None
        if self.pending is not None:
            pending, self.pending = self.pending, None
            self.submit(*pending)
            return
        if callback is None:
            return
        try:
            result = future.result()
        except ValueError as error:
            self.failed.emit(str(error))
        except (BrokenProcessPool, OSError, MemoryError):
            self.shutdown()
            self.failed.emit("No se pudo completar la operación. Prueba con una imagen menor.")
        except Exception:
            self.failed.emit("Error de cálculo. Se conservó la imagen anterior.")
        else:
            callback(result)

    def discard(self):
        self.callback = self.pending = None
        if self.future is not None:
            self.cancel.set()
            self.future.cancel()

    def shutdown(self):
        self.timer.stop()
        self.discard()
        if self.pool is not None:
            self.pool.shutdown(wait=False, cancel_futures=True)
        self.pool = self.future = None
