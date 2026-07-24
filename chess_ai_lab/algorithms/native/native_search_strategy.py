"""NativeSearchStrategy: SearchStrategy 100% nativo (modo C++ puro).

A diferencia de HybridSearchStrategy (que reutiliza la recursion Python), aqui TODO
el arbol de busqueda -Minimax/AlphaBeta, evaluacion, move ordering y Tabla de
Transposicion- corre dentro de `chess_engine_native.SearchEngine`. Expone `on_event`
como atributo simple (igual que BacktrackingBase) para que
`instrumentation.InstrumentedSearch` pueda envolverlo sin ningun caso especial: el
motor nativo emite eventos crudos (nombre, payload) con la MISMA forma que el motor
Python, solo que el campo `move`/`best_move` llega como un objeto nativo y se
convierte aqui a `domain.move.Move` antes de reenviarlo (chess_engine_native no debe
conocer los tipos de dominio de chess_ai_lab).
"""

from chess_ai_lab.algorithms.native import snapshot
from chess_ai_lab.algorithms.search_result import SearchResult
from chess_ai_lab.algorithms.search_strategy import SearchStrategy
from chess_ai_lab.domain.game_state import GameState

_EVALUATOR_NAME_TO_NATIVE = {
    "material": "MATERIAL",
    "positional": "POSITIONAL",
    "material_positional": "MATERIAL_POSITIONAL",
}


class NativeSearchStrategy(SearchStrategy):
    name = "cpp"

    def __init__(
        self,
        native_module,
        *,
        use_alpha_beta: bool = True,
        use_transposition_table: bool = True,
        use_mvv_lva: bool = True,
        use_killer_moves: bool = True,
        use_history_heuristic: bool = True,
        evaluator_name: str = "material_positional",
        on_event=None,
    ) -> None:
        self._native_module = native_module
        native_config = native_module.SearchConfig()
        native_config.use_alpha_beta = use_alpha_beta
        native_config.use_transposition_table = use_transposition_table
        native_config.use_mvv_lva = use_mvv_lva
        native_config.use_killer_moves = use_killer_moves
        native_config.use_history_heuristic = use_history_heuristic
        native_config.evaluator = getattr(
            native_module.Evaluator, _EVALUATOR_NAME_TO_NATIVE.get(evaluator_name, "MATERIAL_POSITIONAL")
        )
        self._engine = native_module.SearchEngine(native_config)
        self.on_event = on_event

    @property
    def transposition_table_size(self) -> int:
        return self._engine.transposition_table_size

    def find_best_move(self, state: GameState, depth: int) -> SearchResult:
        native_board = snapshot.board_to_native(state.board, self._native_module)
        native_color = snapshot.to_native_color(state.side_to_move, self._native_module)

        callback = None
        if self.on_event is not None:
            on_event = self.on_event

            def callback(name: str, payload: dict) -> None:
                if payload.get("move") is not None:
                    payload["move"] = snapshot.native_move_to_move(payload["move"])
                if payload.get("best_move") is not None:
                    payload["best_move"] = snapshot.native_move_to_move(payload["best_move"])
                on_event(name, payload)

        native_result = self._engine.find_best_move(native_board, native_color, depth, callback)

        best_move = (
            snapshot.native_move_to_move(native_result.best_move) if native_result.has_best_move else None
        )
        return SearchResult(
            best_move=best_move,
            value=native_result.value,
            depth=native_result.depth,
            nodes_visited=native_result.nodes_visited,
            nodes_evaluated=native_result.nodes_evaluated,
            nodes_pruned=native_result.nodes_pruned,
            backtracks=native_result.backtracks,
            leaves=native_result.leaves,
            elapsed_seconds=native_result.elapsed_seconds,
        )
