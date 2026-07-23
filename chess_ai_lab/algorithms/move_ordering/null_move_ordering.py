"""Null Object: no reordena nada. Se inyecta cuando el usuario desactiva Move Ordering
en la Configuration UI, para que AlphaBetaSearch no necesite un `if` de configuracion."""

from chess_ai_lab.algorithms.move_ordering.move_ordering_strategy import MoveOrderingStrategy
from chess_ai_lab.domain.game_state import GameState
from chess_ai_lab.domain.move import Move


class NullMoveOrdering(MoveOrderingStrategy):
    name = "none"

    def score(self, move: Move, state: GameState, depth: int) -> float:
        return 0.0

    def order_moves(self, moves: list[Move], state: GameState, depth: int) -> list[Move]:
        return moves
