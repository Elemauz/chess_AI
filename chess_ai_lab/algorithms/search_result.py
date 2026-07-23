"""DTO devuelto por cualquier SearchStrategy: la jugada elegida y el resumen crudo
de la busqueda que la produjo (la agregacion detallada para la Analysis UI la hace
MetricsCollector escuchando el EventBus, no este DTO)."""

from dataclasses import dataclass

from chess_ai_lab.domain.move import Move


@dataclass(frozen=True, slots=True)
class SearchResult:
    best_move: Move | None
    value: float
    depth: int
    nodes_visited: int
    nodes_evaluated: int
    nodes_pruned: int
    backtracks: int
    leaves: int
    elapsed_seconds: float
