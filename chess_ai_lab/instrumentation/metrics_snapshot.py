"""DTO inmutable con el estado completo de metricas en un instante. Es lo unico que
`ui.analysis` deberia leer; nunca debe tocar el EventBus ni MetricsCollector directamente
mas que para pedir un snapshot."""

from dataclasses import dataclass

from chess_ai_lab.domain.move import Move


@dataclass(frozen=True, slots=True)
class MetricsSnapshot:
    # Estado "en vivo" del nodo actual
    current_node_id: int | None = None
    current_depth: int | None = None
    current_alpha: float = float("-inf")
    current_beta: float = float("inf")
    last_move_considered: Move | None = None
    last_evaluated_value: float | None = None
    best_move_so_far: Move | None = None
    best_value_so_far: float | None = None

    # Contadores de la jugada (busqueda) en curso
    nodes_visited: int = 0
    nodes_evaluated: int = 0
    nodes_pruned: int = 0
    backtracks: int = 0
    leaves: int = 0
    recursive_calls: int = 0
    prune_events: int = 0
    branching_factor: float = 0.0

    tt_hits: int = 0
    tt_misses: int = 0
    tt_stores: int = 0
    avl_insertions: int = 0
    avl_searches: int = 0
    avl_deletions: int = 0
    avl_rotations: int = 0
    avl_comparisons: int = 0

    elapsed_current_move: float = 0.0
    elapsed_cumulative: float = 0.0
    cpu_percent: float = 0.0
    memory_mb: float = 0.0

    # Acumulados de toda la sesion (varias jugadas)
    cumulative_nodes_visited: int = 0
    cumulative_nodes_pruned: int = 0
    cumulative_backtracks: int = 0
