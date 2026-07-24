"""EventBus: unico canal entre quien produce eventos de busqueda (el hilo de
busqueda, o el motor C++ llamando de vuelta a Python desde ese mismo hilo) y quien
los consume.

Solo existen dos operaciones, deliberadamente:
- `publish(event)`: productor, puede llamarse desde CUALQUIER hilo. Solo encola
  (`queue.Queue` es thread-safe internamente); no ejecuta ningun callback.
- `drain(max_events)`: consumidor. SIEMPRE debe drenarse desde un unico
  hilo/dispatcher por instancia (ver instrumentation/analysis_event_dispatcher.py).

Ya NO existe un modo de "suscripcion con callback sincrono en el hilo del productor".
Existio (ver historial de este archivo) y fue la causa raiz de una condicion de
carrera real: MetricsCollector/SearchTree/SearchGraph/AvlPositionIndex mutaban sus
estructuras (dict, networkx.DiGraph, AVLTree enlazado por punteros) directamente
desde el hilo de busqueda mientras la Analysis UI las leia concurrentemente desde su
propio hilo via QTimer. Con el motor Python esa ventana de carrera era estrecha y
rara vez se manifestaba; el motor C++ genera el mismo volumen de eventos en una
fraccion del tiempo, haciendo esa ventana casi segura de dispararse (por eso aparecio
como "RuntimeError: dictionary changed size during iteration" justo al acelerar la
busqueda, no antes). Envolver cada iteracion de lectura en `list(...)` solo oculta el
sintoma puntual: SearchGraph en particular hace VARIOS accesos a estructuras internas
distintas (`_node`, `_adj`) por cada refresco, y ninguna combinacion de copias locales
evita que se lean en un instante en que otro hilo esta a mitad de una insercion.

La solucion estructural es que NINGUN consumidor se mute desde mas de un hilo jamas:
se elimina la API insegura en vez de solo documentarla como peligrosa, para que la
unica forma de consumir eventos sea "drenar desde tu propio hilo", segura por
construccion.
"""

import queue

from chess_ai_lab.instrumentation.events import SearchEvent


class EventBus:
    def __init__(self, max_queue_size: int = 0) -> None:
        self._queue: queue.Queue[SearchEvent] = queue.Queue(maxsize=max_queue_size)

    def publish(self, event: SearchEvent) -> None:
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
        self.drain()
