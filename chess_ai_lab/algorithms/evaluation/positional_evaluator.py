"""Heuristica posicional: tablas piece-square (PST) clasicas, simplificadas.

Cada tabla esta definida desde la perspectiva de blancas con la fila 0 = rango 1
(coincide con `squares.square()`, donde rank_index 0 = rango "1"). Para negras se
espeja verticalmente (fila 7 - rank_index), que es la forma estandar de reutilizar
la misma tabla para ambos colores.
"""

from chess_ai_lab.algorithms.evaluation.evaluation_function import EvaluationFunction
from chess_ai_lab.domain.enums import Color, PieceType
from chess_ai_lab.domain.game_state import GameState
from chess_ai_lab.domain.squares import file_of, rank_of

_PAWN_PST = [
    0, 0, 0, 0, 0, 0, 0, 0,
    5, 10, 10, -20, -20, 10, 10, 5,
    5, -5, -10, 0, 0, -10, -5, 5,
    0, 0, 0, 20, 20, 0, 0, 0,
    5, 5, 10, 25, 25, 10, 5, 5,
    10, 10, 20, 30, 30, 20, 10, 10,
    50, 50, 50, 50, 50, 50, 50, 50,
    0, 0, 0, 0, 0, 0, 0, 0,
]

_KNIGHT_PST = [
    -50, -40, -30, -30, -30, -30, -40, -50,
    -40, -20, 0, 5, 5, 0, -20, -40,
    -30, 5, 10, 15, 15, 10, 5, -30,
    -30, 0, 15, 20, 20, 15, 0, -30,
    -30, 5, 15, 20, 20, 15, 5, -30,
    -30, 0, 10, 15, 15, 10, 0, -30,
    -40, -20, 0, 0, 0, 0, -20, -40,
    -50, -40, -30, -30, -30, -30, -40, -50,
]

_BISHOP_PST = [
    -20, -10, -10, -10, -10, -10, -10, -20,
    -10, 5, 0, 0, 0, 0, 5, -10,
    -10, 10, 10, 10, 10, 10, 10, -10,
    -10, 0, 10, 10, 10, 10, 0, -10,
    -10, 5, 5, 10, 10, 5, 5, -10,
    -10, 0, 5, 10, 10, 5, 0, -10,
    -10, 0, 0, 0, 0, 0, 0, -10,
    -20, -10, -10, -10, -10, -10, -10, -20,
]

_PST_BY_TYPE = {
    PieceType.PAWN: _PAWN_PST,
    PieceType.KNIGHT: _KNIGHT_PST,
    PieceType.BISHOP: _BISHOP_PST,
}


class PositionalEvaluator(EvaluationFunction):
    name = "positional"

    def evaluate(self, state: GameState) -> float:
        total = 0
        for sq, piece in enumerate(state.board.squares):
            if piece is None:
                continue
            table = _PST_BY_TYPE.get(piece.piece_type)
            if table is None:
                continue
            file_index, rank_index = file_of(sq), rank_of(sq)
            lookup_rank = rank_index if piece.color is Color.WHITE else 7 - rank_index
            bonus = table[lookup_rank * 8 + file_index]
            total += bonus if piece.color is Color.WHITE else -bonus
        return float(total)
