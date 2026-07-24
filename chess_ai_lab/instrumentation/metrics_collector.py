"""MetricsCollector: agrega TODAS las metricas pedidas para la Analysis UI en un
unico objeto consultable (`snapshot()`), sin acoplarse a los algoritmos concretos ni
a la UI: solo conoce el vocabulario de instrumentation/events.py.

No se suscribe al EventBus ni usa lock: se alimenta exclusivamente via
`handle_event`, llamado por AnalysisEventDispatcher SIEMPRE desde el mismo hilo (el
de la UI). Antes tenia su propio lock porque se mutaba desde el hilo de busqueda
mientras `snapshot()` se leia desde el hilo de la UI -- correcto en su momento, pero
inconsistente con SearchTree/SearchGraph/AvlPositionIndex (que no tenian ningun lock
y por eso mostraban la condicion de carrera). Ahora los cuatro comparten el MISMO
modelo: mutacion y lectura en el mismo hilo, sin necesidad de sincronizacion alguna.
"""

from chess_ai_lab.instrumentation import events
from chess_ai_lab.instrumentation.metrics_snapshot import MetricsSnapshot


class MetricsCollector:
    def __init__(self) -> None:
        self._reset_move_counters()
        self._cumulative_nodes_visited = 0
        self._cumulative_nodes_pruned = 0
        self._cumulative_backtracks = 0
        self._elapsed_cumulative = 0.0
        self._cpu_percent = 0.0
        self._memory_mb = 0.0
        self._tt_hits = 0
        self._tt_misses = 0
        self._tt_stores = 0
        self._avl_insertions = 0
        self._avl_searches = 0
        self._avl_deletions = 0
        self._avl_rotations = 0
        self._avl_comparisons = 0

        self._handlers = {
            events.SearchStarted: self._on_search_started,
            events.NodeVisited: self._on_node_visited,
            events.MoveConsidered: self._on_move_considered,
            events.AlphaBetaUpdated: self._on_alpha_beta_updated,
            events.NodeEvaluated: self._on_node_evaluated,
            events.BestMoveUpdated: self._on_best_move_updated,
            events.PruneEvent: self._on_prune,
            events.BacktrackEvent: self._on_backtrack,
            events.SearchCompleted: self._on_search_completed,
            events.TranspositionTableProbed: self._on_tt_probed,
            events.TranspositionTableStored: self._on_tt_stored,
            events.AvlOperationPerformed: self._on_avl_operation,
            events.ResourceSampled: self._on_resource_sampled,
        }

    def handle_event(self, event: events.SearchEvent) -> None:
        handler = self._handlers.get(type(event))
        if handler is not None:
            handler(event)

    def _reset_move_counters(self) -> None:
        self._current_node_id: int | None = None
        self._current_depth: int | None = None
        self._current_alpha = float("-inf")
        self._current_beta = float("inf")
        self._last_move_considered = None
        self._last_evaluated_value: float | None = None
        self._best_move_so_far = None
        self._best_value_so_far: float | None = None
        self._nodes_visited = 0
        self._nodes_evaluated = 0
        self._nodes_pruned = 0
        self._backtracks = 0
        self._leaves = 0
        self._prune_events = 0
        self._edge_count = 0
        self._elapsed_current_move = 0.0

    # ------------------------------------------------------------------ handlers
    def _on_search_started(self, event: events.SearchStarted) -> None:
        self._reset_move_counters()

    def _on_node_visited(self, event: events.NodeVisited) -> None:
        self._nodes_visited += 1
        self._current_node_id = event.node_id
        self._current_depth = event.depth
        if event.parent_id is not None:
            self._edge_count += 1

    def _on_move_considered(self, event: events.MoveConsidered) -> None:
        self._last_move_considered = event.move

    def _on_alpha_beta_updated(self, event: events.AlphaBetaUpdated) -> None:
        self._current_alpha = event.alpha
        self._current_beta = event.beta

    def _on_node_evaluated(self, event: events.NodeEvaluated) -> None:
        self._nodes_evaluated += 1
        if event.is_leaf:
            self._leaves += 1
        self._last_evaluated_value = event.value

    def _on_best_move_updated(self, event: events.BestMoveUpdated) -> None:
        self._best_move_so_far = event.move
        self._best_value_so_far = event.value

    def _on_prune(self, event: events.PruneEvent) -> None:
        self._nodes_pruned += event.moves_skipped
        self._prune_events += 1

    def _on_backtrack(self, event: events.BacktrackEvent) -> None:
        self._backtracks += 1

    def _on_search_completed(self, event: events.SearchCompleted) -> None:
        self._elapsed_current_move = event.elapsed_seconds
        self._elapsed_cumulative += event.elapsed_seconds
        self._best_move_so_far = event.best_move
        self._best_value_so_far = event.value
        self._cumulative_nodes_visited += self._nodes_visited
        self._cumulative_nodes_pruned += self._nodes_pruned
        self._cumulative_backtracks += self._backtracks

    def _on_tt_probed(self, event: events.TranspositionTableProbed) -> None:
        if event.hit:
            self._tt_hits += 1
        else:
            self._tt_misses += 1

    def _on_tt_stored(self, event: events.TranspositionTableStored) -> None:
        self._tt_stores += 1

    def _on_avl_operation(self, event: events.AvlOperationPerformed) -> None:
        self._avl_comparisons += event.comparisons
        self._avl_rotations += event.rotations
        if event.operation == "insert":
            self._avl_insertions += 1
        elif event.operation == "search":
            self._avl_searches += 1
        elif event.operation == "delete":
            self._avl_deletions += 1

    def _on_resource_sampled(self, event: events.ResourceSampled) -> None:
        self._cpu_percent = event.cpu_percent
        self._memory_mb = event.memory_mb

    # ------------------------------------------------------------------ lectura
    def snapshot(self) -> MetricsSnapshot:
        internal_nodes = self._nodes_visited - self._leaves
        branching_factor = (self._edge_count / internal_nodes) if internal_nodes > 0 else 0.0
        return MetricsSnapshot(
            current_node_id=self._current_node_id,
            current_depth=self._current_depth,
            current_alpha=self._current_alpha,
            current_beta=self._current_beta,
            last_move_considered=self._last_move_considered,
            last_evaluated_value=self._last_evaluated_value,
            best_move_so_far=self._best_move_so_far,
            best_value_so_far=self._best_value_so_far,
            nodes_visited=self._nodes_visited,
            nodes_evaluated=self._nodes_evaluated,
            nodes_pruned=self._nodes_pruned,
            backtracks=self._backtracks,
            leaves=self._leaves,
            recursive_calls=self._nodes_visited,
            prune_events=self._prune_events,
            branching_factor=branching_factor,
            tt_hits=self._tt_hits,
            tt_misses=self._tt_misses,
            tt_stores=self._tt_stores,
            avl_insertions=self._avl_insertions,
            avl_searches=self._avl_searches,
            avl_deletions=self._avl_deletions,
            avl_rotations=self._avl_rotations,
            avl_comparisons=self._avl_comparisons,
            elapsed_current_move=self._elapsed_current_move,
            elapsed_cumulative=self._elapsed_cumulative,
            cpu_percent=self._cpu_percent,
            memory_mb=self._memory_mb,
            cumulative_nodes_visited=self._cumulative_nodes_visited,
            cumulative_nodes_pruned=self._cumulative_nodes_pruned,
            cumulative_backtracks=self._cumulative_backtracks,
        )
