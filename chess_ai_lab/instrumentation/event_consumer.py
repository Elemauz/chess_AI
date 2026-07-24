"""EventConsumer: contrato minimo que debe cumplir cualquier consumidor para ser
alimentado por AnalysisEventDispatcher.

Invariante que el consumidor debe respetar (no se puede expresar en el tipo, solo
documentar): `handle_event` puede llamarse desde cualquier hilo, pero SIEMPRE debe
llamarse desde el mismo hilo (o desde un unico punto serializado) para una instancia
dada -- nunca concurrentemente desde dos hilos a la vez, y nunca al mismo tiempo que
otro codigo LEE el estado del consumidor. AnalysisEventDispatcher garantiza esto
llamando siempre desde el hilo que lo posee (tipicamente el hilo de la UI).
"""

from typing import Protocol, runtime_checkable

from chess_ai_lab.instrumentation.events import SearchEvent


@runtime_checkable
class EventConsumer(Protocol):
    def handle_event(self, event: SearchEvent) -> None: ...
