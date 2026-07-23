"""Heuristica mas simple: balance de material segun el valor relativo de cada pieza."""

from chess_ai_lab.algorithms.evaluation.evaluation_function import EvaluationFunction
from chess_ai_lab.domain.enums import PIECE_VALUES, Color
from chess_ai_lab.domain.game_state import GameState


class MaterialEvaluator(EvaluationFunction):
    name = "material"

    def evaluate(self, state: GameState) -> float:
        total = 0
        for piece in state.board.squares:
            if piece is None:
                continue
            value = PIECE_VALUES[piece.piece_type]
            total += value if piece.color is Color.WHITE else -value
        return float(total)
