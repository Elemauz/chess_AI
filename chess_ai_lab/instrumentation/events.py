"""Vocabulario de eventos de instrumentacion.

Estos dataclasses son el unico "idioma" compartido entre `algorithms` (productor,
via el callback generico `on_event(name, payload)` de BacktrackingBase) y
`instrumentation`/`ui` (consumidores). `algorithms` NUNCA importa este modulo: emite
tuplas (nombre:str, payload:dict) crudas; es `InstrumentedSearch` quien las traduce a
estos tipos antes de publicarlas en el EventBus. Asi el algoritmo no sabe que existe
un EventBus ni que se le esta midiendo.
"""

import time
from dataclasses import dataclass, field

from chess_ai_lab.domain.move import Move


def _now() -> float:
    return time.perf_counter()


@dataclass(frozen=True, slots=True)
class SearchEvent:
    timestamp: float = field(default_factory=_now)


@dataclass(frozen=True, slots=True)
class SearchStarted(SearchEvent):
    depth: int = 0


@dataclass(frozen=True, slots=True)
class NodeVisited(SearchEvent):
    """Emitido al ENTRAR a cada llamada recursiva: un nodo visitado == una llamada
    recursiva, por eso no existe un evento separado de 'llamada recursiva'."""
    node_id: int = 0
    parent_id: int | None = None
    depth: int = 0
    move: Move | None = None
    state_hash: int | None = None


@dataclass(frozen=True, slots=True)
class MoveConsidered(SearchEvent):
    node_id: int = 0
    move: Move | None = None
    move_index: int = 0
    total_moves: int = 0


@dataclass(frozen=True, slots=True)
class AlphaBetaUpdated(SearchEvent):
    node_id: int = 0
    alpha: float = float("-inf")
    beta: float = float("inf")


@dataclass(frozen=True, slots=True)
class NodeEvaluated(SearchEvent):
    node_id: int = 0
    value: float = 0.0
    is_leaf: bool = True


@dataclass(frozen=True, slots=True)
class BestMoveUpdated(SearchEvent):
    node_id: int = 0
    move: Move | None = None
    value: float = 0.0


@dataclass(frozen=True, slots=True)
class PruneEvent(SearchEvent):
    node_id: int = 0
    cut_type: str = "beta"  # "alpha" | "beta"
    alpha: float = float("-inf")
    beta: float = float("inf")
    moves_skipped: int = 0


@dataclass(frozen=True, slots=True)
class BacktrackEvent(SearchEvent):
    node_id: int = 0
    parent_id: int | None = None
    depth: int = 0


@dataclass(frozen=True, slots=True)
class SearchCompleted(SearchEvent):
    best_move: Move | None = None
    value: float = 0.0
    nodes_visited: int = 0
    elapsed_seconds: float = 0.0


@dataclass(frozen=True, slots=True)
class TranspositionTableProbed(SearchEvent):
    key: int = 0
    hit: bool = False


@dataclass(frozen=True, slots=True)
class TranspositionTableStored(SearchEvent):
    key: int = 0


@dataclass(frozen=True, slots=True)
class AvlOperationPerformed(SearchEvent):
    operation: str = "insert"
    comparisons: int = 0
    rotations: int = 0


@dataclass(frozen=True, slots=True)
class ResourceSampled(SearchEvent):
    cpu_percent: float = 0.0
    memory_mb: float = 0.0
