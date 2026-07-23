"""BacktrackingBase: esqueleto comun (Template Method) para Minimax y Alpha-Beta.

Centraliza lo que ambos algoritmos comparten: generacion/orden de jugadas, avance y
retroceso sobre el tablero via make_move/unmake_move (backtracking real, sin clonar),
conteo de nodos/hojas/retrocesos, deteccion de fin de partida y el canal de eventos.

No importa nada de `instrumentation`: emite eventos como tuplas (nombre:str,
payload:dict) crudas a traves de `on_event`, un callback generico e inyectable. Quien
quiera traducir esas tuplas a los dataclasses tipados de instrumentation/events.py lo
hace por fuera (ver instrumentation/instrumented_search.py), asi el algoritmo no sabe
que existe un EventBus.
"""

import time
from abc import abstractmethod
from collections.abc import Callable

from chess_ai_lab.algorithms.evaluation.evaluation_function import EvaluationFunction
from chess_ai_lab.algorithms.move_ordering.move_ordering_strategy import MoveOrderingStrategy
from chess_ai_lab.algorithms.search_result import SearchResult
from chess_ai_lab.algorithms.search_strategy import SearchStrategy
from chess_ai_lab.datastructures.transposition_table import TranspositionTableInterface
from chess_ai_lab.datastructures.zobrist_hashing import ZobristHasher
from chess_ai_lab.domain.enums import Color
from chess_ai_lab.domain.game_state import GameState
from chess_ai_lab.domain.move import Move

MATE_VALUE = 1_000_000.0

EventCallback = Callable[[str, dict], None]


class BacktrackingBase(SearchStrategy):
    def __init__(
        self,
        evaluation_function: EvaluationFunction,
        move_ordering: MoveOrderingStrategy,
        transposition_table: TranspositionTableInterface,
        zobrist_hasher: ZobristHasher,
        on_event: EventCallback | None = None,
    ) -> None:
        self.evaluation_function = evaluation_function
        self.move_ordering = move_ordering
        self.transposition_table = transposition_table
        self.zobrist_hasher = zobrist_hasher
        self.on_event = on_event
        self._reset_counters()

    # ------------------------------------------------------------------ contadores
    def _reset_counters(self) -> None:
        self.nodes_visited = 0
        self.nodes_evaluated = 0
        self.nodes_pruned = 0
        self.backtracks = 0
        self.leaves = 0
        self._next_node_id = 0

    def _new_node_id(self) -> int:
        node_id = self._next_node_id
        self._next_node_id += 1
        return node_id

    def _emit(self, name: str, **payload) -> None:
        if self.on_event is not None:
            self.on_event(name, payload)

    @staticmethod
    def _terminal_value(state: GameState, remaining_depth: int) -> float:
        from chess_ai_lab.domain.enums import GameResult

        result = state.result()
        if result is GameResult.WHITE_WINS:
            return MATE_VALUE + remaining_depth
        if result is GameResult.BLACK_WINS:
            return -(MATE_VALUE + remaining_depth)
        return 0.0

    # ------------------------------------------------------------------ driver publico
    def find_best_move(self, state: GameState, depth: int) -> SearchResult:
        self._reset_counters()
        self._emit("search_started", depth=depth)
        start = time.perf_counter()
        maximizing = state.side_to_move is Color.WHITE
        root_hash = self.zobrist_hasher.compute_hash(state.board)

        value, best_move = self._search(
            state, depth, maximizing, float("-inf"), float("inf"),
            parent_id=None, node_hash=root_hash, incoming_move=None,
        )

        elapsed = time.perf_counter() - start
        self._emit(
            "search_completed",
            best_move=best_move,
            value=value,
            nodes_visited=self.nodes_visited,
            elapsed_seconds=elapsed,
        )
        return SearchResult(
            best_move=best_move,
            value=value,
            depth=depth,
            nodes_visited=self.nodes_visited,
            nodes_evaluated=self.nodes_evaluated,
            nodes_pruned=self.nodes_pruned,
            backtracks=self.backtracks,
            leaves=self.leaves,
            elapsed_seconds=elapsed,
        )

    @abstractmethod
    def _search(
        self,
        state: GameState,
        depth: int,
        maximizing: bool,
        alpha: float,
        beta: float,
        parent_id: int | None,
        node_hash: int,
        incoming_move: Move | None,
    ) -> tuple[float, Move | None]:
        """Devuelve (valor, mejor_jugada_desde_este_nodo). `mejor_jugada` solo tiene
        sentido para el llamador inmediato (para propagar el PV no hace falta aqui)."""
        ...

    # ------------------------------------------------------------------ utilidades compartidas
    def _order_moves(self, state: GameState, depth: int) -> list[Move]:
        return self.move_ordering.order_moves(state.legal_moves(), state, depth)

    def _make_child_hash(self, node_hash: int, move: Move, undo, board_after) -> int:
        return self.zobrist_hasher.update_hash(node_hash, move, undo, board_after)
