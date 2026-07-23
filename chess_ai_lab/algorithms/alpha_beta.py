"""Alpha-Beta: mismo recorrido DFS/backtracking que Minimax, pero corta ramas cuando
alpha >= beta (la posicion ya es "suficientemente mala/buena" para que el rival nunca
la permita). Move Ordering, Transposition Table y AVL index (via eventos) hacen que
esa poda sea mucho mas efectiva en la practica.
"""

from chess_ai_lab.algorithms.backtracking_base import BacktrackingBase
from chess_ai_lab.datastructures.tt_entry import TTFlag
from chess_ai_lab.domain.game_state import GameState
from chess_ai_lab.domain.move import Move


class AlphaBetaSearch(BacktrackingBase):
    name = "alpha_beta"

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

        original_alpha, original_beta = alpha, beta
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

            if maximizing:
                alpha = max(alpha, best_value)
            else:
                beta = min(beta, best_value)
            self._emit("alpha_beta_updated", node_id=node_id, alpha=alpha, beta=beta)

            if alpha >= beta:
                skipped = len(ordered_moves) - index - 1
                self.nodes_pruned += skipped
                self._emit(
                    "prune", node_id=node_id, cut_type="beta" if maximizing else "alpha",
                    alpha=alpha, beta=beta, moves_skipped=skipped,
                )
                self.move_ordering.record_cutoff(move, depth, state)
                break

        if best_value <= original_alpha:
            flag = TTFlag.UPPER_BOUND
        elif best_value >= original_beta:
            flag = TTFlag.LOWER_BOUND
        else:
            flag = TTFlag.EXACT
        self.transposition_table.store(node_hash, best_value, depth, flag, best_move)
        return best_value, best_move
