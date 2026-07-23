"""InstrumentedSearch: Decorator que envuelve cualquier SearchStrategy y traduce sus
eventos crudos (nombre:str, payload:dict) a los dataclasses tipados de events.py,
publicandolos en un EventBus.

El algoritmo envuelto (Minimax/AlphaBeta) NUNCA se entera de que esta siendo medido:
solo expone `on_event`, un callback generico que ya tenia para poder emitir eventos
sin depender de esta capa. Aqui es donde se cierra esa inversion de dependencias.
"""

from chess_ai_lab.algorithms.search_result import SearchResult
from chess_ai_lab.algorithms.search_strategy import SearchStrategy
from chess_ai_lab.domain.game_state import GameState
from chess_ai_lab.instrumentation import events
from chess_ai_lab.instrumentation.event_bus import EventBus

_EVENT_TYPES: dict[str, type[events.SearchEvent]] = {
    "search_started": events.SearchStarted,
    "node_visited": events.NodeVisited,
    "move_considered": events.MoveConsidered,
    "alpha_beta_updated": events.AlphaBetaUpdated,
    "node_evaluated": events.NodeEvaluated,
    "best_move_updated": events.BestMoveUpdated,
    "prune": events.PruneEvent,
    "backtrack": events.BacktrackEvent,
    "search_completed": events.SearchCompleted,
}


class InstrumentedSearch(SearchStrategy):
    def __init__(self, wrapped: SearchStrategy, event_bus: EventBus) -> None:
        self._wrapped = wrapped
        self._event_bus = event_bus
        self.name = getattr(wrapped, "name", "instrumented_search")
        wrapped.on_event = self._translate_and_publish  # type: ignore[attr-defined]

    def _translate_and_publish(self, name: str, payload: dict) -> None:
        event_type = _EVENT_TYPES.get(name)
        if event_type is None:
            return
        self._event_bus.publish(event_type(**payload))

    def find_best_move(self, state: GameState, depth: int) -> SearchResult:
        return self._wrapped.find_best_move(state, depth)

    @property
    def wrapped(self) -> SearchStrategy:
        return self._wrapped
