"""ResourceMonitor: hilo independiente que muestrea CPU% y memoria (RAM) del proceso
actual con psutil, publicando ResourceSampled en el EventBus a intervalos regulares.

Corre en su propio hilo (no en el hilo de busqueda ni en el de la UI) para que medir
recursos no distorsione el tiempo de computo del algoritmo que se esta midiendo.
"""

import threading
import time

import psutil

from chess_ai_lab.instrumentation.event_bus import EventBus
from chess_ai_lab.instrumentation.events import ResourceSampled


class ResourceMonitor:
    def __init__(self, event_bus: EventBus, interval_seconds: float = 0.5) -> None:
        self._event_bus = event_bus
        self._interval = interval_seconds
        self._process = psutil.Process()
        self._stop_event = threading.Event()
        self._thread: threading.Thread | None = None

    def start(self) -> None:
        if self._thread is not None:
            return
        self._process.cpu_percent(None)  # descarta la primera lectura (siempre 0.0)
        self._stop_event.clear()
        self._thread = threading.Thread(target=self._run, daemon=True, name="ResourceMonitor")
        self._thread.start()

    def stop(self) -> None:
        self._stop_event.set()
        if self._thread is not None:
            self._thread.join(timeout=self._interval * 2)
            self._thread = None

    def _run(self) -> None:
        while not self._stop_event.is_set():
            cpu_percent = self._process.cpu_percent(None)
            memory_mb = self._process.memory_info().rss / (1024 * 1024)
            self._event_bus.publish(ResourceSampled(cpu_percent=cpu_percent, memory_mb=memory_mb))
            self._stop_event.wait(self._interval)
