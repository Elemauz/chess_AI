"""Minimax puro: explora TODO el arbol de jugadas hasta `depth`, sin poda alfa-beta.

Sirve como linea base didactica para comparar, en la Analysis UI, cuantos nodos
visita frente a AlphaBetaSearch en la misma posicion y profundidad.
"""

from chess_ai_lab.algorithms.backtracking_base import BacktrackingBase
from chess_ai_lab.datastructures.tt_entry import TTFlag
from chess_ai_lab.domain.game_state import GameState
from chess_ai_lab.domain.move import Move


class MinimaxSearch(BacktrackingBase):
    name = "minimax"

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
        node_id = self._new_node_id()
        self.nodes_visited += 1
        self._emit(
            "node_visited", node_id=node_id, parent_id=parent_id, depth=depth,
            move=incoming_move, state_hash=node_hash,
        )

        if state.is_game_over() or depth == 0:
            value = (
                self._terminal_value(state, depth)
                if state.is_game_over()
                else self.evaluation_function.evaluate(state)
            )
            self.nodes_evaluated += 1
            self.leaves += 1
            self._emit("node_evaluated", node_id=node_id, value=value, is_leaf=True)
            return value, None

        cached = self.transposition_table.probe(node_hash, depth, alpha, beta)
        if cached is not None:
            return cached.value, cached.best_move

        ordered_moves = self._order_moves(state, depth)
        best_value = float("-inf") if maximizing else float("inf")
        best_move: Move | None = None

        for index, move in enumerate(ordered_moves):
            self._emit(
                "move_considered", node_id=node_id, move=move,
                move_index=index, total_moves=len(ordered_moves),
            )
            undo = state.board.make_move(move)
            state.move_history.append(move)
            child_hash = self._make_child_hash(node_hash, move, undo, state.board)
            value, _ = self._search(
                state, depth - 1, not maximizing, alpha, beta, node_id, child_hash, move
            )
            state.move_history.pop()
            state.board.unmake_move(undo)
            self.backtracks += 1
            self._emit("backtrack", node_id=node_id, parent_id=parent_id, depth=depth)

            improved = value > best_value if maximizing else value < best_value
            if improved:
                best_value = value
                best_move = move
                self._emit("best_move_updated", node_id=node_id, move=move, value=value)

        self.transposition_table.store(node_hash, best_value, depth, TTFlag.EXACT, best_move)
        return best_value, best_move
