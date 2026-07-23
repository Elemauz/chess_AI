"""EventBus: unico canal de comunicacion entre la busqueda (worker thread) y todo lo
que la observa (MetricsCollector, SearchTreeBuilder, SearchGraphBuilder, Analysis UI).

Dos modos de consumo, pensados para no bloquear ni ensuciar el hilo de la UI:
- `subscribe(event_type, handler)`: dispatch SINCRONO en el hilo que llama a `publish`
  (tipicamente el worker de busqueda). Pensado para consumidores que solo mutan
  estructuras de datos en memoria (contadores, arbol, grafo) y son thread-safe.
- `drain(max_events)`: consumo por POLLING desde una cola thread-safe. Pensado para
  la UI: un QTimer la vacia periodicamente y solo entonces toca widgets, evitando
  actualizar Qt desde un hilo que no es el de la interfaz.
"""

import queue
import threading
from collections import defaultdict
from collections.abc import Callable

from chess_ai_lab.instrumentation.events import SearchEvent

EventHandler = Callable[[SearchEvent], None]


class EventBus:
    def __init__(self, max_queue_size: int = 0) -> None:
        self._subscribers: dict[type, list[EventHandler]] = defaultdict(list)
        self._queue: queue.Queue[SearchEvent] = queue.Queue(maxsize=max_queue_size)
        self._lock = threading.Lock()

    def subscribe(self, event_type: type, handler: EventHandler) -> None:
        with self._lock:
            self._subscribers[event_type].append(handler)

    def unsubscribe(self, event_type: type, handler: EventHandler) -> None:
        with self._lock:
            handlers = self._subscribers.get(event_type, [])
            if handler in handlers:
                handlers.remove(handler)

    def publish(self, event: SearchEvent) -> None:
        with self._lock:
            handlers = list(self._subscribers.get(type(event), ()))
        for handler in handlers:
            handler(event)
        self._queue.put(event)

    def drain(self, max_events: int | None = None) -> list[SearchEvent]:
        events: list[SearchEvent] = []
        while max_events is None or len(events) < max_events:
            try:
                events.append(self._queue.get_nowait())
            except queue.Empty:
                break
        return events

    def clear(self) -> None:
        with self._lock:
            self._subscribers.clear()
        self.drain()
