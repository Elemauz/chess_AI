"""AnalysisEventDispatcher: UNICO consumidor logico de un EventBus. Drena la cola
thread-safe y reparte cada evento -en orden- a N consumidores (MetricsCollector,
SearchTree, SearchGraph, AvlPositionIndex...), siempre desde el hilo que llama a
`drain_and_dispatch` (tipicamente el hilo de la UI, dentro de un tick de QTimer).

Por que existe (ver tambien instrumentation/event_bus.py): mutar estructuras
compartidas desde el hilo de busqueda mientras la UI las lee desde el suyo es una
condicion de carrera real. La solucion no es agregar locks en cada punto de mutacion
de SearchTree/SearchGraph/AvlPositionIndex -eso anadiria contencion en el camino mas
caliente de la busqueda nativa, justo lo que se quiere evitar al usar C++- ni copiar
toda la estructura en cada tick -ese costo crece con el tamano TOTAL acumulado, no con
lo nuevo desde el ultimo tick-. La solucion es eliminar la concurrencia de raiz:
mutacion Y lectura de estos consumidores quedan siempre en el MISMO hilo (el que posee
al dispatcher), asi que no hace falta ningun lock.

Escala con la velocidad del motor: el hilo de busqueda nunca espera al dispatcher
(`EventBus.publish` es solo un `queue.put`, O(1) amortizado, sin importar que tan
rapido sea el motor que lo alimenta). Si se acumula un lote grande entre ticks (una
busqueda nativa completa puede terminar en milisegundos), `max_events` acota el
trabajo por tick para no congelar la UI: el lote sobrante se reparte en los siguientes
ticks, sin perder ni reordenar eventos -- la visualizacion se "pone al dia"
progresivamente en vez de trabarse.
"""

from chess_ai_lab.instrumentation.event_bus import EventBus
from chess_ai_lab.instrumentation.event_consumer import EventConsumer


class AnalysisEventDispatcher:
    def __init__(self, event_bus: EventBus, consumers: list[EventConsumer]) -> None:
        self._event_bus = event_bus
        self._consumers = consumers

    def drain_and_dispatch(self, max_events: int | None = None) -> int:
        events = self._event_bus.drain(max_events)
        for event in events:
            for consumer in self._consumers:
                consumer.handle_event(event)
        return len(events)
